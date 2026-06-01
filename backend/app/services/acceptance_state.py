from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project import BoardColumn
from app.models.task import Task, TaskStatus
from app.services.permissions import DomainNotFoundError
from app.services.task_state import InvalidTaskStatusTransitionError


ACCEPTANCE_SUBMIT_SOURCE_STATUSES = {
    TaskStatus.IN_PROGRESS.value,
    TaskStatus.REJECTED.value,
}


def ensure_can_submit_acceptance(task: Task) -> None:
    if task.deleted_at is not None:
        raise InvalidTaskStatusTransitionError("Deleted tasks cannot be submitted for acceptance")
    if task.status not in ACCEPTANCE_SUBMIT_SOURCE_STATUSES:
        raise InvalidTaskStatusTransitionError("Task must be in progress or rejected before acceptance submission")


def resolve_acceptance_column(db: Session, task: Task, status: str) -> BoardColumn:
    column = db.scalar(select(BoardColumn).where(BoardColumn.project_id == task.project_id, BoardColumn.status == status))
    if column is None:
        raise DomainNotFoundError("Acceptance board column not found")
    return column


def move_to_in_review(task: Task, column: BoardColumn) -> Task:
    ensure_can_submit_acceptance(task)
    _apply_acceptance_status(task, column, TaskStatus.IN_REVIEW.value)
    return task


def move_to_done(task: Task, column: BoardColumn) -> Task:
    if task.status != TaskStatus.IN_REVIEW.value:
        raise InvalidTaskStatusTransitionError("Only tasks in review can be approved")
    _apply_acceptance_status(task, column, TaskStatus.DONE.value)
    task.progress = 100
    return task


def move_to_rejected(task: Task, column: BoardColumn) -> Task:
    if task.status != TaskStatus.IN_REVIEW.value:
        raise InvalidTaskStatusTransitionError("Only tasks in review can be rejected")
    _apply_acceptance_status(task, column, TaskStatus.REJECTED.value)
    return task


def keep_in_review_for_supplement(task: Task) -> Task:
    if task.status != TaskStatus.IN_REVIEW.value:
        raise InvalidTaskStatusTransitionError("Only tasks in review can request supplementary evidence")
    return task


def _apply_acceptance_status(task: Task, column: BoardColumn, status: str) -> None:
    if column.project_id != task.project_id or column.status != status:
        raise InvalidTaskStatusTransitionError("Acceptance transition requires the matching project board column")
    task.column_id = column.id
    task.status = status
