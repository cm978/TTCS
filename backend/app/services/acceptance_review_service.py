from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.acceptance import (
    AcceptanceReview,
    AcceptanceReviewResult,
    AcceptanceSubmission,
    AcceptanceSubmissionStatus,
)
from app.models.task import TaskStatus
from app.models.user import User
from app.schemas.acceptance import AcceptanceReviewRequest
from app.services.acceptance_state import (
    keep_in_review_for_supplement,
    move_to_done,
    move_to_rejected,
    resolve_acceptance_column,
)
from app.services.permissions import DomainNotFoundError, ensure_acceptance_reviewer, ensure_task_visible
from app.services.task_state import InvalidTaskStatusTransitionError


class AcceptanceReviewConflictError(ValueError):
    pass


class AcceptanceReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def review(self, task_id: int, command: AcceptanceReviewRequest, actor: User) -> AcceptanceReview:
        task = ensure_task_visible(self.db, actor, task_id)
        if task.status != TaskStatus.IN_REVIEW.value:
            raise InvalidTaskStatusTransitionError("Task must be in review before acceptance Review")
        ensure_acceptance_reviewer(self.db, actor, task_id)
        submission = self._latest_submitted(task_id)
        review = AcceptanceReview(
            submission_id=submission.id,
            task_id=task.id,
            reviewer_id=actor.id,
            result=command.result,
            comment=(command.comment or "").strip() or None,
        )
        self.db.add(review)

        if command.result == AcceptanceReviewResult.APPROVED.value:
            submission.status = AcceptanceSubmissionStatus.APPROVED.value
            move_to_done(task, resolve_acceptance_column(self.db, task, TaskStatus.DONE.value))
        elif command.result == AcceptanceReviewResult.REJECTED.value:
            submission.status = AcceptanceSubmissionStatus.REJECTED.value
            move_to_rejected(task, resolve_acceptance_column(self.db, task, TaskStatus.REJECTED.value))
        elif command.result == AcceptanceReviewResult.NEEDS_EVIDENCE.value:
            submission.status = AcceptanceSubmissionStatus.NEEDS_EVIDENCE.value
            keep_in_review_for_supplement(task)
        else:
            raise AcceptanceReviewConflictError("Invalid acceptance Review result")

        self.db.commit()
        self.db.refresh(review)
        return review

    def _latest_submitted(self, task_id: int) -> AcceptanceSubmission:
        submission = self.db.scalar(
            select(AcceptanceSubmission)
            .where(
                AcceptanceSubmission.task_id == task_id,
                AcceptanceSubmission.status == AcceptanceSubmissionStatus.SUBMITTED.value,
            )
            .order_by(AcceptanceSubmission.submitted_at.desc(), AcceptanceSubmission.id.desc())
        )
        if submission is None:
            raise DomainNotFoundError("Submitted acceptance not found")
        return submission
