from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.acceptance import TaskAttachment
from app.models.user import User
from app.services.permissions import DomainNotFoundError, ensure_acceptance_submitter, ensure_task_visible


class AttachmentValidationError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AttachmentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upload_task_attachment(
        self,
        actor: User,
        task_id: int,
        filename: str,
        content_type: str | None,
        content: bytes | BinaryIO,
    ) -> TaskAttachment:
        task = ensure_acceptance_submitter(self.db, actor, task_id)
        safe_name = Path(filename or "attachment").name
        if not safe_name or safe_name in {".", ".."}:
            raise AttachmentValidationError("Attachment filename is required")
        data = content.read() if hasattr(content, "read") else content
        if not isinstance(data, bytes) or not data:
            raise AttachmentValidationError("Attachment content is required")

        storage_key = f"tasks/{task.id}/{uuid4().hex}-{safe_name}"
        storage_path = self._storage_root() / storage_key
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        storage_path.write_bytes(data)

        attachment = TaskAttachment(
            project_id=task.project_id,
            task_id=task.id,
            uploaded_by_id=actor.id,
            filename=safe_name,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=len(data),
        )
        self.db.add(attachment)
        self.db.commit()
        self.db.refresh(attachment)
        return attachment

    def list_task_attachments(self, actor: User, task_id: int, include_deleted: bool = False) -> list[TaskAttachment]:
        task = ensure_task_visible(self.db, actor, task_id)
        filters = [TaskAttachment.task_id == task.id]
        if not include_deleted:
            filters.append(TaskAttachment.deleted_at.is_(None))
        return list(self.db.scalars(select(TaskAttachment).where(*filters).order_by(TaskAttachment.created_at.desc())))

    def download_task_attachment(self, actor: User, attachment_id: int) -> tuple[TaskAttachment, Path]:
        attachment = self._get_attachment(attachment_id)
        ensure_task_visible(self.db, actor, attachment.task_id)
        if attachment.deleted_at is not None:
            raise DomainNotFoundError("Attachment not found")
        path = self._storage_root() / attachment.storage_key
        if not path.exists() or not path.is_file():
            raise DomainNotFoundError("Attachment file not found")
        return attachment, path

    def soft_delete_task_attachment(self, actor: User, attachment_id: int) -> TaskAttachment:
        attachment = self._get_attachment(attachment_id)
        ensure_acceptance_submitter(self.db, actor, attachment.task_id)
        attachment.deleted_at = _now()
        self.db.commit()
        self.db.refresh(attachment)
        return attachment

    def _get_attachment(self, attachment_id: int) -> TaskAttachment:
        attachment = self.db.get(TaskAttachment, attachment_id)
        if attachment is None:
            raise DomainNotFoundError("Attachment not found")
        return attachment

    def _storage_root(self) -> Path:
        root = Path(get_settings().upload_dir)
        if not root.is_absolute():
            root = Path.cwd() / root
        return root
