from datetime import date, datetime, timezone
from uuid import uuid4
import inspect as py_inspect

import pytest
from pydantic import ValidationError
from sqlalchemy import inspect

from app.models.acceptance import (
    AcceptanceEvidence,
    AcceptanceEvidenceType,
    AcceptanceReview,
    AcceptanceReviewResult,
    AcceptanceSubmission,
    AcceptanceSubmissionStatus,
    CodeEvidence,
    CodeEvidenceType,
    TaskAttachment,
)
from app.models.project import ProjectMember, ProjectRole
from app.models.task import Subtask, TaskParticipant, TaskStatus, TaskType, WorkLog
from app.models.team import TeamMember, TeamRole
from app.schemas.acceptance import AcceptanceReviewRequest, AcceptanceSubmitRequest, CodeEvidenceCreateRequest
from app.services.acceptance_gate_service import AcceptanceGateFailedError, AcceptanceGateService
from app.services.acceptance_review_service import AcceptanceReviewService
from app.services.acceptance_submission_service import AcceptanceSubmissionConflictError, AcceptanceSubmissionService
from app.services.attachment_service import AttachmentService
from app.services.code_evidence_service import CodeEvidenceService
from app.services.acceptance_state import (
    keep_in_review_for_supplement,
    move_to_done,
    move_to_in_review,
    move_to_rejected,
    resolve_acceptance_column,
)
from app.services.permissions import (
    PermissionDeniedError,
    ensure_acceptance_reviewer,
    ensure_acceptance_submitter,
)
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.task_state import InvalidTaskStatusTransitionError
from app.services.team_service import TeamService
from app.services.work_log_service import WorkLogService
from tests.test_task_execution import add_project_member_direct
from tests.test_team_project import make_user, payload
from app.scripts.seed_demo_user import seed_phase4_acceptance_scenarios


def make_acceptance_project(db_session):
    suffix = uuid4().hex[:8]
    owner = make_user(db_session, f"acceptance-owner-{suffix}@example.com")
    participant = make_user(db_session, f"acceptance-participant-{suffix}@example.com")
    manager = make_user(db_session, f"acceptance-manager-{suffix}@example.com")
    outsider = make_user(db_session, f"acceptance-outsider-{suffix}@example.com")
    team = TeamService(db_session).create_team(owner, payload(name=f"Acceptance Team {suffix}", description=None))
    project = ProjectService(db_session).create_project(
        owner,
        team.id,
        payload(name=f"Acceptance Launch {suffix}", description=None),
    )
    add_project_member_direct(db_session, project, participant)
    add_project_member_direct(db_session, project, manager, ProjectRole.PROJECT_MANAGER.value)
    task = TaskService(db_session).create_task(
        owner,
        project.id,
        payload(
            title="Acceptance task",
            owner_id=owner.id,
            participant_ids=[participant.id],
            task_type=TaskType.CODE.value,
        ),
    )
    return owner, participant, manager, outsider, project, task


def test_acceptance_domain_enums_and_tables_match_phase4_contract():
    assert TaskAttachment.__tablename__ == "task_attachments"
    assert CodeEvidence.__tablename__ == "code_evidence"
    assert AcceptanceSubmission.__tablename__ == "acceptance_submissions"
    assert AcceptanceEvidence.__tablename__ == "acceptance_evidence"
    assert AcceptanceReview.__tablename__ == "acceptance_reviews"
    assert [status.value for status in AcceptanceSubmissionStatus] == [
        "SUBMITTED",
        "APPROVED",
        "REJECTED",
        "NEEDS_EVIDENCE",
    ]
    assert [result.value for result in AcceptanceReviewResult] == ["APPROVED", "REJECTED", "NEEDS_EVIDENCE"]
    assert [evidence_type.value for evidence_type in CodeEvidenceType] == ["COMMIT", "PR", "CODE_REVIEW"]
    assert AcceptanceEvidenceType.CODE_REVIEW.value == "CODE_REVIEW"
    assert AcceptanceSubmission.__table__.c.gate_snapshot.type.python_type is dict
    assert AcceptanceEvidence.__table__.c.metadata.type.python_type is dict
    assert "deleted_at" in TaskAttachment.__table__.c
    assert "deleted_at" in CodeEvidence.__table__.c


