---
status: partial
phase: 04-acceptance-gate-human-review-core
source:
  - .planning/phases/04-acceptance-gate-human-review-core/04-01-SUMMARY.md
  - .planning/phases/04-acceptance-gate-human-review-core/04-02-SUMMARY.md
  - .planning/phases/04-acceptance-gate-human-review-core/04-03-SUMMARY.md
  - .planning/phases/04-acceptance-gate-human-review-core/04-04-SUMMARY.md
  - .planning/phases/04-acceptance-gate-human-review-core/04-05-SUMMARY.md
started: 2026-06-01T16:30:05Z
updated: 2026-06-08T17:58:44Z
---

## Current Test

[testing paused - 1 item outstanding]

## Preconditions

- Run the app with a project that has one Owner or project manager and at least one ordinary participant.
- Optional local demo data: set `DEMO_PHASE4_ACCEPTANCE=1` when running `backend/app/scripts/seed_demo_user.py`.
- Use the full task detail page for acceptance work. The drawer may only show the readiness hint and `打开验收详情`.
- Real Git sync, GitHub/GitLab platform API calls, real AI Review, Phase 5 workbench queues, notifications, and reports are out of scope.

## Tests

### 1. Blocked Task Gate
expected: Open a general task with an unresolved blocker. In task detail, the acceptance gate checklist shows `门禁未通过` with a grouped blocker failure and a concrete next action. Trying to submit does not create an acceptance submission and the task does not move to `IN_REVIEW`.
requirements: ACPT-01, ACPT-02
decisions: D-03, D-04, D-05, D-06, D-07
result: pass

### 2. General Task Submission
expected: Open a general task with at least one work log, no unresolved blockers, and a 10+ character `验收说明`. Clicking `提交验收` succeeds, moves the task to `IN_REVIEW / 待验收`, and records the submission plus gate snapshot in the history timeline.
requirements: ACPT-01, ACPT-02, ACPT-06, ACPT-10, ARCH-05
decisions: D-07, D-08, D-19, D-23, D-30, D-31, D-35
result: pass

### 3. Document Task Attachment Evidence
expected: Open a document task without attachments and confirm the document evidence gate fails. After uploading/selecting `上传交付文档`, clicking `提交验收` succeeds and the evidence snapshot preserves filename and metadata.
requirements: ACPT-03, ACPT-10, EVID-01, EVID-02, EVID-03
decisions: D-09, D-10, D-11, D-12, D-19, D-20, D-37
result: pass

### 4. Code Task Manual Evidence
expected: Open a code task without code evidence and confirm the code evidence gate fails. After adding and selecting a manual Commit, PR/MR, or `代码审核` record, the task can be submitted when all other gates pass.
requirements: ACPT-04, ACPT-06, EVID-04
decisions: D-09, D-13, D-14, D-15, D-16, D-19
result: pass

### 5. Unresolved Code Review Blocks Submission
expected: Add/select a `代码审核` record whose unresolved comment count is greater than 0. The gate blocks submission until a clean review with unresolved count 0 is selected, and code review evidence never directly completes the task.
requirements: ACPT-04, ACPT-05, EVID-04, EVID-05
decisions: D-17, D-18, D-33, D-34
result: issue
reported: "未解决评论数大于10，还是可以提交"
severity: major

### 6. Participant Cannot Review
expected: Log in as an ordinary participant on a task in `IN_REVIEW`. The participant can see submission/history but cannot see or execute `确认通过`, `确认打回`, or `提交补证要求`.
requirements: ACPT-06, ACPT-07
decisions: D-21, D-22, D-36
result: blocked
blocked_by: other
reason: "Local DB shows 456@example.com is PROJECT_MEMBER but also task Owner for the tested IN_REVIEW task, so this was not an ordinary participant/non-owner test."

### 7. Owner Or Project Manager Approves
expected: Log in as Owner or project manager on an `IN_REVIEW` task. Choosing approve and clicking `确认通过` moves the task to `DONE / 已完成`; the timeline records approver, approval time, gate snapshot, and evidence snapshot.
requirements: ACPT-07, ACPT-10, EVID-05, ARCH-05
decisions: D-21, D-24, D-30, D-32, D-35, D-38
result: pass

### 8. Owner Or Project Manager Rejects
expected: On an `IN_REVIEW` task, choosing reject requires a 10+ character reason. Clicking `确认打回` moves the task to `REJECTED / 打回修改` and appends the rejection reason to history.
requirements: ACPT-07, ACPT-08, ACPT-10, ARCH-05
decisions: D-25, D-26, D-28, D-29, D-30, D-32, D-35
result: pass

