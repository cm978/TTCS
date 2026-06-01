from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.acceptance import CodeEvidence, CodeEvidenceType, TaskAttachment
from app.models.task import Subtask, Task, TaskStatus, TaskType, WorkLog
from app.models.user import User
from app.schemas.acceptance import AcceptanceGateCheck, AcceptanceGateResult
from app.services.permissions import PermissionDeniedError, ensure_acceptance_submitter, ensure_task_visible
from app.services.work_log_service import WorkLogService


class AcceptanceGateFailedError(ValueError):
    def __init__(self, result: AcceptanceGateResult) -> None:
        super().__init__("Acceptance gate failed")
        self.result = result


class AcceptanceGateService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def evaluate(
        self,
        task_id: int,
        actor: User,
        summary: str | None = None,
        selected_attachment_ids: list[int] | None = None,
        selected_code_evidence_ids: list[int] | None = None,
    ) -> AcceptanceGateResult:
        task = ensure_task_visible(self.db, actor, task_id)
        selected_attachment_ids = selected_attachment_ids or []
        selected_code_evidence_ids = selected_code_evidence_ids or []
        checks: list[AcceptanceGateCheck] = []

        checks.append(self._actor_can_submit(actor, task))
        checks.append(self._subtasks_completed(task))
        checks.append(self._summary_required(summary))
        checks.append(self._work_log_required(task))
        checks.append(self._blocker_unresolved(task))

        if task.task_type == TaskType.DOCUMENT.value:
            checks.append(self._document_required(task, selected_attachment_ids))
        if task.task_type == TaskType.CODE.value:
            checks.append(self._code_evidence_required(task, selected_code_evidence_ids))
            checks.extend(self._code_review_comments_open(task, selected_code_evidence_ids))

        return AcceptanceGateResult(
            task_id=task.id,
            task_type=task.task_type,
            can_submit=all(check.passed for check in checks),
            checks=checks,
        )

    def _actor_can_submit(self, actor: User, task: Task) -> AcceptanceGateCheck:
        try:
            ensure_acceptance_submitter(self.db, actor, task.id)
            status_ok = task.status in {TaskStatus.IN_PROGRESS.value, TaskStatus.REJECTED.value}
            return AcceptanceGateCheck(
                code="ACTOR_CAN_SUBMIT",
                label="提交权限",
                passed=status_ok,
                message="可以提交验收" if status_ok else "当前状态不可提交验收",
                action=None if status_ok else "先将任务推进到进行中或打回修改状态",
            )
        except PermissionDeniedError:
            return AcceptanceGateCheck(
                code="ACTOR_CAN_SUBMIT",
                label="提交权限",
                passed=False,
                message="你不是任务参与者、Owner 或项目经理",
                action="请联系任务 Owner 添加参与权限",
            )

    def _subtasks_completed(self, task: Task) -> AcceptanceGateCheck:
        total = self.db.scalar(select(func.count()).select_from(Subtask).where(Subtask.task_id == task.id)) or 0
        incomplete = (
            self.db.scalar(
                select(func.count()).select_from(Subtask).where(Subtask.task_id == task.id, Subtask.is_completed.is_(False))
            )
            or 0
        )
        passed = total == 0 or incomplete == 0
        return AcceptanceGateCheck(
            code="SUBTASKS_COMPLETED",
            label="子任务",
            passed=passed,
            message="子任务已完成" if passed else f"还有 {incomplete} 个子任务未完成",
            action=None if passed else "完成或移除未完成子任务",
            evidence=[{"total": total, "incomplete": incomplete}],
        )

    def _summary_required(self, summary: str | None) -> AcceptanceGateCheck:
        passed = len((summary or "").strip()) >= 10
        return AcceptanceGateCheck(
            code="SUMMARY_REQUIRED",
            label="验收说明",
            passed=passed,
            message="验收说明已填写" if passed else "验收说明至少需要 10 个字符",
            action=None if passed else "补充验收说明",
        )

    def _work_log_required(self, task: Task) -> AcceptanceGateCheck:
        count = self.db.scalar(
            select(func.count()).select_from(WorkLog).where(WorkLog.task_id == task.id, WorkLog.deleted_at.is_(None))
        )
        passed = bool(count)
        return AcceptanceGateCheck(
            code="WORK_LOG_REQUIRED",
            label="工作日志",
            passed=passed,
            message="已有工作日志" if passed else "缺少可用工作日志",
            action=None if passed else "先填写工作日志",
            evidence=[{"count": count or 0}],
        )

    def _blocker_unresolved(self, task: Task) -> AcceptanceGateCheck:
        WorkLogService(self.db).recompute_task_blocker_state(task.id, commit=False)
        self.db.refresh(task)
        passed = not task.is_blocked
        return AcceptanceGateCheck(
            code="BLOCKER_UNRESOLVED",
            label="阻塞状态",
            passed=passed,
            message="没有未解除阻塞" if passed else f"仍有未解除阻塞：{task.current_blocker_summary}",
            action=None if passed else "先解除阻塞",
        )

    def _document_required(self, task: Task, selected_attachment_ids: list[int]) -> AcceptanceGateCheck:
        attachments = self._selected_attachments(task, selected_attachment_ids)
        passed = bool(attachments)
        return AcceptanceGateCheck(
            code="DOCUMENT_REQUIRED",
            label="文档证据",
            passed=passed,
            message="已选择文档证据" if passed else "文档任务需要至少一个附件证据",
            action=None if passed else "上传或选择交付文档",
            evidence=[{"id": item.id, "filename": item.filename} for item in attachments],
        )

    def _code_evidence_required(self, task: Task, selected_code_evidence_ids: list[int]) -> AcceptanceGateCheck:
        evidence = self._selected_code_evidence(task, selected_code_evidence_ids)
        passed = bool(evidence)
        return AcceptanceGateCheck(
            code="CODE_EVIDENCE_REQUIRED",
            label="代码证据",
            passed=passed,
            message="已选择代码证据" if passed else "代码任务需要 Commit、PR/MR 或代码审核证据",
            action=None if passed else "添加或选择代码证据",
            evidence=[{"id": item.id, "type": item.evidence_type, "title": item.title} for item in evidence],
        )

    def _code_review_comments_open(self, task: Task, selected_code_evidence_ids: list[int]) -> list[AcceptanceGateCheck]:
        checks: list[AcceptanceGateCheck] = []
        for evidence in self._selected_code_evidence(task, selected_code_evidence_ids):
            if evidence.evidence_type != CodeEvidenceType.CODE_REVIEW.value:
                continue
            unresolved = evidence.unresolved_comment_count or 0
            passed = unresolved == 0
            checks.append(
                AcceptanceGateCheck(
                    code="CODE_REVIEW_COMMENTS_OPEN",
                    label="代码审核评论",
                    passed=passed,
                    message="代码审核无未解决评论" if passed else f"代码审核仍有 {unresolved} 条未解决评论",
                    action=None if passed else "先解决代码审核评论",
                    evidence=[{"id": evidence.id, "unresolved_comment_count": unresolved}],
                )
            )
        return checks

    def _selected_attachments(self, task: Task, selected_attachment_ids: list[int]) -> list[TaskAttachment]:
        if not selected_attachment_ids:
            return []
        return list(
            self.db.scalars(
                select(TaskAttachment).where(
                    TaskAttachment.task_id == task.id,
                    TaskAttachment.id.in_(selected_attachment_ids),
                    TaskAttachment.deleted_at.is_(None),
                )
            )
        )

    def _selected_code_evidence(self, task: Task, selected_code_evidence_ids: list[int]) -> list[CodeEvidence]:
        if not selected_code_evidence_ids:
            return []
        return list(
            self.db.scalars(
                select(CodeEvidence).where(
                    CodeEvidence.task_id == task.id,
                    CodeEvidence.id.in_(selected_code_evidence_ids),
                    CodeEvidence.deleted_at.is_(None),
                )
            )
        )
