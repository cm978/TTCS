from datetime import date, datetime, timezone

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
from app.models.task import TaskParticipant, TaskStatus, TaskType, WorkLog
from app.models.team import TeamMember, TeamRole
from app.schemas.acceptance import AcceptanceReviewRequest, AcceptanceSubmitRequest, CodeEvidenceCreateRequest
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


def make_acceptance_project(db_session):
    owner = make_user(db_session, "acceptance-owner@example.com")
    participant = make_user(db_session, "acceptance-participant@example.com")
    manager = make_user(db_session, "acceptance-manager@example.com")
    outsider = make_user(db_session, "acceptance-outsider@example.com")
    team = TeamService(db_session).create_team(owner, payload(name="Acceptance Team", description=None))
    project = ProjectService(db_session).create_project(owner, team.id, payload(name="Acceptance Launch", description=None))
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
    team_admin = make_user(db_session, "acceptance-team-admin@example.com")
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