### 9. Request Supplement Evidence
expected: On an `IN_REVIEW` task, choosing request evidence requires a 10+ character comment. Clicking `提交补证要求` keeps the task in `IN_REVIEW / 待验收` and records the supplement request distinctly from rejection.
requirements: ACPT-07, ACPT-09, ACPT-10, ARCH-05
decisions: D-27, D-28, D-30, D-32, D-35
result: pass

### 10. Append-Only History After Source Evidence Edits
expected: Submit a task with selected evidence, then rename or soft-delete the original source evidence if available. Historical acceptance snapshots remain readable and unchanged, and Phase 4 UI provides no way to edit historical acceptance records.
requirements: ACPT-10, EVID-01, EVID-02
decisions: D-19, D-20, D-31, D-32, D-35, D-36, D-37
result: pass

### 11. Done Is Terminal In Phase 4
expected: After approving a task to `DONE`, there is no Phase 4 reopen path or resubmit control. `DONE` is the endpoint of the acceptance loop.
requirements: ACPT-07, ACPT-10
decisions: D-24, D-38
result: issue
reported: "只会不通过门禁提交权限；当前状态不可提交验收；先将任务推进到进行中或打回修改状态"
severity: minor

## Visual Copy Checklist

- `门禁未通过` appears when gate precheck blocks submission.
- `提交验收` appears only for eligible submitters on the task detail acceptance form.
- `确认通过`, `确认打回`, and `提交补证要求` appear only in the Owner/project-manager Review action area.
- Supplement evidence copy states the task keeps `IN_REVIEW / 待验收`.
- Code evidence form states `手工/模拟记录，不连接 Git 平台。`

## Summary

total: 11
passed: 8
issues: 2
pending: 0
skipped: 0
blocked: 1

## Gaps

- truth: "Add/select a `代码审核` record whose unresolved comment count is greater than 0. The gate blocks submission until a clean review with unresolved count 0 is selected, and code review evidence never directly completes the task."
  status: failed
  reason: "User reported: 未解决评论数大于10，还是可以提交"
  severity: major
  test: 5
  root_cause: "The local evidence records from the tested task contain COMMIT/PR rows, not CODE_REVIEW rows. The unresolved-comment gate only evaluates selected CODE_REVIEW evidence, while the UI always shows the unresolved comment input even for PR/MR and clears it for non-CODE_REVIEW payloads. This makes it easy to believe PR/MR unresolved comments are enforced when they are not."
  artifacts:
    - path: "frontend/src/components/acceptance/EvidencePicker.vue"
      issue: "Unresolved comment input is visible for all code evidence types, but only CODE_REVIEW submits unresolved_comment_count."
    - path: "backend/app/services/acceptance_gate_service.py"
      issue: "CODE_REVIEW_COMMENTS_OPEN checks only selected evidence with evidence_type CODE_REVIEW."
  missing:
    - "Hide or disable unresolved-comment input unless evidence type is CODE_REVIEW."
    - "Add UI copy/tests clarifying unresolved-comment enforcement applies to code review records."
    - "Add an end-to-end/backend regression proving selected CODE_REVIEW with unresolved_comment_count > 0 cannot submit."
- truth: "After approving a task to `DONE`, there is no Phase 4 reopen path or resubmit control. `DONE` is the endpoint of the acceptance loop."
  status: failed
  reason: "User reported: 只会不通过门禁提交权限；当前状态不可提交验收；先将任务推进到进行中或打回修改状态"
  severity: minor
  test: 11
  root_cause: "AcceptanceGateService returns generic non-submittable status guidance for every non-IN_PROGRESS/REJECTED task, including DONE. SubmitAcceptanceForm and AcceptanceGateChecklist still render the submit/gate surface for DONE, so the user sees misleading guidance that implies moving the task back into an executable state."
  artifacts:
    - path: "backend/app/services/acceptance_gate_service.py"
      issue: "ACTOR_CAN_SUBMIT action says to move task to IN_PROGRESS or REJECTED for DONE tasks."
    - path: "frontend/src/components/acceptance/SubmitAcceptanceForm.vue"
      issue: "Submit section remains visible for DONE tasks as a disabled gate failure."
    - path: "frontend/src/components/acceptance/AcceptancePanel.vue"
      issue: "Acceptance panel does not special-case terminal DONE status."
  missing:
    - "Special-case DONE gate copy as a terminal accepted state with no reopen guidance."
    - "Hide or replace the submit form for DONE tasks with final acceptance status/history."
