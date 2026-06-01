# Phase 4: 证据门禁与人工验收核心 - Research

**Date:** 2026-06-01
**Phase:** 04-acceptance-gate-human-review-core
**Status:** Complete

## Research Goal

Answer what the planner needs to know to implement Phase 4 well: how to add evidence-gated acceptance, attachments, manual code evidence, Review decisions, append-only history, and task status transitions on top of the Phase 3 task execution model.

## Source Inputs

- `.planning/phases/04-acceptance-gate-human-review-core/04-CONTEXT.md`
- `.planning/ROADMAP.md`
- `.planning/REQUIREMENTS.md`
- `.planning/STATE.md`
- `02-design/01-task-acceptance-design.md`
- `02-design/02-high-level-design.md`
- `02-design/03-low-level-design.md`
- `backend/app/models/task.py`
- `backend/app/services/task_service.py`
- `backend/app/services/work_log_service.py`
- `backend/app/services/task_state.py`
- `backend/app/services/permissions.py`
- `backend/app/api/v1/tasks.py`
- `frontend/src/views/TaskDetailView.vue`
- `frontend/src/components/task/TaskDrawer.vue`
- `frontend/src/api/tasks.ts`
- `frontend/src/stores/task.ts`
- `frontend/src/types/task.ts`
- `backend/tests/test_task_execution.py`
- `frontend/src/views/task-execution.spec.ts`

## Key Findings

### 1. Phase 4 should add an acceptance domain beside, not inside, work logs

Phase 3 work logs already preserve work content, blockers, optional commit fields, and audit fields. They are useful source evidence, but they are not enough for Phase 4 because acceptance needs independent submission batches, Review records, evidence snapshots, and append-only history.

Recommended planning direction:

- Add new backend models for acceptance submissions, acceptance reviews, acceptance evidence snapshots, task attachments/documents, and structured manual code evidence.
- Keep `WorkLog` as a source evidence type that acceptance gates can query and snapshot.
- Avoid treating `Task.acceptance_summary` as the canonical submission record. It can remain a task-level helper/legacy field, but Phase 4 submissions need their own append-only rows.

### 2. The existing Phase 3 state guard must become acceptance-aware

`backend/app/services/task_state.py` currently rejects moves into `IN_REVIEW`, `REJECTED`, and `DONE` because Phase 3 deliberately reserved those states. Phase 4 must replace this with a status policy where:

- ordinary task status changes still cannot jump directly to `IN_REVIEW`, `REJECTED`, or `DONE`;
- `AcceptanceSubmissionService` is the only path from `IN_PROGRESS` or `REJECTED` to `IN_REVIEW`;
- `AcceptanceReviewService` is the only path from `IN_REVIEW` to `DONE` or `REJECTED`;
- supplement-evidence Review keeps status at `IN_REVIEW`.

This is a planning-critical boundary. If the planner only loosens `validate_phase3_transition`, it will reintroduce the direct-completion bug Phase 4 exists to prevent.

### 3. Gate checks can reuse existing Phase 3 data directly

The gate service can query existing task execution records:

- `Subtask` for completed/all ratio and all-subtasks-complete checks.
- `WorkLog` for valid non-deleted work logs.
- `WorkLog` unresolved blocker data plus `Task.is_blocked/current_blocker_summary` for blocker gate failures.
- `TaskParticipant`, `Task.owner_id`, and project manager membership for submit permissions.
- `Task.task_type` for `GENERAL`, `DOCUMENT`, and `CODE` task branches.

The LLD's gate check list is a good concrete baseline:

- `ACTOR_CAN_SUBMIT`
- `SUBTASKS_COMPLETED`
- `SUMMARY_REQUIRED`
- `WORK_LOG_REQUIRED`
- `BLOCKER_UNRESOLVED`
- `DOCUMENT_REQUIRED`
- `CODE_EVIDENCE_REQUIRED`
- `CODE_REVIEW_COMMENTS_OPEN`

The planner should require structured gate response schemas with stable `code`, `passed`, `message`, and optional `action` / `evidence` fields, because frontend UI depends on grouped, actionable failure reasons.

### 4. Evidence snapshots need two layers: source evidence and submission snapshot

Phase 4 needs mutable source evidence and immutable submission snapshots:

- Source evidence:
  - task/project attachments with metadata, soft delete, uploader, and access control;
  - manual code evidence records for Commit, PR/MR, and Code Review.
