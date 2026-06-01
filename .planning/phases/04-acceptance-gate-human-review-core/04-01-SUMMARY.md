---
phase: 04-acceptance-gate-human-review-core
plan: 01
subsystem: backend
tags: [fastapi, sqlalchemy, alembic, pytest, acceptance, evidence]
requires:
  - phase: 03-task-execution-log-blocker-loop
    provides: task execution model, work logs, blockers, and reserved completion statuses
provides:
  - Acceptance persistence models for submissions, reviews, source evidence, and evidence snapshots
  - Alembic migration for Phase 4 acceptance tables
  - Acceptance schema validation and response contracts
  - Permission and status helpers for acceptance-owned transitions
affects: [acceptance, evidence, task-status, api, ui]
tech-stack:
  added: []
  patterns: [append-only acceptance rows, source evidence plus immutable snapshot evidence]
key-files:
  created:
    - backend/app/models/acceptance.py
    - backend/alembic/versions/20260601_0004_create_acceptance_evidence_tables.py
    - backend/app/schemas/acceptance.py
    - backend/app/services/acceptance_state.py
    - backend/tests/test_acceptance.py
  modified:
    - backend/app/models/__init__.py
    - backend/app/services/permissions.py
    - backend/tests/conftest.py
key-decisions:
  - "AcceptanceEvidence.metadata and CodeEvidence.metadata are mapped through Python-safe attributes because SQLAlchemy reserves metadata on declarative models."
  - "Ordinary task status changes still cannot enter IN_REVIEW, REJECTED, or DONE; acceptance helpers own those transitions."
patterns-established:
  - "Acceptance history uses source evidence rows plus separate immutable snapshot rows."
  - "Reviewer permission is task Owner or project manager only; team admin visibility does not imply Review authority."
requirements-completed: [ACPT-06, ACPT-10, EVID-01, EVID-02, EVID-04, EVID-05, ARCH-05]
duration: 37 min
completed: 2026-06-01
---

# Phase 04 Plan 01: Acceptance Domain Foundation Summary

**Append-only acceptance persistence with metadata-first attachments, manual code evidence, schema contracts, and acceptance-owned status guards**

## Performance

- **Duration:** 37 min
- **Started:** 2026-06-01T13:50:59Z
- **Completed:** 2026-06-01T14:27:36Z
- **Tasks:** 4
- **Files modified:** 9

## Accomplishments

- Added Phase 4 acceptance tables and SQLAlchemy models for task attachments, manual code evidence, acceptance submissions, evidence snapshots, and Review records.
- Added Pydantic contracts for gate checks, evidence, submission, Review, and timeline responses, including hard validation for summaries, Review comments, and unresolved code review comments.
- Added acceptance submitter/reviewer permission helpers and acceptance-only state transition helpers while preserving the Phase 3 direct-completion guard.
- Added targeted backend tests for model contracts, schema validation, permissions, state boundaries, and snapshot durability after source evidence soft delete.

## Task Commits

1. **Task 04-01-01: Add acceptance domain models and migration** - `bca89b0` (feat)
2. **Task 04-01-02: Add acceptance schemas and response contracts** - `8605e18` (feat)
3. **Task 04-01-03: Add acceptance permissions and status helpers** - `f5a4db4` (feat)
4. **Task 04-01-04: Add foundation tests for models, permissions, and append-only invariants** - `8799dc2` (test)

## Files Created/Modified

- `backend/app/models/acceptance.py` - Acceptance domain models and enum contracts.
- `backend/alembic/versions/20260601_0004_create_acceptance_evidence_tables.py` - Migration for acceptance/evidence tables.
- `backend/app/schemas/acceptance.py` - Request/response schemas for gates, evidence, submission, Review, and timelines.
- `backend/app/services/acceptance_state.py` - Acceptance-owned status transition helpers.
- `backend/app/services/permissions.py` - Submitter and reviewer permission helpers.
- `backend/tests/test_acceptance.py` - Phase 4 foundation tests.
- `backend/app/models/__init__.py` and `backend/tests/conftest.py` - Model registration for app/test metadata.

## Decisions Made

- Used separate source evidence rows and immutable acceptance snapshot rows so later source edits/deletes do not rewrite acceptance history.
- Kept `TaskService.change_status` blocked from direct `IN_REVIEW`, `REJECTED`, and `DONE` transitions; Phase 4 services must call explicit acceptance helpers.
- Mapped database `metadata` columns to Python attributes `extra_metadata` and `snapshot_metadata` to avoid SQLAlchemy declarative conflicts while preserving the database/API concept.

## Deviations from Plan

None - plan executed exactly as written.

---

**Total deviations:** 0 auto-fixed.
**Impact on plan:** No scope change.

## Issues Encountered

None.

## Verification

- `cd backend && uv run pytest tests/test_acceptance.py -q` - passed, 6 tests.
- `cd backend && uv run pytest tests/test_task_execution.py -q` - passed, 14 tests.
- `cd backend && uv run alembic upgrade head` - passed.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Wave 2 can build evidence APIs, gate evaluation, and submission transactions on the new acceptance model, schemas, permissions, and state helpers.

---
*Phase: 04-acceptance-gate-human-review-core*
*Completed: 2026-06-01*