def test_acceptance_schema_validation_contracts():
    assert AcceptanceSubmitRequest(summary="ready for review").summary == "ready for review"
    assert AcceptanceReviewRequest(result="APPROVED").result == "APPROVED"
    assert CodeEvidenceCreateRequest(
        evidence_type="CODE_REVIEW",
        identifier="CR-1",
        title="Peer review",
        unresolved_comment_count=0,
    ).evidence_type == "CODE_REVIEW"

    with pytest.raises(ValidationError):
        AcceptanceSubmitRequest(summary="short")

    with pytest.raises(ValidationError):
        AcceptanceReviewRequest(result="REJECTED", comment="short")

    with pytest.raises(ValidationError):
        AcceptanceReviewRequest(result="NEEDS_EVIDENCE", comment="short")

    with pytest.raises(ValidationError):
        CodeEvidenceCreateRequest(
            evidence_type="CODE_REVIEW",
            identifier="CR-2",
            title="Peer review",
            unresolved_comment_count=-1,
        )


def test_acceptance_submitter_and_reviewer_permissions(db_session):
    owner, participant, manager, outsider, project, task = make_acceptance_project(db_session)
    team_admin = make_user(db_session, f"acceptance-team-admin-{uuid4().hex[:8]}@example.com")
    db_session.add(TeamMember(team_id=project.team_id, user_id=team_admin.id, role=TeamRole.TEAM_ADMIN.value))
    db_session.commit()

    assert ensure_acceptance_submitter(db_session, participant, task.id).id == task.id
    assert ensure_acceptance_submitter(db_session, owner, task.id).id == task.id
    assert ensure_acceptance_submitter(db_session, manager, task.id).id == task.id
    assert ensure_acceptance_reviewer(db_session, owner, task.id).id == task.id
    assert ensure_acceptance_reviewer(db_session, manager, task.id).id == task.id

    with pytest.raises(PermissionDeniedError):
        ensure_acceptance_submitter(db_session, outsider, task.id)

    with pytest.raises(PermissionDeniedError):
        ensure_acceptance_reviewer(db_session, participant, task.id)

    with pytest.raises(PermissionDeniedError):
        ensure_acceptance_reviewer(db_session, team_admin, task.id)


def test_acceptance_state_helpers_own_review_done_and_rejected_transitions(db_session):
    owner, _participant, _manager, _outsider, _project, task = make_acceptance_project(db_session)
    service = TaskService(db_session)

    with pytest.raises(InvalidTaskStatusTransitionError):
        service.change_status(owner, task.id, TaskStatus.IN_REVIEW.value)

    with pytest.raises(InvalidTaskStatusTransitionError):
        service.change_status(owner, task.id, TaskStatus.DONE.value)

    service.change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)
    in_review_column = resolve_acceptance_column(db_session, task, TaskStatus.IN_REVIEW.value)
    move_to_in_review(task, in_review_column)
    db_session.commit()
    db_session.refresh(task)
    assert task.status == TaskStatus.IN_REVIEW.value

    done_column = resolve_acceptance_column(db_session, task, TaskStatus.DONE.value)
    move_to_done(task, done_column)
    db_session.commit()
    db_session.refresh(task)
    assert task.status == TaskStatus.DONE.value
    assert task.progress == 100

    second = service.create_task(owner, task.project_id, payload(title="Rejectable task", owner_id=owner.id, participant_ids=[]))
    service.change_status(owner, second.id, TaskStatus.IN_PROGRESS.value)
    move_to_in_review(second, resolve_acceptance_column(db_session, second, TaskStatus.IN_REVIEW.value))
    db_session.commit()
    move_to_rejected(second, resolve_acceptance_column(db_session, second, TaskStatus.REJECTED.value))
    db_session.commit()
    db_session.refresh(second)
    assert second.status == TaskStatus.REJECTED.value

    service.change_status(owner, second.id, TaskStatus.IN_PROGRESS.value)
    move_to_in_review(second, resolve_acceptance_column(db_session, second, TaskStatus.IN_REVIEW.value))
    assert keep_in_review_for_supplement(second).status == TaskStatus.IN_REVIEW.value


