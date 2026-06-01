from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.acceptance import (
    AcceptanceEvidencePublic,
    AcceptanceGateResult,
    AcceptanceReviewPublic,
    AcceptanceReviewRequest,
    AcceptanceReviewResponse,
    AcceptanceSubmissionPublic,
    AcceptanceSubmissionResponse,
    AcceptanceSubmitRequest,
    CodeEvidenceCreateRequest,
    CodeEvidencePublic,
    TaskAttachmentPublic,
)
from app.schemas.team import ActionResponse
from app.services.acceptance_gate_service import AcceptanceGateFailedError, AcceptanceGateService
from app.services.acceptance_review_service import AcceptanceReviewConflictError, AcceptanceReviewService
from app.services.acceptance_submission_service import AcceptanceSubmissionConflictError, AcceptanceSubmissionService
from app.services.attachment_service import AttachmentService, AttachmentValidationError
from app.services.code_evidence_service import CodeEvidenceService, CodeEvidenceValidationError
from app.services.permissions import DomainNotFoundError, PermissionDeniedError
from app.services.task_state import InvalidTaskStatusTransitionError

router = APIRouter()


def _acceptance_error(exc: ValueError) -> HTTPException:
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, DomainNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, (AcceptanceSubmissionConflictError, AcceptanceReviewConflictError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, AcceptanceGateFailedError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=exc.result.model_dump(mode="json"))
    if isinstance(exc, (AttachmentValidationError, CodeEvidenceValidationError, InvalidTaskStatusTransitionError)):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Acceptance operation failed")


@router.get("/tasks/{task_id}/acceptance-gate", response_model=AcceptanceGateResult)
def get_acceptance_gate(
    task_id: int,
    summary: str | None = None,
    attachment_ids: str | None = None,
    code_evidence_ids: str | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return AcceptanceGateService(db).evaluate(
            task_id,
            current_user,
            summary=summary,
            selected_attachment_ids=_parse_ids(attachment_ids),
            selected_code_evidence_ids=_parse_ids(code_evidence_ids),
        )
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.post(
    "/tasks/{task_id}/acceptance-submissions",
    response_model=AcceptanceSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_acceptance(
    task_id: int,
    payload: AcceptanceSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        submission = AcceptanceSubmissionService(db).submit(task_id, payload, current_user)
        return AcceptanceSubmissionResponse(
            **AcceptanceSubmissionPublic.model_validate(submission).model_dump(),
            task_status="IN_REVIEW",
        )
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.get("/tasks/{task_id}/acceptance-submissions", response_model=list[AcceptanceSubmissionPublic])
def list_acceptance_submissions(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return AcceptanceSubmissionService(db).list_submissions(task_id, current_user)
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.post("/tasks/{task_id}/acceptance-reviews", response_model=AcceptanceReviewResponse, status_code=status.HTTP_201_CREATED)
def review_acceptance(
    task_id: int,
    payload: AcceptanceReviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        review = AcceptanceReviewService(db).review(task_id, payload, current_user)
        task_status = "IN_REVIEW"
        if payload.result == "APPROVED":
            task_status = "DONE"
        elif payload.result == "REJECTED":
            task_status = "REJECTED"
        return AcceptanceReviewResponse(
            **AcceptanceReviewPublic.model_validate(review).model_dump(),
            task_status=task_status,
        )
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.get("/tasks/{task_id}/acceptance-evidence", response_model=list[AcceptanceEvidencePublic])
def list_acceptance_evidence(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        submissions = AcceptanceSubmissionService(db).list_submissions(task_id, current_user)
        return [evidence for submission in submissions for evidence in submission.evidence]
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.post("/tasks/{task_id}/attachments", response_model=TaskAttachmentPublic, status_code=status.HTTP_201_CREATED)
async def upload_task_attachment(
    task_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        attachment = AttachmentService(db).upload_task_attachment(
            current_user,
            task_id,
            file.filename or "attachment",
            file.content_type,
            await file.read(),
        )
        return attachment
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.get("/tasks/{task_id}/attachments", response_model=list[TaskAttachmentPublic])
def list_task_attachments(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return AttachmentService(db).list_task_attachments(current_user, task_id)
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.get("/tasks/{task_id}/attachments/{attachment_id}/download")
def download_task_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        attachment, path = AttachmentService(db).download_task_attachment(current_user, attachment_id)
        if attachment.task_id != task_id:
            raise DomainNotFoundError("Attachment not found")
        return FileResponse(path, media_type=attachment.content_type, filename=attachment.filename)
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.delete("/tasks/{task_id}/attachments/{attachment_id}", response_model=TaskAttachmentPublic)
def delete_task_attachment(
    task_id: int,
    attachment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        attachment = AttachmentService(db).soft_delete_task_attachment(current_user, attachment_id)
        if attachment.task_id != task_id:
            raise DomainNotFoundError("Attachment not found")
        return attachment
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.post("/tasks/{task_id}/code-evidence", response_model=CodeEvidencePublic, status_code=status.HTTP_201_CREATED)
def create_code_evidence(
    task_id: int,
    payload: CodeEvidenceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return CodeEvidenceService(db).create_code_evidence(current_user, task_id, payload)
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.get("/tasks/{task_id}/code-evidence", response_model=list[CodeEvidencePublic])
def list_code_evidence(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return CodeEvidenceService(db).list_task_code_evidence(current_user, task_id)
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.delete("/tasks/{task_id}/code-evidence/{evidence_id}", response_model=CodeEvidencePublic)
def delete_code_evidence(
    task_id: int,
    evidence_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        evidence = CodeEvidenceService(db).soft_delete_code_evidence(current_user, evidence_id)
        if evidence.task_id != task_id:
            raise DomainNotFoundError("Code evidence not found")
        return evidence
    except ValueError as exc:
        raise _acceptance_error(exc) from exc


@router.delete("/tasks/{task_id}/acceptance-submissions", response_model=ActionResponse, include_in_schema=False)
def _no_delete_acceptance_submissions(task_id: int):
    raise HTTPException(status_code=status.HTTP_405_METHOD_NOT_ALLOWED, detail="Acceptance history is append-only")


def _parse_ids(raw: str | None) -> list[int]:
    if not raw:
        return []
    return [int(part) for part in raw.split(",") if part.strip()]
