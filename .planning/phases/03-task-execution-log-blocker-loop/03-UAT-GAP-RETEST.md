---
status: testing
phase: 03-task-execution-log-blocker-loop
source:
  - 03-08-SUMMARY.md
  - 03-09-SUMMARY.md
  - 03-10-SUMMARY.md
started: 2026-06-02T00:00:00+08:00
updated: 2026-06-05T00:00:00+08:00
retest_of:
  - 03-UAT.md
  - 03-UAT-RETEST.md
---

## Current Test

number: 2
name: Owner can be changed from the task drawer
expected: |
  打开任务抽屉后，基础信息里可以看到“负责人”字段。修改负责人时出现“负责人交接”提示；默认不勾选“保留原负责人为参与者”，并且该选项有可点击的复选框。保存后，抽屉和看板卡片都刷新为新的负责人，旧负责人默认不再显示为参与者；如果勾选保留，则旧负责人继续显示为参与者。
awaiting: user response

## Tests

### 1. Owner required during task creation
expected: 点击“创建任务”后，表单显示必填的“负责人”字段。没有选择负责人时不能确认创建；选择负责人并填写标题后，创建成功，任务卡片和抽屉显示该负责人。
result: pass

### 2. Owner can be changed from the task drawer
expected: 打开任务抽屉后，基础信息里可以看到“负责人”字段。修改负责人并保存后，抽屉和看板卡片都刷新为新的负责人；切换负责人时应明确说明旧负责人是否保留为参与者，默认不应让旧负责人悄悄变成参与者。
result: issue
reported: "1.修改完保存失败 2.卡片上怎么显示了这么多名字；追加反馈：参与者逻辑不清晰，替换负责人时前一个负责人会变成参与者，应改成明确交互。"
severity: major

### 3. Phase 3 legal status transition is available
expected: 待办任务在抽屉中显示“开始任务”。点击后任务移动到“进行中”列；页面不提供直接进入“待验收”或“已完成”的普通操作。
result: [pending]

### 4. Task cancel uses soft delete
expected: 项目经理可以在任务抽屉中看到“取消任务”危险操作。确认取消后任务从看板消失；历史日志和阻塞记录不会被物理删除。
result: [pending]

## Summary

total: 4
passed: 1
issues: 1
pending: 2
skipped: 0
blocked: 0

## Gaps

- truth: "打开任务抽屉后，基础信息里可以看到“负责人”字段。修改负责人并保存后，抽屉和看板卡片都刷新为新的负责人。"
  status: failed
  reason: "User reported: 1.修改完保存失败 2.卡片上怎么显示了这么多名字"
  severity: major
  test: 2
  root_cause: "TaskCard displays Owner separately and then displays all active participants including the Owner, so the same person can appear twice and the card looks crowded. The Owner-edit flow also exposes a save action without explaining backend constraints: only Owner/project manager may edit, and changing Owner to a non-participant can fail when the task already has 5 active participants because Owner must be an active participant."
  artifacts:
    - path: "frontend/src/components/task/TaskCard.vue"
      issue: "participantLabel maps every active participant without excluding task.owner_id, duplicating Owner beside the Owner display."
    - path: "frontend/src/components/task/TaskDrawer.vue"
      issue: "Owner selector is always editable when drawer basics are visible, but it does not explain permission or participant-limit failures before submit."
    - path: "backend/app/services/task_service.py"
      issue: "_ensure_active_participant adds the new Owner as a participant and raises the 5-person limit error when active participants are already at the cap."
    - path: "backend/app/services/permissions.py"
      issue: "Task basics update is restricted to current task Owner or project manager, so non-owner participants can see a save affordance that backend rejects."
  missing:
    - "Exclude Owner from the task-card participant summary and label remaining names as collaborators."
    - "Disable or explain Owner editing for users who are not current Owner or project manager."
    - "Show a clear Chinese error when Owner change fails because of permission or 5-person participant limit."
    - "Add focused regression tests for Owner exclusion on cards and Owner-change failure messaging."
  debug_session: "inline-verify-work-2026-06-05-owner-edit"
  follow_up_plan: "03-09-PLAN.md"
- truth: "切换负责人时应明确说明旧负责人是否保留为参与者，默认不应让旧负责人悄悄变成参与者。"
  status: failed
  reason: "User reported that the current participant logic means replacing Owner causes the previous Owner to become a participant without a clear choice."
  severity: major
  test: 2
  root_cause: "Backend Owner changes add the new Owner as an active participant but do not remove the previous Owner. The frontend exposes Owner replacement as a simple field change without explaining the handoff side effect or giving the user a retention choice."
  artifacts:
    - path: "backend/app/services/task_service.py"
      issue: "update_task sets task.owner_id to the new Owner and ensures the new Owner is an active participant, but leaves the previous Owner participant untouched."
    - path: "frontend/src/components/task/TaskDrawer.vue"
      issue: "Owner selector has no handoff option or explanation for whether the previous Owner remains a participant."
    - path: "frontend/src/views/ProjectBoardView.vue"
      issue: "Save handler does not coordinate Owner replacement with optional removal of the previous Owner participant."
  missing:
    - "When Owner changes, show a clear handoff option: 保留原负责人为参与者."
    - "Default the option to false so replacing Owner means replacing responsibility without silently retaining the old Owner."
    - "If the option is false, remove the previous Owner from active participants after a successful Owner change."
    - "Add frontend tests for both default removal and explicit retention copy."
  debug_session: "inline-verify-work-2026-06-05-owner-handoff"
  follow_up_plan: "03-10-PLAN.md"