def test_acceptance_snapshot_rows_survive_source_evidence_soft_delete(db_session):
    owner, _participant, _manager, _outsider, project, task = make_acceptance_project(db_session)
    attachment = TaskAttachment(
        project_id=project.id,
        task_id=task.id,
        uploaded_by_id=owner.id,
        filename="contract.pdf",
        storage_key="acceptance/contract.pdf",
        content_type="application/pdf",
        size_bytes=120,
    )
    code_evidence = CodeEvidence(
        project_id=project.id,
        task_id=task.id,
        created_by_id=owner.id,
        evidence_type=CodeEvidenceType.CODE_REVIEW.value,
        identifier="CR-9",
        title="Review approved",
        status="APPROVED",
        unresolved_comment_count=0,
        extra_metadata={"reviewer": "pm"},
    )
    submission = AcceptanceSubmission(
        task_id=task.id,
        submitted_by_id=owner.id,
        summary="Ready for acceptance review",
        status=AcceptanceSubmissionStatus.SUBMITTED.value,
        gate_snapshot={"checks": [{"code": "CODE_EVIDENCE_REQUIRED", "passed": True}]},
    )
    db_session.add_all([attachment, code_evidence, submission])
    db_session.flush()
    db_session.add_all(
        [
            AcceptanceEvidence(
                submission_id=submission.id,
                task_id=task.id,
                source_type=AcceptanceEvidenceType.ATTACHMENT.value,
                source_id=attachment.id,
                title=attachment.filename,
                snapshot_metadata={"filename": attachment.filename, "size_bytes": attachment.size_bytes},
            ),
            AcceptanceEvidence(
                submission_id=submission.id,
                task_id=task.id,
                source_type=AcceptanceEvidenceType.CODE_REVIEW.value,
                source_id=code_evidence.id,
                title=code_evidence.title,
                snapshot_metadata={
                    "identifier": code_evidence.identifier,
                    "unresolved_comment_count": code_evidence.unresolved_comment_count,
                },
            ),
            AcceptanceReview(
                submission_id=submission.id,
                task_id=task.id,
                reviewer_id=owner.id,
                result=AcceptanceReviewResult.NEEDS_EVIDENCE.value,
                comment="Please add final test proof",
            ),
        ]
    )
    work_log = WorkLog(
        task_id=task.id,
        user_id=owner.id,
        work_date=date.today(),
        hours=1,
        content="Prepared acceptance evidence",
        work_type="GENERAL",
    )
    db_session.add(work_log)
    db_session.commit()

    attachment.deleted_at = datetime.now(timezone.utc)
    code_evidence.deleted_at = datetime.now(timezone.utc)
    WorkLogService(db_session).soft_delete_work_log(owner, work_log.id)
    db_session.commit()

    snapshots = db_session.query(AcceptanceEvidence).filter_by(submission_id=submission.id).all()
    assert len(snapshots) == 2
    assert snapshots[0].snapshot_metadata["filename"] == "contract.pdf"
    assert snapshots[1].snapshot_metadata["unresolved_comment_count"] == 0
    assert db_session.query(AcceptanceSubmission).count() == 1
    assert db_session.query(AcceptanceReview).count() == 1


def test_acceptance_models_are_registered_in_test_metadata(db_session):
    metadata_tables = set(inspect(db_session.get_bind()).get_table_names())
    assert "task_attachments" in metadata_tables
    assert "code_evidence" in metadata_tables
    assert "acceptance_submissions" in metadata_tables
    assert "acceptance_evidence" in metadata_tables
    assert "acceptance_reviews" in metadata_tables


