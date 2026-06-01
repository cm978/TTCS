# Phase 4: 证据门禁与人工验收核心 - Context

**Gathered:** 2026-06-01
**Status:** Ready for planning

<domain>
## Phase Boundary

Phase 4 implements TTCS's core acceptance capability: a task cannot become complete until it passes type-specific evidence gates, is submitted for acceptance, and is reviewed by the task Owner or a project manager.

This phase connects Phase 3 task execution data to a trustworthy completion path. It must add acceptance submissions, gate results, document/code evidence, evidence snapshots, human Review decisions, rejection and supplement-evidence records, and append-only acceptance history. It does not implement real GitHub/GitLab synchronization, real AI/Agent review, Phase 5 workbench queues, notification center, project reports, task reopening after DONE, or full document-management enhancements beyond what Phase 4 evidence needs.

</domain>

<decisions>
## Implementation Decisions

### 提交验收入口与门禁反馈

- **D-01:** Acceptance submission is centered on the full task detail page, not the board drawer.
- **D-02:** The task drawer may show a lightweight acceptance readiness hint and a navigation entry to the full task detail page.
- **D-03:** The full task detail page owns acceptance submission, gate failure display, evidence selection, supplement requests, Review actions, and acceptance history.
- **D-04:** Gate failure reasons must be grouped by gate item rather than collapsed into a single generic error.
- **D-05:** Each gate item should show pass/fail state, failure reason, and concrete next action such as write a work log, resolve blockers, add an attachment, add code evidence, or expand the acceptance summary.
- **D-06:** The task detail page should run a live acceptance precheck so users can see missing gate items before submitting.
- **D-07:** Submission must still run a backend transaction-time strong gate check before creating the acceptance submission or moving the task to review, because frontend state may be stale.
- **D-08:** Every acceptance submission requires an acceptance summary of at least 10 characters.
- **D-09:** Evidence requirements are task-type specific: general tasks rely on logs/subtasks/summary/blocker state, document tasks also require document evidence, and code tasks also require code evidence.

### 三类任务的证据要求

- **D-10:** Document tasks must support project/task attachment upload and selecting at least one accessible attachment as acceptance evidence.
- **D-11:** Attachment handling in this phase must preserve file metadata, access-control data, task evidence association, download access, and soft-delete state.
- **D-12:** Document evidence cannot be reduced to a plain external link field or placeholder evidence record.
- **D-13:** Code tasks use manual or simulated structured code evidence in Phase 4.
- **D-14:** Structured code evidence must support Commit, PR/MR, and code review record evidence types.
- **D-15:** Code evidence fields should include enough metadata for review and gate checks, such as identifier, title or summary, link/reference, status, and unresolved comment count where relevant.
- **D-16:** Phase 4 must not connect to real Git platforms or depend on webhooks/API synchronization.
- **D-17:** If a code review record is selected as evidence, unresolved comment count must be 0 or the gate fails.
- **D-18:** Code review approval is evidence only; it never directly completes a task without TTCS acceptance Review.
- **D-19:** Acceptance submission must save an evidence reference snapshot, including selected attachments/code evidence, gate result, and acceptance summary.
- **D-20:** Later edits, renames, or soft deletion of source evidence must not rewrite the historical snapshot used for a submitted acceptance.

### Review 决策与状态流转

- **D-21:** Task Owner and project managers can execute acceptance Review.
- **D-22:** Ordinary task participants can submit acceptance but cannot Review or directly complete the task.
- **D-23:** A successful acceptance submission moves the task to `IN_REVIEW` / `待验收`.
- **D-24:** A Review approval moves the task to `DONE` / `已完成`.
- **D-25:** A Review rejection moves the task to `REJECTED` / `打回修改`.
- **D-26:** Rejection requires a rejection reason of at least 10 characters.
- **D-27:** A supplement-evidence request keeps the task in `IN_REVIEW` / `待验收`.
- **D-28:** Supplement-evidence requests are distinct from rejection: supplement means evidence is incomplete, while rejection means the submitted work did not pass Review.
- **D-29:** A task in `REJECTED` should re-enter the existing execution/submission path before it can be accepted again.
- **D-30:** Acceptance submission, Review decision, task status update, gate snapshot, evidence references, and rejection/supplement records must remain transactionally consistent.

