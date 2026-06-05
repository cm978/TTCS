---
phase: 03-task-execution-log-blocker-loop
plan: 09
subsystem: owner-edit-card-clarity
tags: [gap-closure, owner, task-card, permissions, frontend-tests]
key-files:
  modified:
    - frontend/src/components/task/TaskCard.vue
    - frontend/src/components/task/TaskDrawer.vue
    - frontend/src/stores/task.ts
    - frontend/src/views/ProjectBoardView.vue
    - frontend/src/views/task-execution.spec.ts
requirements-completed: [TASK-01, TASK-02, TASK-05]
completed: 2026-06-05
---

# Phase 03 Plan 09: Owner Edit Save Feedback and Card Participant Clarity Summary

Closed the focused Phase 3 retest gap where task Owner edits appeared to fail silently and task cards displayed duplicated/crowded people names.

## Commits

| Commit | Description |
|--------|-------------|
| `908ce74` | Clarified task-card people display, basic edit permissions, and backend error messages. |

## Accomplishments

- Updated task cards so Owner is shown once and non-owner participants are summarized separately.
- Added compact participant copy such as `参与者：暂无` or `参与者：成员`.
- Passed the current user id into the task drawer.
- Disabled task basic editing for users who are neither current task Owner nor project manager.
- Added an explicit Chinese explanation for non-owner/non-manager edit attempts.
- Preserved backend rules: Owner remains an active participant and still counts toward the 5-person task participant limit.
- Surfaced backend task errors in the task store instead of replacing them with generic fallback messages.
- Added focused frontend regression coverage for card Owner exclusion and non-owner save blocking.

## Deviations from Plan

None - plan executed exactly as written.

## Verification

- `cd frontend && npm run typecheck` — passed.
- `cd frontend && npm run test:unit -- --run src/views/task-execution.spec.ts` — passed, 12 tests.
- `cd frontend && npm run test:unit -- --run` — passed, 32 tests.
- `cd frontend && npm run build` — passed with the existing non-blocking Vite chunk-size warning.

## Self-Check: PASSED

- Task cards show one clear Owner and a concise non-owner participant summary.
- Users who cannot save task basics now see the reason before attempting the save.
- Backend 403/400 details for Owner/basic edit failure paths are translated to useful Chinese messages.
- No Phase 4 acceptance review, notification, report, real Git sync, or AI review capability was added.

## Next Phase Readiness

Ready to resume focused Phase 3 gap UAT from `03-UAT-GAP-RETEST.md` test 2.