def test_attachment_and_code_evidence_services_enforce_access_and_soft_delete(db_session, tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    owner, _participant, _manager, outsider, project, task = make_acceptance_project(db_session)
    TaskService(db_session).change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)

    attachment_service = AttachmentService(db_session)
    attachment = attachment_service.upload_task_attachment(
        owner,
        task.id,
        "../contract.pdf",
        "application/pdf",
        b"contract bytes",
    )
    assert attachment.filename == "contract.pdf"
    assert attachment.storage_key.startswith(f"tasks/{task.id}/")
    assert attachment.content_type == "application/pdf"
    assert attachment.size_bytes == len(b"contract bytes")
    assert attachment.task_id == task.id
    assert attachment.project_id == project.id
    assert attachment.uploaded_by_id == owner.id

    with pytest.raises(PermissionDeniedError):
        attachment_service.list_task_attachments(outsider, task.id)

    with pytest.raises(PermissionDeniedError):
        attachment_service.download_task_attachment(outsider, attachment.id)

    deleted_attachment = attachment_service.soft_delete_task_attachment(owner, attachment.id)
    assert deleted_attachment.deleted_at is not None

    code_service = CodeEvidenceService(db_session)
    for evidence_type in ("COMMIT", "PR", "CODE_REVIEW"):
        evidence = code_service.create_code_evidence(
            owner,
            task.id,
            payload(
                evidence_type=evidence_type,
                identifier=f"{evidence_type}-1",
                title=f"{evidence_type} evidence",
                reference_url="https://example.com/ref",
                status="APPROVED",
                unresolved_comment_count=0 if evidence_type == "CODE_REVIEW" else None,
                metadata={"manual": True},
            ),
        )
        assert evidence.evidence_type == evidence_type
    review = db_session.query(CodeEvidence).filter_by(evidence_type=CodeEvidenceType.CODE_REVIEW.value).one()
    assert review.unresolved_comment_count == 0


def test_acceptance_gate_returns_structured_failures_by_task_type(db_session):
    owner, _participant, _manager, _outsider, project, task = make_acceptance_project(db_session)
    service = TaskService(db_session)
    service.change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)
    gate = AcceptanceGateService(db_session).evaluate(task.id, owner, summary="Ready text")
    failed = {check.code: check for check in gate.checks if not check.passed}
    assert failed["WORK_LOG_REQUIRED"].action == "先填写工作日志"
    assert failed["CODE_EVIDENCE_REQUIRED"].message == "代码任务需要 Commit、PR/MR 或代码审核证据"
    assert all({"code", "passed", "message", "action"}.issubset(check.model_dump()) for check in gate.checks)

    WorkLogService(db_session).create_work_log(
        owner,
        task.id,
        payload(work_date=date.today(), hours=1, content="Implemented acceptance gate", is_blocked=True, blocked_reason="Waiting for reviewer"),
    )
    blocked_gate = AcceptanceGateService(db_session).evaluate(task.id, owner, summary="Ready for acceptance")
    assert any(check.code == "BLOCKER_UNRESOLVED" and not check.passed for check in blocked_gate.checks)

    document_task = service.create_task(
        owner,
        project.id,
        payload(title="Document task", owner_id=owner.id, participant_ids=[], task_type=TaskType.DOCUMENT.value),
    )
    service.change_status(owner, document_task.id, TaskStatus.IN_PROGRESS.value)
    WorkLogService(db_session).create_work_log(
        owner,
        document_task.id,
        payload(work_date=date.today(), hours=1, content="Prepared document"),
    )
    document_gate = AcceptanceGateService(db_session).evaluate(document_task.id, owner, summary="Ready for acceptance")
    assert any(check.code == "DOCUMENT_REQUIRED" and not check.passed for check in document_gate.checks)

    clean_review = CodeEvidenceService(db_session).create_code_evidence(
        owner,
        task.id,
        payload(
            evidence_type=CodeEvidenceType.CODE_REVIEW.value,
            identifier="CR-open",
            title="Review with comments",
            status="CHANGES_REQUESTED",
            unresolved_comment_count=2,
            metadata={},
        ),
    )
    code_gate = AcceptanceGateService(db_session).evaluate(
        task.id,
        owner,
        summary="Ready for acceptance",
        selected_code_evidence_ids=[clean_review.id],
    )
    assert any(check.code == "CODE_REVIEW_COMMENTS_OPEN" and not check.passed for check in code_gate.checks)


