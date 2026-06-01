from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.acceptance import AcceptanceEvidence, AcceptanceEvidenceType, CodeEvidence, TaskAttachment
from app.models.task import Subtask, Task, WorkLog


class AcceptanceEvidenceService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def collect_for_submission(
        self,
        submission_id: int,
        task: Task,
        selected_attachment_ids: list[int] | None = None,
        selected_code_evidence_ids: list[int] | None = None,
    ) -> list[AcceptanceEvidence]:
        rows: list[AcceptanceEvidence] = []
        rows.extend(self._work_log_snapshots(submission_id, task))
        rows.extend(self._subtask_snapshots(submission_id, task))
        rows.extend(self._attachment_snapshots(submission_id, task, selected_attachment_ids or []))
        rows.extend(self._code_evidence_snapshots(submission_id, task, selected_code_evidence_ids or []))
        self.db.add_all(rows)
        return rows

    def _work_log_snapshots(self, submission_id: int, task: Task) -> list[AcceptanceEvidence]:
        logs = list(
            self.db.scalars(
                select(WorkLog).where(WorkLog.task_id == task.id, WorkLog.deleted_at.is_(None)).order_by(WorkLog.created_at)
            )
        )
        return [
            AcceptanceEvidence(
                submission_id=submission_id,
                task_id=task.id,
                source_type=AcceptanceEvidenceType.WORK_LOG.value,
                source_id=log.id,
                title=log.content[:120],
                snapshot_metadata={
                    "work_date": log.work_date.isoformat(),
                    "hours": log.hours,
                    "content": log.content,
                    "commit_hash": log.commit_hash,
                    "branch_name": log.branch_name,
                    "repository_url": log.repository_url,
                },
            )
            for log in logs
        ]

    def _subtask_snapshots(self, submission_id: int, task: Task) -> list[AcceptanceEvidence]:
        subtasks = list(self.db.scalars(select(Subtask).where(Subtask.task_id == task.id).order_by(Subtask.position)))
        return [
            AcceptanceEvidence(
                submission_id=submission_id,
                task_id=task.id,
                source_type=AcceptanceEvidenceType.SUBTASK.value,
                source_id=subtask.id,
                title=subtask.title,
                snapshot_metadata={"is_completed": subtask.is_completed, "position": subtask.position},
            )
            for subtask in subtasks
        ]

    def _attachment_snapshots(
        self,
        submission_id: int,
        task: Task,
        selected_attachment_ids: list[int],
    ) -> list[AcceptanceEvidence]:
        if not selected_attachment_ids:
            return []
        attachments = list(
            self.db.scalars(
                select(TaskAttachment).where(
                    TaskAttachment.task_id == task.id,
                    TaskAttachment.id.in_(selected_attachment_ids),
                    TaskAttachment.deleted_at.is_(None),
                )
            )
        )
        return [
            AcceptanceEvidence(
                submission_id=submission_id,
                task_id=task.id,
                source_type=AcceptanceEvidenceType.ATTACHMENT.value,
                source_id=attachment.id,
                title=attachment.filename,
                snapshot_metadata={
                    "filename": attachment.filename,
                    "content_type": attachment.content_type,
                    "size_bytes": attachment.size_bytes,
                    "storage_key": attachment.storage_key,
                },
            )
            for attachment in attachments
        ]

    def _code_evidence_snapshots(
        self,
        submission_id: int,
        task: Task,
        selected_code_evidence_ids: list[int],
    ) -> list[AcceptanceEvidence]:
        if not selected_code_evidence_ids:
            return []
        evidence = list(
            self.db.scalars(
                select(CodeEvidence).where(
                    CodeEvidence.task_id == task.id,
                    CodeEvidence.id.in_(selected_code_evidence_ids),
                    CodeEvidence.deleted_at.is_(None),
                )
            )
        )
        return [
            AcceptanceEvidence(
                submission_id=submission_id,
                task_id=task.id,
                source_type=item.evidence_type,
                source_id=item.id,
                title=item.title,
                snapshot_metadata={
                    "identifier": item.identifier,
                    "title": item.title,
                    "reference_url": item.reference_url,
                    "status": item.status,
                    "unresolved_comment_count": item.unresolved_comment_count,
                    "metadata": item.extra_metadata,
                },
            )
            for item in evidence
        ]
