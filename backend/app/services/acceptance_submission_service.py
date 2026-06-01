from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.acceptance import AcceptanceSubmission, AcceptanceSubmissionStatus
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.acceptance import AcceptanceSubmitRequest
from app.services.acceptance_evidence_service import AcceptanceEvidenceService
from app.services.acceptance_gate_service import AcceptanceGateFailedError, AcceptanceGateService
from app.services.acceptance_state import move_to_in_review, resolve_acceptance_column
from app.services.permissions import DomainNotFoundError, ensure_task_visible
from app.services.task_state import InvalidTaskStatusTransitionError


class AcceptanceSubmissionConflictError(ValueError):
    pass


def _selected_ids(command: AcceptanceSubmitRequest, source_types: set[str]) -> list[int]:
    return [item.source_id for item in command.evidence if item.source_type in source_types and item.source_id is not None]


class AcceptanceSubmissionService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def submit(self, task_id: int, command: AcceptanceSubmitRequest, actor: User) -> AcceptanceSubmission:
        task = ensure_task_visible(self.db, actor, task_id)
        if task.status == TaskStatus.IN_REVIEW.value:
            raise AcceptanceSubmissionConflictError("Task is already in review")
        if task.status not in {TaskStatus.IN_PROGRESS.value, TaskStatus.REJECTED.value}:
            raise InvalidTaskStatusTransitionError("Task cannot be submitted for acceptance from its current status")

        attachment_ids = _selected_ids(command, {"DOCUMENT", "ATTACHMENT"})
        code_evidence_ids = _selected_ids(command, {"COMMIT", "PR", "CODE_REVIEW"})
        gate = AcceptanceGateService(self.db).evaluate(
            task_id,
            actor,
            summary=command.summary,
            selected_attachment_ids=attachment_ids,
            selected_code_evidence_ids=code_evidence_ids,
        )
        if not gate.can_submit:
            raise AcceptanceGateFailedError(gate)

        submission = AcceptanceSubmission(
            task_id=task.id,
            submitted_by_id=actor.id,
            summary=command.summary.strip(),
            status=AcceptanceSubmissionStatus.SUBMITTED.value,
            gate_snapshot=gate.model_dump(mode="json"),
        )
        self.db.add(submission)
        self.db.flush()
        AcceptanceEvidenceService(self.db).collect_for_submission(submission.id, task, attachment_ids, code_evidence_ids)
        move_to_in_review(task, resolve_acceptance_column(self.db, task, TaskStatus.IN_REVIEW.value))
        self.db.commit()
        return self._get_submission(submission.id)

    def list_submissions(self, task_id: int, actor: User) -> list[AcceptanceSubmission]:
        task = ensure_task_visible(self.db, actor, task_id)
        return list(
            self.db.scalars(
                select(AcceptanceSubmission)
                .options(selectinload(AcceptanceSubmission.evidence), selectinload(AcceptanceSubmission.reviews))
                .where(AcceptanceSubmission.task_id == task.id)
                .order_by(AcceptanceSubmission.submitted_at.desc(), AcceptanceSubmission.id.desc())
            )
        )

    def _get_submission(self, submission_id: int) -> AcceptanceSubmission:
        submission = self.db.scalar(
            select(AcceptanceSubmission)
            .options(selectinload(AcceptanceSubmission.evidence), selectinload(AcceptanceSubmission.reviews))
            .where(AcceptanceSubmission.id == submission_id)
        )
        if submission is None:
            raise DomainNotFoundError("Acceptance submission not found")
        return submission