def test_acceptance_submission_is_transactional_and_snapshots_evidence(db_session):
    owner, _participant, _manager, _outsider, project, task = make_acceptance_project(db_session)
    service = TaskService(db_session)
    service.change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)

    with pytest.raises(AcceptanceGateFailedError):
        AcceptanceSubmissionService(db_session).submit(
            task.id,
            AcceptanceSubmitRequest(summary="Ready for acceptance", evidence=[]),
            owner,
        )
    assert db_session.query(AcceptanceSubmission).count() == 0

    WorkLogService(db_session).create_work_log(
        owner,
        task.id,
        payload(work_date=date.today(), hours=1, content="Implemented code evidence path"),
    )
    db_session.add(Subtask(task_id=task.id, title="Write tests", is_completed=True, position=1))
    code_evidence = CodeEvidenceService(db_session).create_code_evidence(
        owner,
        task.id,
        payload(
            evidence_type=CodeEvidenceType.COMMIT.value,
            identifier="abc123",
            title="Acceptance implementation",
            status="MERGED",
            unresolved_comment_count=None,
            metadata={"branch": "main"},
        ),
    )

    submission = AcceptanceSubmissionService(db_session).submit(
        task.id,
        AcceptanceSubmitRequest(
            summary="Ready for acceptance",
            evidence=[{"source_type": "COMMIT", "source_id": code_evidence.id}],
        ),
        owner,
    )
    db_session.refresh(task)
    assert submission.status == AcceptanceSubmissionStatus.SUBMITTED.value
    assert submission.gate_snapshot["can_submit"] is True
    assert task.status == TaskStatus.IN_REVIEW.value
    assert next(column for column in project.columns if column.id == task.column_id).status == TaskStatus.IN_REVIEW.value
    assert db_session.query(AcceptanceEvidence).filter_by(submission_id=submission.id).count() >= 2

    with pytest.raises(AcceptanceSubmissionConflictError):
        AcceptanceSubmissionService(db_session).submit(
            task.id,
            AcceptanceSubmitRequest(
                summary="Already in review",
                evidence=[{"source_type": "COMMIT", "source_id": code_evidence.id}],
            ),
            owner,
        )

    move_to_rejected(task, resolve_acceptance_column(db_session, task, TaskStatus.REJECTED.value))
    db_session.commit()
    service.change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)
    second = AcceptanceSubmissionService(db_session).submit(
        task.id,
        AcceptanceSubmitRequest(
            summary="Resubmitted after rejection",
            evidence=[{"source_type": "COMMIT", "source_id": code_evidence.id}],
        ),
        owner,
    )
    assert second.id != submission.id
    assert db_session.query(AcceptanceSubmission).count() == 2


def create_acceptance_api_project(client):
    from tests.test_task_execution import create_api_project
    from tests.test_team_project import auth_headers, current_user_id

    owner_headers, owner_id, _team_id, project_id = create_api_project(client)
    return owner_headers, owner_id, project_id


