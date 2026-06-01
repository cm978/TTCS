import os
from datetime import date
from types import SimpleNamespace

from sqlalchemy import select

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.acceptance import CodeEvidence, TaskAttachment
from app.models.project import Project
from app.models.task import Task, TaskStatus
from app.models.team import Team
from app.schemas.acceptance import AcceptanceReviewRequest, AcceptanceSubmitRequest
from app.schemas.auth import RegisterRequest
from app.services.acceptance_review_service import AcceptanceReviewService
from app.services.acceptance_submission_service import AcceptanceSubmissionService
from app.services.attachment_service import AttachmentService
from app.services.auth_service import AuthService, DuplicateEmailError
from app.services.code_evidence_service import CodeEvidenceService
from app.services.project_service import ProjectService
from app.services.task_service import TaskService
from app.services.team_service import DuplicateTeamError, TeamService
from app.services.work_log_service import WorkLogService


def payload(**kwargs):
    return SimpleNamespace(**kwargs)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    email = os.getenv("DEMO_USER_EMAIL", "demo@example.com")
    password = os.getenv("DEMO_USER_PASSWORD", "DemoPass123!")
    display_name = os.getenv("DEMO_USER_DISPLAY_NAME", "TTCS Demo User")

    with SessionLocal() as db:
        service = AuthService(db)
        try:
            user = service.register(RegisterRequest(email=email, password=password, display_name=display_name))
            print(f"Created local demo user: {email}")
        except DuplicateEmailError:
            user = service.get_by_email(email)
            print(f"Local demo user already exists: {email}")
        if user is None:
            raise RuntimeError("Demo user could not be loaded")

        team = db.scalar(select(Team).where(Team.name == "TTCS Demo Team"))
        if team is None:
            try:
                team = TeamService(db).create_team(user, payload(name="TTCS Demo Team", description="Local Phase 3 demo data"))
                print("Created local demo team: TTCS Demo Team")
            except DuplicateTeamError:
                team = db.scalar(select(Team).where(Team.name == "TTCS Demo Team"))

        if team is None:
            raise RuntimeError("Demo team could not be loaded")

        project = db.scalar(select(Project).where(Project.team_id == team.id, Project.name == "Phase 3 Demo Project"))
        if project is None:
            project = ProjectService(db).create_project(
                user,
                team.id,
                payload(name="Phase 3 Demo Project", description="Task execution, work-log, and blocker smoke project"),
            )
            print("Created local demo project: Phase 3 Demo Project")

        task_service = TaskService(db)
        work_log_service = WorkLogService(db)
        existing_tasks = task_service.db.scalar(select(Project).where(Project.id == project.id))
        if existing_tasks is None:
            raise RuntimeError("Demo project could not be reloaded")

        if not project.columns:
            db.refresh(project)

        existing_task = db.scalar(select(Task).where(Task.project_id == project.id, Task.title == "Phase 3 smoke task"))
        if existing_task is None:
            task = task_service.create_task(
                user,
                project.id,
                payload(
                    title="Phase 3 smoke task",
                    description="Create a real work log, blocker, and task detail trail for local review.",
                    owner_id=user.id,
                    participant_ids=[],
                    task_type="CODE",
                    priority="HIGH",
                    labels=["demo", "phase-3"],
                ),
            )
            task_service.create_subtask(user, task.id, payload(title="Open the task drawer"))
            task_service.create_subtask(user, task.id, payload(title="Record a blocker work log"))
            work_log_service.create_work_log(
                user,
                task.id,
                payload(
                    work_date=date.today(),
                    hours=1,
                    content="Created local Phase 3 demo task execution trail.",
                    work_type="DEMO",
                    is_blocked=True,
                    blocked_reason="Waiting for smoke reviewer confirmation",
                    commit_hash="demo-local",
                    branch_name="local-demo",
                    repository_url="",
                ),
            )
            print("Created local Phase 3 task/work-log/blocker demo data")

        if os.getenv("DEMO_PHASE4_ACCEPTANCE", "").lower() in {"1", "true", "yes"}:
            seed_phase4_acceptance_scenarios(db, user, project)