### 验收历史与审计展示

- **D-31:** The full task detail page should show acceptance history as a timeline.
- **D-32:** The timeline should tell the complete acceptance chain: submitted acceptance, gate snapshot, supplement-evidence request, rejection, approval, and repeated submissions when applicable.
- **D-33:** Gate snapshots must show every gate item's pass/fail state, reason, and related evidence.
- **D-34:** History should prove why the task could be completed or why it was blocked/rejected, not merely show the latest status.
- **D-35:** Acceptance submissions, gate snapshots, Review records, rejection reasons, supplement requests, and evidence reference snapshots are append-only.
- **D-36:** No user role should edit historical acceptance records in Phase 4.
- **D-37:** Original evidence may be soft-deleted later, but historical acceptance snapshots must remain readable and must preserve the reference/summary used at submission time.
- **D-38:** Phase 4 does not implement reopening a `DONE` task. For this phase, `DONE` is the endpoint of the acceptance loop.

### the agent's Discretion

- Exact API route names, table names, schema names, and component names may be selected during planning if they follow existing `/api/v1`, FastAPI service-layer, SQLAlchemy, Pinia, Vue Router, and Ant Design Vue patterns.
- The planner may choose the precise task detail layout, as long as the acceptance panel remains the primary surface and the timeline clearly exposes gate and Review history.
- The planner may decide whether document evidence storage is local filesystem or another local-compatible MVP storage mechanism, as long as metadata, permissions, task association, download, and soft delete are implemented.
- The planner may choose the exact structured fields for Commit, PR/MR, and code review evidence, as long as code review unresolved comment count can be checked.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### GSD Planning Baseline

- `.planning/PROJECT.md` — Project value, v1 boundaries, deferred scope, and evidence-gated MVP framing.
- `.planning/REQUIREMENTS.md` — Phase 4 requirements `ACPT-01..10`, `EVID-01..05`, and `ARCH-05`.
- `.planning/ROADMAP.md` — Phase 4 goal, success criteria, UI hint, and explicit non-goals.
- `.planning/STATE.md` — Current project state and workflow settings.
- `.planning/config.json` — GSD workflow configuration.
- `.planning/phases/01-auth-foundation/01-CONTEXT.md` — Foundation decisions for stack, auth, app shell, and UI rules.
- `.planning/phases/02-team-project-board/02-CONTEXT.md` — Fixed team/project role model and board column/status mapping.
- `.planning/phases/03-task-execution-log-blocker-loop/03-CONTEXT.md` — Task drawer/detail split, task status boundary, blockers, work logs, task types, and acceptance preparation fields.
- `design-system/MASTER.md` — TTCS frontend visual source of truth; MUST guide Phase 4 UI.

### Source Requirements and Design

- `01-requirements/02-srs.md` — SRS V2.4; task acceptance, evidence, status flow, business rules, and v1/v2 boundary.
- `01-requirements/05-change-request-001.md` — Work-log, blocker, and manual/simulated Git evidence context.
- `02-design/01-task-acceptance-design.md` — Evidence gate + human Review product design and acceptance model.
- `02-design/02-high-level-design.md` — Module boundaries, acceptance module, evidence module, permissions, and architecture constraints.
- `02-design/03-low-level-design.md` — Expected enums, service boundaries, data model sketches, acceptance algorithms, APIs, and task state machine details.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- `backend/app/models/task.py` — Existing `Task`, `TaskStatus`, `TaskType`, `WorkLog`, blocker fields, `acceptance_summary`, and task execution relationships that Phase 4 must extend.
- `backend/app/schemas/task.py` — Existing task/detail/work-log response shape and request validation patterns.
- `backend/app/services/task_service.py` — Existing service-layer style, task mutation pattern, participant/Owner handling, and progress recalculation.
- `backend/app/services/work_log_service.py` — Existing work-log validation, blocker recomputation, unresolved blocker count, and `can_submit_acceptance_preview` starting point.
- `backend/app/services/task_state.py` — Phase 3 status validator currently reserves `IN_REVIEW`, `REJECTED`, `DONE`, and `CLOSED`; Phase 4 must replace or extend this boundary with acceptance-owned transitions.
- `backend/app/services/permissions.py` — Existing project manager, task visibility, task owner, participant, and project membership permission helpers.
- `backend/app/api/v1/tasks.py` — Existing `/api/v1` task route style, response composition, and error mapping.
- `frontend/src/views/TaskDetailView.vue` — Best surface for the full acceptance panel and history timeline.
- `frontend/src/components/task/TaskDrawer.vue` — Existing drawer surface should show only acceptance readiness hint and link to detail page.
- `frontend/src/components/task/WorkLogForm.vue` — Existing manual code-reference fields and native input validation pattern.
- `frontend/src/api/tasks.ts`, `frontend/src/stores/task.ts`, and `frontend/src/types/task.ts` — Existing frontend API/store/type patterns for Phase 4 acceptance modules.
- `frontend/src/views/ProjectBoardView.vue` and `frontend/src/components/project/BoardColumn.vue` — Existing fixed board columns for `IN_REVIEW`, `REJECTED`, and `DONE`.
- `backend/tests/test_task_execution.py` and `frontend/src/views/task-execution.spec.ts` — Existing assertions that Phase 3 has no premature acceptance routes; Phase 4 should update coverage intentionally.

