from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.acceptance import CodeEvidence, CodeEvidenceType
from app.models.user import User
from app.services.permissions import DomainNotFoundError, ensure_acceptance_submitter, ensure_task_visible


class CodeEvidenceValidationError(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _value(payload, name: str, default=None):
    if isinstance(payload, dict):
        return payload.get(name, default)
    return getattr(payload, name, default)


class CodeEvidenceService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_code_evidence(self, actor: User, task_id: int, payload) -> CodeEvidence:
        task = ensure_acceptance_submitter(self.db, actor, task_id)
        evidence_type = _value(payload, "evidence_type")
        if evidence_type not in {item.value for item in CodeEvidenceType}:
            raise CodeEvidenceValidationError("Invalid code evidence type")
        unresolved_comment_count = _value(payload, "unresolved_comment_count")
        if unresolved_comment_count is not None and int(unresolved_comment_count) < 0:
            raise CodeEvidenceValidationError("Unresolved comment count cannot be negative")
        evidence = CodeEvidence(
            project_id=task.project_id,
            task_id=task.id,
            created_by_id=actor.id,
            evidence_type=evidence_type,
            identifier=str(_value(payload, "identifier", "")).strip(),
            title=str(_value(payload, "title", "")).strip(),
            reference_url=_value(payload, "reference_url"),
            status=_value(payload, "status"),
            unresolved_comment_count=unresolved_comment_count,
            extra_metadata=dict(_value(payload, "metadata", {}) or {}),
        )
        if not evidence.identifier or not evidence.title:
            raise CodeEvidenceValidationError("Code evidence identifier and title are required")
        self.db.add(evidence)
        self.db.commit()
        self.db.refresh(evidence)
        return evidence

    def list_task_code_evidence(self, actor: User, task_id: int, include_deleted: bool = False) -> list[CodeEvidence]:
        task = ensure_task_visible(self.db, actor, task_id)
        filters = [CodeEvidence.task_id == task.id]
        if not include_deleted:
            filters.append(CodeEvidence.deleted_at.is_(None))
        return list(self.db.scalars(select(CodeEvidence).where(*filters).order_by(CodeEvidence.created_at.desc())))

    def soft_delete_code_evidence(self, actor: User, evidence_id: int) -> CodeEvidence:
        evidence = self._get_code_evidence(evidence_id)
        ensure_acceptance_submitter(self.db, actor, evidence.task_id)
        evidence.deleted_at = _now()
        self.db.commit()
        self.db.refresh(evidence)
        return evidence

    def _get_code_evidence(self, evidence_id: int) -> CodeEvidence:
        evidence = self.db.get(CodeEvidence, evidence_id)
        if evidence is None:
            raise DomainNotFoundError("Code evidence not found")
        return evidence