def test_acceptance_api_gate_evidence_and_submission_flow(client):
    owner_headers, owner_id, project_id = create_acceptance_api_project(client)
    task = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={"title": "Acceptance API task", "owner_id": owner_id, "participant_ids": [], "task_type": "CODE"},
        headers=owner_headers,
    ).json()
    task_id = task["id"]
    client.patch(f"/api/v1/tasks/{task_id}/status", json={"status": "IN_PROGRESS"}, headers=owner_headers)

    gate = client.get(f"/api/v1/tasks/{task_id}/acceptance-gate?summary=Ready%20text", headers=owner_headers)
    assert gate.status_code == 200
    assert any(check["code"] == "WORK_LOG_REQUIRED" for check in gate.json()["checks"])

    failed_submit = client.post(
        f"/api/v1/tasks/{task_id}/acceptance-submissions",
        json={"summary": "Ready for acceptance", "evidence": []},
        headers=owner_headers,
    )
    assert failed_submit.status_code == 400
    assert failed_submit.json()["detail"]["can_submit"] is False

    client.post(
        f"/api/v1/tasks/{task_id}/work-logs",
        json={"work_date": date.today().isoformat(), "hours": 1, "content": "Implemented API acceptance path"},
        headers=owner_headers,
    )
    code_evidence = client.post(
        f"/api/v1/tasks/{task_id}/code-evidence",
        json={
            "evidence_type": "COMMIT",
            "identifier": "abc123",
            "title": "Acceptance API commit",
            "status": "MERGED",
            "metadata": {"manual": True},
        },
        headers=owner_headers,
    )
    assert code_evidence.status_code == 201
    code_id = code_evidence.json()["id"]
    listed_code = client.get(f"/api/v1/tasks/{task_id}/code-evidence", headers=owner_headers)
    assert listed_code.status_code == 200
    assert listed_code.json()[0]["id"] == code_id

    submitted = client.post(
        f"/api/v1/tasks/{task_id}/acceptance-submissions",
        json={"summary": "Ready for acceptance", "evidence": [{"source_type": "COMMIT", "source_id": code_id}]},
        headers=owner_headers,
    )
    assert submitted.status_code == 201
    assert submitted.json()["task_status"] == "IN_REVIEW"

    history = client.get(f"/api/v1/tasks/{task_id}/acceptance-submissions", headers=owner_headers)
    evidence = client.get(f"/api/v1/tasks/{task_id}/acceptance-evidence", headers=owner_headers)
    assert history.status_code == 200
    assert history.json()[0]["status"] == "SUBMITTED"
    assert evidence.status_code == 200
    assert evidence.json()


def test_acceptance_api_attachment_routes_are_protected(client, tmp_path, monkeypatch):
    from tests.test_team_project import auth_headers

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    owner_headers, owner_id, project_id = create_acceptance_api_project(client)
    outsider_headers = auth_headers(client, "acceptance-api-outsider@example.com", "Outsider")
    task = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={"title": "Document API task", "owner_id": owner_id, "participant_ids": [], "task_type": "DOCUMENT"},
        headers=owner_headers,
    ).json()
    task_id = task["id"]
    client.patch(f"/api/v1/tasks/{task_id}/status", json={"status": "IN_PROGRESS"}, headers=owner_headers)

    upload = client.post(
        f"/api/v1/tasks/{task_id}/attachments",
        files={"file": ("contract.pdf", b"contract bytes", "application/pdf")},
        headers=owner_headers,
    )
    assert upload.status_code == 201
    attachment_id = upload.json()["id"]
    assert upload.json()["filename"] == "contract.pdf"

    outsider_list = client.get(f"/api/v1/tasks/{task_id}/attachments", headers=outsider_headers)
    outsider_download = client.get(f"/api/v1/tasks/{task_id}/attachments/{attachment_id}/download", headers=outsider_headers)
    download = client.get(f"/api/v1/tasks/{task_id}/attachments/{attachment_id}/download", headers=owner_headers)
    deleted = client.delete(f"/api/v1/tasks/{task_id}/attachments/{attachment_id}", headers=owner_headers)

    assert outsider_list.status_code == 403
    assert outsider_download.status_code == 403
    assert download.status_code == 200
    assert download.content == b"contract bytes"
    assert deleted.status_code == 200
    assert deleted.json()["deleted_at"] is not None


