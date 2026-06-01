---
phase: 04-acceptance-gate-human-review-core
plan: 03
subsystem: backend
tags: [fastapi, acceptance, review, history, task-status]
requires:
  - phase: 04-acceptance-gate-human-review-core
    provides: acceptance submissions and evidence snapshots from plan 02
provides:
  - Acceptance Review service for approve, reject, and supplement decisions
  - Task-scoped Review API response with task status
  - Nested submission history with Review and evidence snapshots
affects: [acceptance, task-status, frontend-acceptance-ui, reporting]
tech-stack:
  added: []
  patterns: [append-only review decisions, owner-or-project-manager authority, DONE terminal in Phase 4]
key-files:
  created:
    - backend/app/services/acceptance_review_service.py
  modified:
    - backend/app/api/v1/acceptance.py
    - backend/app/schemas/acceptance.py
    - backend/tests/test_acceptance.py
    - backend/tests/test_task_execution.py
key-decisions:
  - "Submission and Review rows are the source of truth for accepted-by/accepted-at history instead of adding mutable task fields."
  - "Supplement requests are persisted as NEEDS_EVIDENCE Review results and keep the task in IN_REVIEW."
patterns-established:
  - "Review status transitions occur inside the Review service, not generic task status changes."
  - "History responses include gate snapshots, evidence snapshots, and Review comments for timeline rendering."
requirements-completed: [ACPT-07, ACPT-08, ACPT-09, ACPT-10, EVID-05, ARCH-05]
duration: 24 min
completed: 2026-06-01
---

# Phase 04 Plan 03: Acceptance Review, History, and Completion Authority Summary

**Owner/project-manager Review authority with durable approve, reject, supplement, and timeline history**

## Performance

- **Duration:** 24 min
- **Started:** 2026-06-01T15:12:00Z
- **Completed:** 2026-06-01T15:36:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Added `AcceptanceReviewService` to approve, reject, or request supplement evidence only when a task is `IN_REVIEW`.
- Enforced Review authority for task Owner/project managers; ordinary participants cannot Review even if they submitted.
- Added `POST /api/v1/tasks/{task_id}/acceptance-reviews` returning `DONE`, `REJECTED`, or `IN_REVIEW` task status.
- Preserved append-only history with nested submission evidence snapshots and Review rows for the future task-detail timeline.
- Added regression coverage for Review permissions, short comment validation, resubmission after rejection, and DONE terminal behavior.

## Task Commits

1. **Task 04-03-01: Implement acceptance Review service** - `d0a83b3` (feat)
2. **Task 04-03-02: Expose Review and history API responses** - `13a1b81` (feat)
3. **Task 04-03-03: Add Review and history regression tests** - `1ad6ec9` (test)

## Files Created/Modified

- `backend/app/services/acceptance_review_service.py` - Review decisions and final status transitions.
- `backend/app/api/v1/acceptance.py` - Review endpoint and error mapping.
- `backend/app/schemas/acceptance.py` - Review response with derived task status.
- `backend/tests/test_acceptance.py` - Service/API Review and history coverage.
- `backend/tests/test_task_execution.py` - Updated route expectations now that acceptance routes exist.

## Decisions Made

- Did not add task-level accepted fields in this slice; append-only Review/submission history remains the authoritative audit source.
- Kept `DONE` terminal for Phase 4 by leaving generic status transitions blocked and not adding any reopen helper.

## Deviations from Plan

None - plan executed exactly as written.

---

**Total deviations:** 0 auto-fixed.
**Impact on plan:** No scope change.

## Issues Encountered

None.

## Verification

- `cd backend && uv run pytest tests/test_acceptance.py -q` - passed, 14 tests.
- `cd backend && uv run pytest -q` - passed, 56 tests.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Wave 4 can bind the backend acceptance APIs into the task detail UI: gate checklist, evidence picker, submission form, Review actions, and timeline.

---
*Phase: 04-acceptance-gate-human-review-core*
*Completed: 2026-06-01*