def seed_phase4_acceptance_scenarios(db, user, project: Project) -> None:
    task_service = TaskService(db)
    work_logs = WorkLogService(db)
    attachments = AttachmentService(db)
    code_evidence = CodeEvidenceService(db)
    submissions = AcceptanceSubmissionService(db)
    reviews = AcceptanceReviewService(db)

    blocked = _ensure_task(task_service, user, project.id, "Phase 4 blocked gate demo", "GENERAL")
    _ensure_in_progress(task_service, user, blocked.id)
    if not blocked.is_blocked:
        work_logs.create_work_log(
            user,
            blocked.id,
            payload(
                work_date=date.today(),
                hours=1,
                content="Demonstrate BLOCKER_UNRESOLVED acceptance gate.",
                work_type="DEMO",
                is_blocked=True,
                blocked_reason="Waiting for acceptance demo unblock",
            ),
        )

    general = _ensure_task(task_service, user, project.id, "Phase 4 general acceptance demo", "GENERAL")
    _ensure_in_progress(task_service, user, general.id)
    _ensure_work_log(work_logs, user, general.id, "General task evidence ready for acceptance.")
    if not _has_submission(db, general.id):
        submissions.submit(general.id, AcceptanceSubmitRequest(summary="General task ready for Review", evidence=[]), user)
        reviews.review(general.id, AcceptanceReviewRequest(result="APPROVED"), user)

    document = _ensure_task(task_service, user, project.id, "Phase 4 document evidence demo", "DOCUMENT")
    _ensure_in_progress(task_service, user, document.id)
    _ensure_work_log(work_logs, user, document.id, "Document task prepared for acceptance.")
    attachment = _ensure_attachment(attachments, user, document.id, "phase-4-demo-document.txt")
    if not _has_submission(db, document.id):
        submissions.submit(
            document.id,
            AcceptanceSubmitRequest(
                summary="Document task ready for Review",
                evidence=[{"source_type": "ATTACHMENT", "source_id": attachment.id}],
            ),
            user,
        )

    code = _ensure_task(task_service, user, project.id, "Phase 4 code evidence demo", "CODE")
    _ensure_in_progress(task_service, user, code.id)
    _ensure_work_log(work_logs, user, code.id, "Code task prepared for acceptance.")
    _ensure_code_evidence(
        code_evidence,
        user,
        code.id,
        "CODE_REVIEW",
        "CR-open-comments",
        "Review with unresolved comments",
        "CHANGES_REQUESTED",
        2,
        {"demo": "gate-failure"},
    )
    clean_review = _ensure_code_evidence(
        code_evidence,
        user,
        code.id,
        "CODE_REVIEW",
        "CR-clean",
        "Review approved with zero comments",
        "APPROVED",
        0,
        {"demo": "gate-pass"},
    )
    if not _has_submission(db, code.id):
        submissions.submit(
            code.id,
            AcceptanceSubmitRequest(
                summary="Code task ready for Review",
                evidence=[{"source_type": "CODE_REVIEW", "source_id": clean_review.id}],
            ),
            user,
        )
        reviews.review(code.id, AcceptanceReviewRequest(result="NEEDS_EVIDENCE", comment="Please attach final demo proof"), user)

    rejected = _ensure_task(task_service, user, project.id, "Phase 4 rejected resubmission demo", "CODE")
    _ensure_in_progress(task_service, user, rejected.id)
    _ensure_work_log(work_logs, user, rejected.id, "Rejected task prepared for first Review.")
    rejected_evidence = _ensure_code_evidence(
        code_evidence,
        user,
        rejected.id,
        "COMMIT",
        "demo-resubmit",
        "Resubmission commit",
        "RECORDED",
        None,
        {"demo": "resubmission"},
    )
    if not _has_submission(db, rejected.id):
        submissions.submit(
            rejected.id,
            AcceptanceSubmitRequest(
                summary="First submission for rejection demo",
                evidence=[{"source_type": "COMMIT", "source_id": rejected_evidence.id}],
            ),
            user,
        )
        reviews.review(rejected.id, AcceptanceReviewRequest(result="REJECTED", comment="Needs clearer demo evidence"), user)
        task_service.change_status(user, rejected.id, TaskStatus.IN_PROGRESS.value)
        submissions.submit(
            rejected.id,
            AcceptanceSubmitRequest(
                summary="Resubmitted with clearer evidence",
                evidence=[{"source_type": "COMMIT", "source_id": rejected_evidence.id}],
            ),
            user,
        )

    print("Created local Phase 4 acceptance demo scenarios")


def _ensure_task(task_service: TaskService, user, project_id: int, title: str, task_type: str) -> Task:
    existing = task_service.db.scalar(select(Task).where(Task.project_id == project_id, Task.title == title))
    if existing is not None:
        return existing
    return task_service.create_task(
        user,
        project_id,
        payload(
            title=title,
            description="Local Phase 4 acceptance demo scenario.",
            owner_id=user.id,
            participant_ids=[],
            task_type=task_type,
            priority="HIGH",
            labels=["demo", "phase-4"],
        ),
    )


def _ensure_in_progress(task_service: TaskService, user, task_id: int) -> None:
    task = task_service.db.get(Task, task_id)
    if task is not None and task.status in {TaskStatus.TODO.value, TaskStatus.REJECTED.value}:
        task_service.change_status(user, task_id, TaskStatus.IN_PROGRESS.value)


def _ensure_work_log(work_logs: WorkLogService, user, task_id: int, content: str) -> None:
    if not work_logs.list_task_logs(user, task_id):
        work_logs.create_work_log(user, task_id, payload(work_date=date.today(), hours=1, content=content, work_type="DEMO"))


def _ensure_attachment(attachments: AttachmentService, user, task_id: int, filename: str) -> TaskAttachment:
    for attachment in attachments.list_task_attachments(user, task_id):
        if attachment.filename == filename:
            return attachment
    return attachments.upload_task_attachment(
        user,
        task_id,
        filename,
        "text/plain",
        b"Phase 4 document evidence demo",
    )


def _ensure_code_evidence(
    code_evidence: CodeEvidenceService,
    user,
    task_id: int,
    evidence_type: str,
    identifier: str,
    title: str,
    status: str,
    unresolved_comment_count: int | None,
    metadata: dict,
) -> CodeEvidence:
    for evidence in code_evidence.list_task_code_evidence(user, task_id):
        if evidence.evidence_type == evidence_type and evidence.identifier == identifier:
            return evidence
    return code_evidence.create_code_evidence(
        user,
        task_id,
        payload(
            evidence_type=evidence_type,
            identifier=identifier,
            title=title,
            status=status,
            unresolved_comment_count=unresolved_comment_count,
            metadata=metadata,
        ),
    )


def _has_submission(db, task_id: int) -> bool:
    from app.models.acceptance import AcceptanceSubmission

    return db.scalar(select(AcceptanceSubmission.id).where(AcceptanceSubmission.task_id == task_id)) is not None


if __name__ == "__main__":
    main()
