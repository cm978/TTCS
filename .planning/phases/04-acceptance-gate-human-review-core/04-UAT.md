# Phase 04 UAT — 证据门禁与人工验收核心

**Phase:** 04  
**Date:** 2026-06-01  
**Scope:** Task detail acceptance workspace, evidence gates, submission, Review, rejection, supplement requests, and append-only history.

## Preconditions

- Run the app with a project that has one Owner or project manager and at least one ordinary participant.
- Optional local demo data: set `DEMO_PHASE4_ACCEPTANCE=1` when running `backend/app/scripts/seed_demo_user.py`.
- Use the full task detail page for acceptance work. The drawer may only show the readiness hint and `打开验收详情`.
- Real Git sync, GitHub/GitLab platform API calls, real AI Review, Phase 5 workbench queues, notifications, and reports are out of scope.

## UAT Matrix

| Case | Steps | Expected Result | Requirements | Decisions |
|------|-------|-----------------|--------------|-----------|
| UAT-01 blocked task gate | Open a general task with an unresolved blocker. In task detail, view the acceptance gate checklist and try to submit. | Gate shows `门禁未通过`; blocker failure is grouped with an actionable reason. No submission is created and status does not move to `IN_REVIEW`. | ACPT-01, ACPT-02 | D-03, D-04, D-05, D-06, D-07 |
| UAT-02 general task submit | Open a general task with at least one work log, no unresolved blockers, and a 10+ character `验收说明`. Click `提交验收`. | Submission succeeds, task moves to `IN_REVIEW / 待验收`, and the history timeline records the submission and gate snapshot. | ACPT-01, ACPT-02, ACPT-06, ACPT-10, ARCH-05 | D-07, D-08, D-19, D-23, D-30, D-31, D-35 |
| UAT-03 document task requires attachment | Open a document task without attachments and check the gate. Upload/select `上传交付文档`, then submit with `提交验收`. | Without evidence, gate shows document evidence failure. After selecting an accessible attachment, submission succeeds and the evidence snapshot preserves filename and metadata. | ACPT-03, ACPT-10, EVID-01, EVID-02, EVID-03 | D-09, D-10, D-11, D-12, D-19, D-20, D-37 |
| UAT-04 code task requires code evidence | Open a code task without code evidence. Add a manual Commit, PR/MR, or `代码审核` record and select it. | Without code evidence, gate fails. With selected manual/simulated code evidence, the task can be submitted if all other gates pass. | ACPT-04, ACPT-06, EVID-04 | D-09, D-13, D-14, D-15, D-16, D-19 |
| UAT-05 unresolved code review blocks | Add/select a `代码审核` record whose unresolved comment count is greater than 0. Try to submit. Then select a clean review with unresolved count 0. | Gate shows the unresolved-comment failure until count is 0. Code review evidence never directly completes the task. | ACPT-04, ACPT-05, EVID-04, EVID-05 | D-17, D-18, D-33, D-34 |
| UAT-06 participant cannot Review | Log in as an ordinary participant on a task in `IN_REVIEW`. Open task detail. | Participant can see submission/history but cannot see or execute `确认通过`, `确认打回`, or `提交补证要求`. | ACPT-06, ACPT-07 | D-21, D-22, D-36 |
| UAT-07 Owner or project manager approves | Log in as Owner or project manager on an `IN_REVIEW` task. Choose approve and click `确认通过`. | Task moves to `DONE / 已完成`; timeline records the approver, approval time, gate snapshot, and evidence snapshot. | ACPT-07, ACPT-10, EVID-05, ARCH-05 | D-21, D-24, D-30, D-32, D-35, D-38 |
| UAT-08 Owner or project manager rejects | On an `IN_REVIEW` task, choose reject. Enter a 10+ character reason and click `确认打回`. | Task moves to `REJECTED / 打回修改`; rejection reason is appended to history. Reasons under 10 characters are rejected. | ACPT-07, ACPT-08, ACPT-10, ARCH-05 | D-25, D-26, D-28, D-29, D-30, D-32, D-35 |
| UAT-09 request supplement evidence | On an `IN_REVIEW` task, choose request evidence. Enter a 10+ character comment and click `提交补证要求`. | Task remains `IN_REVIEW / 待验收`; supplement request is recorded distinctly from rejection in the timeline. | ACPT-07, ACPT-09, ACPT-10, ARCH-05 | D-27, D-28, D-30, D-32, D-35 |
| UAT-10 append-only history and source evidence edits | Submit a task with selected evidence, then rename/soft-delete the original source evidence if available. Reopen history. | Historical acceptance snapshot remains readable and unchanged; no Phase 4 UI edits historical acceptance records. | ACPT-10, EVID-01, EVID-02 | D-19, D-20, D-31, D-32, D-35, D-36, D-37 |
| UAT-11 DONE endpoint | Approve a task to `DONE`. Attempt to reopen or resubmit through Phase 4 acceptance controls. | No Phase 4 reopen path is available; `DONE` is the endpoint of the acceptance loop. | ACPT-07, ACPT-10 | D-24, D-38 |

## Visual Copy Checklist

- `门禁未通过` appears when gate precheck blocks submission.
- `提交验收` appears only for eligible submitters on the task detail acceptance form.
- `确认通过`, `确认打回`, and `提交补证要求` appear only in the Owner/project-manager Review action area.
- Supplement evidence copy states the task keeps `IN_REVIEW / 待验收`.
- Code evidence form states `手工/模拟记录，不连接 Git 平台。`

## Sign-Off

- [ ] All three task types verified: general, document, and code.
- [ ] Approval, rejection, supplement request, and repeated submission are visible in history.
- [ ] No real Git sync or AI Review behavior appears in Phase 4.
- [ ] No Phase 5 notification, report, or workbench UI appears in Phase 4.