def create_submitted_code_task(db_session, submitter=None):
    owner, participant, manager, outsider, project, task = make_acceptance_project(db_session)
    actor = submitter or owner
    TaskService(db_session).change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)
    WorkLogService(db_session).create_work_log(
        actor,
        task.id,
        payload(work_date=date.today(), hours=1, content="Prepared reviewable code evidence"),
    )
    code_evidence = CodeEvidenceService(db_session).create_code_evidence(
        actor,
        task.id,
        payload(
            evidence_type=CodeEvidenceType.CODE_REVIEW.value,
            identifier="CR-approved",
            title="Approved code review",
            status="APPROVED",
            unresolved_comment_count=0,
            metadata={},
        ),
    )
    submission = AcceptanceSubmissionService(db_session).submit(
        task.id,
        AcceptanceSubmitRequest(
            summary="Ready for final Review",
            evidence=[{"source_type": "CODE_REVIEW", "source_id": code_evidence.id}],
        ),
        actor,
    )
    db_session.refresh(task)
    return owner, participant, manager, outsider, project, task, submission, code_evidence


def test_acceptance_review_service_approval_rejection_and_supplement_transitions(db_session):
    owner, participant, _manager, _outsider, _project, task, submission, code_evidence = create_submitted_code_task(db_session)
    assert task.status == TaskStatus.IN_REVIEW.value
    assert code_evidence.status == "APPROVED"

    with pytest.raises(PermissionDeniedError):
        AcceptanceReviewService(db_session).review(task.id, AcceptanceReviewRequest(result="APPROVED"), participant)

    approved = AcceptanceReviewService(db_session).review(task.id, AcceptanceReviewRequest(result="APPROVED"), owner)
    db_session.refresh(task)
    db_session.refresh(submission)
    assert approved.result == AcceptanceReviewResult.APPROVED.value
    assert submission.status == AcceptanceSubmissionStatus.APPROVED.value
    assert task.status == TaskStatus.DONE.value

    with pytest.raises(InvalidTaskStatusTransitionError):
        move_to_in_review(task, resolve_acceptance_column(db_session, task, TaskStatus.IN_REVIEW.value))

    owner, _participant, manager, _outsider, _project, reject_task, reject_submission, _code = create_submitted_code_task(db_session)
    rejected = AcceptanceReviewService(db_session).review(
        reject_task.id,
        AcceptanceReviewRequest(result="REJECTED", comment="Implementation needs more evidence"),
        manager,
    )
    db_session.refresh(reject_task)
    db_session.refresh(reject_submission)
    assert rejected.result == AcceptanceReviewResult.REJECTED.value
    assert reject_submission.status == AcceptanceSubmissionStatus.REJECTED.value
    assert reject_task.status == TaskStatus.REJECTED.value

    owner, _participant, _manager, _outsider, _project, supplement_task, supplement_submission, _code = create_submitted_code_task(
        db_session
    )
    supplement = AcceptanceReviewService(db_session).review(
        supplement_task.id,
        AcceptanceReviewRequest(result="NEEDS_EVIDENCE", comment="Please attach final demo proof"),
        owner,
    )
    db_session.refresh(supplement_task)
    db_session.refresh(supplement_submission)
    assert supplement.result == AcceptanceReviewResult.NEEDS_EVIDENCE.value
    assert supplement_submission.status == AcceptanceSubmissionStatus.NEEDS_EVIDENCE.value
    assert supplement_task.status == TaskStatus.IN_REVIEW.value


def test_acceptance_review_comment_validation_and_resubmission_history(db_session):
    owner, _participant, manager, _outsider, _project, task, _submission, code_evidence = create_submitted_code_task(db_session)

    with pytest.raises(ValidationError):
        AcceptanceReviewRequest(result="REJECTED", comment="short")

    with pytest.raises(ValidationError):
        AcceptanceReviewRequest(result="NEEDS_EVIDENCE", comment="short")

    AcceptanceReviewService(db_session).review(
        task.id,
        AcceptanceReviewRequest(result="REJECTED", comment="Rejected with clear reason"),
        manager,
    )
    db_session.refresh(task)
    assert task.status == TaskStatus.REJECTED.value

    TaskService(db_session).change_status(owner, task.id, TaskStatus.IN_PROGRESS.value)
    resubmission = AcceptanceSubmissionService(db_session).submit(
        task.id,
        AcceptanceSubmitRequest(
            summary="Resubmitted with requested proof",
            evidence=[{"source_type": "CODE_REVIEW", "source_id": code_evidence.id}],
        ),
        owner,
    )
    assert resubmission.status == AcceptanceSubmissionStatus.SUBMITTED.value
    assert db_session.query(AcceptanceSubmission).filter_by(task_id=task.id).count() == 2
    assert db_session.query(AcceptanceReview).filter_by(task_id=task.id).count() == 1


