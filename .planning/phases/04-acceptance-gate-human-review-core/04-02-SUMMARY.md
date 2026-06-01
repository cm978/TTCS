---
phase: 04-acceptance-gate-human-review-core
plan: 02
subsystem: backend
tags: [fastapi, sqlalchemy, acceptance, evidence, uploads, gates]
requires:
  - phase: 04-acceptance-gate-human-review-core
    provides: acceptance persistence foundation and state guards from plan 01
provides:
  - Task-scoped attachment and manual code evidence services
  - Structured acceptance gate evaluation
  - Transactional acceptance submission with evidence snapshots
  - Acceptance/evidence FastAPI routes
affects: [acceptance, evidence, task-detail-api, frontend-acceptance-ui]
tech-stack:
  added: [python-multipart]
  patterns: [task-scoped evidence APIs, structured gate failures, transaction-time gate recheck]
key-files:
  created:
    - backend/app/services/attachment_service.py
    - backend/app/services/code_evidence_service.py
    - backend/app/services/acceptance_gate_service.py
    - backend/app/services/acceptance_evidence_service.py
    - backend/app/services/acceptance_submission_service.py
    - backend/app/api/v1/acceptance.py
  modified:
    - backend/app/core/config.py
    - backend/app/schemas/acceptance.py
    - backend/app/api/v1/router.py
    - backend/tests/test_acceptance.py
    - backend/tests/test_task_execution.py
    - backend/pyproject.toml
    - backend/uv.lock
key-decisions:
  - "Attachment uploads use backend-generated storage keys and never trust user filenames as paths."
  - "Gate evaluation returns structured Chinese messages/actions and submission re-runs the gate before writing rows."
  - "Failed gate submission raises before creating any submission or snapshot rows."
patterns-established:
  - "Gate failures are API-visible structured data rather than a single generic error string."
  - "Submission snapshots include work logs/subtasks plus selected attachment/code evidence."
requirements-completed: [ACPT-01, ACPT-02, ACPT-03, ACPT-04, ACPT-05, ACPT-06, ACPT-10, EVID-01, EVID-02, EVID-03, EVID-04, EVID-05, ARCH-05]
duration: 45 min
completed: 2026-06-01
---

# Phase 04 Plan 02: Evidence APIs, Gate Evaluation, and Submission Summary

**Task-scoped evidence APIs and structured acceptance gates with transactional IN_REVIEW submission snapshots**

## Performance

- **Duration:** 45 min
- **Started:** 2026-06-01T14:27:36Z
- **Completed:** 2026-06-01T15:12:00Z
- **Tasks:** 4
- **Files modified:** 13

## Accomplishments

- Added local task attachment upload/list/download/soft-delete support with metadata rows and protected access checks.
- Added manual code evidence service for Commit, PR, and Code Review evidence without any external Git integration.
- Added structured gate evaluation for submitter permission, subtasks, summary, work logs, blockers, document evidence, code evidence, and unresolved code review comments.
- Added transactional acceptance submission that creates append-only submissions/snapshots and moves tasks to `IN_REVIEW` only after the gate passes.
- Exposed task-scoped acceptance, evidence, attachment, and code evidence routes under `/api/v1`.

## Task Commits

1. **Task 04-02-01: Implement attachment and manual code evidence services** - `ba6a77b` (feat)
2. **Task 04-02-02: Implement structured acceptance gate evaluation** - `98f4945` (feat)
3. **Task 04-02-03: Implement transactional acceptance submission and evidence snapshots** - `13000dd` (feat)
4. **Task 04-02-04: Expose task-scoped acceptance and evidence APIs** - `457ce07` (feat)

## Files Created/Modified

- `backend/app/services/attachment_service.py` - Local source document evidence service.
- `backend/app/services/code_evidence_service.py` - Manual/simulated code evidence service.
- `backend/app/services/acceptance_gate_service.py` - Structured gate checks and failure payloads.
- `backend/app/services/acceptance_evidence_service.py` - Immutable evidence snapshot collection.
- `backend/app/services/acceptance_submission_service.py` - Transactional submission and `IN_REVIEW` transition.
- `backend/app/api/v1/acceptance.py` - Acceptance/evidence route surface.
- `backend/app/schemas/acceptance.py` - Submission response with task status.
- `backend/tests/test_acceptance.py` - Service and API coverage for Wave 2.

## Decisions Made

- Added `python-multipart` because FastAPI file upload routes require it at route registration time.
- Used query-string selected evidence IDs for live gate precheck and JSON evidence selections for submission.
- Kept Review endpoints out of Wave 2; they are implemented in Wave 3.

## Deviations from Plan

None - plan executed exactly as written.

---

**Total deviations:** 0 auto-fixed.
**Impact on plan:** No scope change.

## Issues Encountered

None.

## Verification

- `cd backend && uv run pytest tests/test_acceptance.py -q` - passed, 11 tests.
- `cd backend && uv run pytest tests/test_task_execution.py -q` - passed, 14 tests.
- `cd backend && uv run pytest -q` - passed, 53 tests.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Wave 3 can build Review decisions and acceptance history on submitted `IN_REVIEW` tasks and existing snapshot rows.

---
*Phase: 04-acceptance-gate-human-review-core*
*Completed: 2026-06-01*