### Established Patterns

- Backend code uses FastAPI routers, SQLAlchemy ORM models, Pydantic schemas, service classes, explicit permission helpers, Alembic migrations, and HTTP error mapping via domain exceptions.
- Protected endpoints depend on `get_current_user` and `get_db`.
- Frontend code uses Vue 3, TypeScript, Pinia, Vue Router, Axios, Ant Design Vue, lucide icons, native inputs where reliability matters, and semantic CSS tokens.
- Phase 2 fixed board columns as `TODO`, `IN_PROGRESS`, `IN_REVIEW`, `REJECTED`, and `DONE`; Phase 4 must use these statuses instead of inventing a parallel acceptance state board.
- Phase 3 blockers are work-log driven and task-level `is_blocked/current_blocker_summary` are already available for acceptance gates.
- Phase 3 work logs preserve manual code-reference fields but do not provide a full acceptance evidence model.

### Integration Points

- Add acceptance/evidence models and Alembic migration alongside existing task models.
- Add acceptance service boundaries for gate evaluation, submission creation, Review decision, supplement request, evidence snapshotting, and status transitions.
- Add project/task attachment metadata and task evidence association so document tasks can satisfy evidence gates.
- Add structured manual/simulated code evidence records for Commit, PR/MR, and code review evidence.
- Add task-scoped acceptance endpoints under `/api/v1`, likely grouped around `/tasks/{task_id}/acceptance-*` or a similar task-scoped route pattern.
- Extend task detail responses or add dedicated acceptance detail endpoints so the full task detail page can render precheck status, submission form, Review actions, and timeline.
- Ensure all completion-affecting mutations run transactionally so task status and acceptance history cannot diverge.

</code_context>

<specifics>
## Specific Ideas

- The ideal user path is: open task detail -> see acceptance readiness -> fix gate failures -> fill acceptance summary -> select required evidence -> submit -> task moves to `IN_REVIEW` -> Owner/project manager reviews -> task becomes `DONE`, `REJECTED`, or remains `IN_REVIEW` with supplement request.
- The task drawer remains optimized for quick execution. It should not become a second full acceptance workspace.
- The acceptance timeline is the demo-critical proof surface: it should make completion feel earned by evidence and Review, not toggled by a status button.
- Gate feedback should feel actionable and concrete, with failure reasons tied to the actual missing evidence or unresolved blocker.

</specifics>

<deferred>
## Deferred Ideas

- Real GitHub/GitLab integration, webhook sync, and platform API validation remain v2 scope.
- Real AI/Agent review remains v2 only and must never own final completion authority.
- Phase 5 workbench queues, notifications, reports, and acceptance analytics are not implemented here, though Phase 4 data should support them.
- Reopening or reworking a `DONE` task is deferred beyond Phase 4.
- Full document-management enhancements such as versioning, archiving, quota management, and batch organization are deferred beyond the Phase 4 evidence needs.

</deferred>

---

*Phase: 4-证据门禁与人工验收核心*
*Context gathered: 2026-06-01*