def submit_acceptance_api_task(client, owner_headers, owner_id, project_id, title):
    task = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={"title": title, "owner_id": owner_id, "participant_ids": [], "task_type": "CODE"},
        headers=owner_headers,
    ).json()
    task_id = task["id"]
    client.patch(f"/api/v1/tasks/{task_id}/status", json={"status": "IN_PROGRESS"}, headers=owner_headers)
    client.post(
        f"/api/v1/tasks/{task_id}/work-logs",
        json={"work_date": date.today().isoformat(), "hours": 1, "content": "Prepared acceptance Review API"},
        headers=owner_headers,
    )
    code_evidence = client.post(
        f"/api/v1/tasks/{task_id}/code-evidence",
        json={
            "evidence_type": "CODE_REVIEW",
            "identifier": f"CR-{task_id}",
            "title": "Approved code review",
            "status": "APPROVED",
            "unresolved_comment_count": 0,
        },
        headers=owner_headers,
    ).json()
    client.post(
        f"/api/v1/tasks/{task_id}/acceptance-submissions",
        json={
            "summary": "Ready for acceptance Review",
            "evidence": [{"source_type": "CODE_REVIEW", "source_id": code_evidence["id"]}],
        },
        headers=owner_headers,
    )
    return task_id


def test_acceptance_review_api_approve_reject_supplement_and_history(client):
    owner_headers, owner_id, project_id = create_acceptance_api_project(client)

    approved_task_id = submit_acceptance_api_task(client, owner_headers, owner_id, project_id, "Approve API task")
    approved = client.post(
        f"/api/v1/tasks/{approved_task_id}/acceptance-reviews",
        json={"result": "APPROVED"},
        headers=owner_headers,
    )
    assert approved.status_code == 201
    assert approved.json()["task_status"] == "DONE"

    rejected_task_id = submit_acceptance_api_task(client, owner_headers, owner_id, project_id, "Reject API task")
    rejected = client.post(
        f"/api/v1/tasks/{rejected_task_id}/acceptance-reviews",
        json={"result": "REJECTED", "comment": "Needs implementation changes"},
        headers=owner_headers,
    )
    assert rejected.status_code == 201
    assert rejected.json()["task_status"] == "REJECTED"

    supplement_task_id = submit_acceptance_api_task(client, owner_headers, owner_id, project_id, "Supplement API task")
    supplement = client.post(
        f"/api/v1/tasks/{supplement_task_id}/acceptance-reviews",
        json={"result": "NEEDS_EVIDENCE", "comment": "Please provide demo screenshot"},
        headers=owner_headers,
    )
    history = client.get(f"/api/v1/tasks/{supplement_task_id}/acceptance-submissions", headers=owner_headers)
    assert supplement.status_code == 201
    assert supplement.json()["task_status"] == "IN_REVIEW"
    assert history.status_code == 200
    assert history.json()[0]["status"] == "NEEDS_EVIDENCE"
    assert history.json()[0]["reviews"][0]["comment"] == "Please provide demo screenshot"
    assert history.json()[0]["gate_snapshot"]["can_submit"] is True
    assert history.json()[0]["evidence"][0]["metadata"]


def test_phase4_demo_seed_uses_acceptance_services_and_stays_in_scope():
    source = py_inspect.getsource(seed_phase4_acceptance_scenarios)
    assert "AcceptanceSubmissionService" in source
    assert "AcceptanceReviewService" in source
    assert "AttachmentService" in source
    assert "CodeEvidenceService" in source
    assert "CR-open-comments" in source
    assert "CR-clean" in source
    assert "github" not in source.lower()
    assert "gitlab" not in source.lower()
    assert "ai review" not in source.lower()