- Submission snapshot:
  - one or more acceptance evidence rows tied to a specific submission;
  - each row stores source type, source ID, title, and JSON metadata as it was at submission time.

This two-layer approach supports the user's locked decision that original evidence may later be soft-deleted without breaking historical acceptance proof.

### 5. Attachment MVP should be local and metadata-first

The project does not currently have object storage or upload code. For Phase 4, the lowest-risk MVP is:

- local filesystem storage under a backend-controlled upload directory;
- database metadata row for filename, stored path/key, content type, size, project ID, task ID, uploader ID, soft delete timestamp, and created timestamp;
- protected download endpoint that checks task/project visibility before serving bytes;
- tests that avoid relying on permanent local files by using temp directories or simple TestClient uploads.

The planner should keep "full document management" out of scope. Required behavior is upload, download, soft delete, metadata, access control, and task evidence association.

### 6. Code evidence should be structured but not integrated

Phase 4 should not call GitHub/GitLab or validate remote URLs. Manual/simulated code evidence should still be structured enough to gate and review:

- `COMMIT`: identifier/hash, title/summary, link/reference.
- `PR`: identifier/number, title, link/reference, status.
- `CODE_REVIEW`: identifier/title/link/reference, status, unresolved comment count.

Gate rule: if selected code evidence includes a code review record, unresolved comment count must be 0. Code review approval is only evidence; task completion still requires TTCS Review.

### 7. API routes can follow existing task-scoped route style

`backend/app/api/v1/tasks.py` already owns task-scoped routes such as `/tasks/{task_id}/work-logs`. Phase 4 routes can continue this pattern:

- `GET /api/v1/tasks/{task_id}/acceptance-gate`
- `POST /api/v1/tasks/{task_id}/acceptance-submissions`
- `GET /api/v1/tasks/{task_id}/acceptance-submissions`
- `POST /api/v1/tasks/{task_id}/acceptance-reviews`
- `GET /api/v1/tasks/{task_id}/acceptance-evidence`
- task-scoped or project-scoped attachment upload/download/soft-delete routes
- task-scoped manual code evidence create/list/delete routes

The planner can decide whether to keep these in `tasks.py` or split a new `acceptance.py` router included under `/api/v1`, but the URL shape should remain task-scoped.

### 8. Frontend should extend TaskDetailView, not TaskDrawer

The locked product decision is consistent with existing code:

- `TaskDrawer.vue` already handles frequent execution actions: edit, subtasks, work logs, blockers, and "打开完整详情".
- `TaskDetailView.vue` is currently light and has space for a full acceptance panel and timeline.

The likely frontend structure:

- `frontend/src/components/acceptance/AcceptancePanel.vue`
- `frontend/src/components/acceptance/AcceptanceGateChecklist.vue`
- `frontend/src/components/acceptance/SubmitAcceptanceForm.vue`
- `frontend/src/components/acceptance/ReviewAcceptanceModal.vue`
- `frontend/src/components/acceptance/AcceptanceHistoryTimeline.vue`
- `frontend/src/components/acceptance/EvidencePicker.vue`
- `frontend/src/api/acceptance.ts`
- `frontend/src/types/acceptance.ts`
- `frontend/src/stores/acceptance.ts` or an extension of `stores/task.ts`

Task drawer should only display readiness status and a detail-link action.

### 9. Existing tests include negative assertions that must flip intentionally

Current tests assert that acceptance routes and Review controls do not exist:

- `backend/tests/test_task_execution.py::test_task_api_permissions_status_codes_and_no_acceptance_routes`
- `frontend/src/views/task-execution.spec.ts::does not register premature acceptance review routes`
- `frontend/src/views/task-execution.spec.ts::renders drawer detail action without acceptance review controls`

Phase 4 planning must explicitly update these tests rather than leaving them to fail late. Backend tests should add positive coverage for gate, submission, Review, evidence, and permissions. Frontend tests should verify full detail acceptance UI exists while drawer remains scoped.

## Recommended Planning Slices

### Slice A: Backend domain and migration foundation

Create models, schemas, migrations, permission helpers, and state transition services for:

- task attachments/documents;
- manual code evidence;
- acceptance submissions;
- acceptance evidence snapshots;
- acceptance reviews.

This slice should include backend unit tests for enums, relationships, append-only behavior, and state transition guardrails.

