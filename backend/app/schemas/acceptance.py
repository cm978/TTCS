from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AcceptanceSubmissionStatusValue = Literal["SUBMITTED", "APPROVED", "REJECTED", "NEEDS_EVIDENCE"]
AcceptanceReviewResultValue = Literal["APPROVED", "REJECTED", "NEEDS_EVIDENCE"]
AcceptanceEvidenceTypeValue = Literal["SUBTASK", "WORK_LOG", "DOCUMENT", "ATTACHMENT", "COMMIT", "PR", "CODE_REVIEW"]
CodeEvidenceTypeValue = Literal["COMMIT", "PR", "CODE_REVIEW"]


class TaskAttachmentCreateResponse(BaseModel):
    id: int
    filename: str
    content_type: str | None = None
    size_bytes: int


class CodeEvidenceCreateRequest(BaseModel):
    evidence_type: CodeEvidenceTypeValue
    identifier: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=2, max_length=255)
    reference_url: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, max_length=80)
    unresolved_comment_count: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CodeEvidenceUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    reference_url: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, max_length=80)
    unresolved_comment_count: int | None = Field(default=None, ge=0)
    metadata: dict[str, Any] | None = None


class AcceptanceSubmitRequest(BaseModel):
    summary: str = Field(min_length=10, max_length=2000)
    evidence: list["AcceptanceEvidenceSelection"] = Field(default_factory=list)


class AcceptanceReviewRequest(BaseModel):
    result: AcceptanceReviewResultValue
    comment: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_review_comment(self) -> "AcceptanceReviewRequest":
        if self.result in {"REJECTED", "NEEDS_EVIDENCE"} and len((self.comment or "").strip()) < 10:
            raise ValueError("Reject or supplement Review comment must be at least 10 characters")
        return self


class AcceptanceEvidenceSelection(BaseModel):
    source_type: AcceptanceEvidenceTypeValue
    source_id: int | None = None


class AcceptanceGateCheck(BaseModel):
    code: str
    label: str
    passed: bool
    message: str
    action: str | None = None
    evidence: list[dict[str, Any]] = Field(default_factory=list)


class AcceptanceGateResult(BaseModel):
    task_id: int
    task_type: Literal["GENERAL", "DOCUMENT", "CODE"]
    can_submit: bool
    checks: list[AcceptanceGateCheck] = Field(default_factory=list)


class TaskAttachmentPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    task_id: int
    uploaded_by_id: int
    filename: str
    content_type: str | None
    size_bytes: int
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CodeEvidencePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    task_id: int
    created_by_id: int
    evidence_type: CodeEvidenceTypeValue
    identifier: str
    title: str
    reference_url: str | None
    status: str | None
    unresolved_comment_count: int | None
    metadata: dict[str, Any] = Field(default_factory=dict)
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def map_model_metadata(cls, value: Any) -> Any:
        if not isinstance(value, dict) and hasattr(value, "extra_metadata"):
            return {
                "id": value.id,
                "project_id": value.project_id,
                "task_id": value.task_id,
                "created_by_id": value.created_by_id,
                "evidence_type": value.evidence_type,
                "identifier": value.identifier,
                "title": value.title,
                "reference_url": value.reference_url,
                "status": value.status,
                "unresolved_comment_count": value.unresolved_comment_count,
                "metadata": value.extra_metadata,
                "deleted_at": value.deleted_at,
                "created_at": value.created_at,
                "updated_at": value.updated_at,
            }
        return value


class AcceptanceEvidencePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    submission_id: int
    task_id: int
    source_type: AcceptanceEvidenceTypeValue
    source_id: int | None
    title: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def map_snapshot_metadata(cls, value: Any) -> Any:
        if not isinstance(value, dict) and hasattr(value, "snapshot_metadata"):
            return {
                "id": value.id,
                "submission_id": value.submission_id,
                "task_id": value.task_id,
                "source_type": value.source_type,
                "source_id": value.source_id,
                "title": value.title,
                "metadata": value.snapshot_metadata,
                "created_at": value.created_at,
            }
        return value


class AcceptanceReviewPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    submission_id: int
    task_id: int
    reviewer_id: int
    result: AcceptanceReviewResultValue
    comment: str | None
    created_at: datetime


class AcceptanceReviewResponse(AcceptanceReviewPublic):
    task_status: Literal["TODO", "IN_PROGRESS", "IN_REVIEW", "REJECTED", "DONE", "CLOSED", "DELETED"]


class AcceptanceSubmissionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    submitted_by_id: int
    summary: str
    status: AcceptanceSubmissionStatusValue
    gate_snapshot: dict[str, Any]
    submitted_at: datetime
    created_at: datetime
    updated_at: datetime
    evidence: list[AcceptanceEvidencePublic] = Field(default_factory=list)
    reviews: list[AcceptanceReviewPublic] = Field(default_factory=list)


class AcceptanceSubmissionResponse(AcceptanceSubmissionPublic):
    task_status: Literal["TODO", "IN_PROGRESS", "IN_REVIEW", "REJECTED", "DONE", "CLOSED", "DELETED"]


class AcceptanceTimelineResponse(BaseModel):
    task_id: int
    submissions: list[AcceptanceSubmissionPublic] = Field(default_factory=list)