### Slice B: Gate evaluation and submission transaction

Implement `AcceptanceGateService`, `AcceptanceEvidenceService`, and `AcceptanceSubmissionService`:

- live precheck response;
- gate failure codes;
- source evidence selection;
- evidence snapshot creation;
- `IN_PROGRESS/REJECTED -> IN_REVIEW` transition;
- failure path that does not create submissions.

This slice covers ACPT-01..06, ACPT-10, EVID-03..05, and transaction consistency.

### Slice C: Review transaction and history API

Implement `AcceptanceReviewService`:

- Owner/project manager Review permission;
- approve -> `DONE`;
- reject -> `REJECTED` with 10+ char reason;
- supplement evidence -> remain `IN_REVIEW`;
- append-only review history.

This slice covers ACPT-07..10 and final state ownership.

### Slice D: Frontend full task detail acceptance workspace

Implement acceptance UI in the task detail page:

- gate checklist with grouped failure reasons and actions;
- evidence upload/code evidence entry and selection;
- submit acceptance form;
- Review modal/actions for Owner/project manager;
- acceptance timeline;
- drawer readiness hint only.

This slice should follow `design-system/MASTER.md` and avoid fake Phase 5 dashboard/reporting data.

### Slice E: Integration verification and demo seed path

Update tests and optional demo seed data so UAT can show:

1. blocked task cannot submit;
2. general task can submit after log/summary/subtasks;
3. document task needs attachment;
4. code task needs structured evidence;
5. unresolved code review comments block submission;
6. participant cannot approve;
7. Owner/project manager can approve/reject/request evidence;
8. history timeline proves append-only acceptance.

## Risks and Planning Guidance

- **Overwriting history risk:** Any update-style mutation to acceptance submissions/reviews/evidence snapshots violates the phase. Plans must enforce insert-only history rows.
- **Direct completion risk:** Loosening task status transitions without service ownership would recreate direct task completion. Plans must keep `DONE` behind Review.
- **Attachment storage risk:** File upload introduces filesystem concerns. Use local MVP storage, temp dirs in tests, and metadata-first design.
- **Frontend scope risk:** Acceptance UI belongs in detail page; drawer should not become a duplicate workflow.
- **Permission risk:** Team admin is not automatically a Review authority unless they also have project role or task Owner status. This follows existing Phase 2 permission decisions.
- **SQLite test risk:** JSON columns and upload tests must remain compatible with the existing in-memory SQLite test setup.

## Validation Architecture

### Automated test layers

- **Backend unit tests:** service-level checks for gate evaluation, evidence snapshot construction, Review decisions, permissions, and append-only behavior.
- **Backend API tests:** TestClient coverage for acceptance gate, submission, history, Review, attachments, and code evidence endpoints.
- **Migration smoke tests:** Alembic upgrade plus metadata import to ensure new models are included in `Base.metadata`.
- **Frontend unit tests:** component tests for AcceptancePanel, GateChecklist, EvidencePicker, Review modal, timeline, and drawer readiness hint.
- **Frontend type/build tests:** `npm run typecheck`, `npm run test:unit -- --run`, and `npm run build`.

### Required verification commands

- Backend targeted: `cd backend && uv run pytest tests/test_acceptance.py`
- Backend full: `cd backend && uv run pytest`
- Frontend targeted: `cd frontend && npm run test:unit -- --run src/views/task-execution.spec.ts src/views/acceptance.spec.ts`
- Frontend full: `cd frontend && npm run test:unit -- --run`
- Frontend typecheck: `cd frontend && npm run typecheck`
- Frontend build: `cd frontend && npm run build`
- Migration: `cd backend && uv run alembic upgrade head`

### Nyquist sampling map

- Every backend plan that changes models, services, or routes should include at least one targeted pytest command before full-suite verification.
- Every frontend plan that changes task detail or acceptance components should include at least one Vitest component assertion before full typecheck/build.
- The final plan must run backend full tests, frontend unit tests, typecheck, build, and migration upgrade.

## Output for Planner

The planner should produce vertical MVP plans rather than horizontal-only layers. Each plan should leave the app in a demonstrably better state, with backend and frontend work grouped where needed but ordered by dependencies:

1. data model and migration foundation;
2. evidence creation/listing;
3. gate and submission;
4. Review and history;
5. task detail acceptance UI;
6. final integration/UAT hardening.

## RESEARCH COMPLETE
