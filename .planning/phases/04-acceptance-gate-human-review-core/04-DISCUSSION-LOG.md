# Phase 4: 证据门禁与人工验收核心 - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-01
**Phase:** 4-证据门禁与人工验收核心
**Areas discussed:** 提交验收入口与门禁反馈, 三类任务的证据要求, Review 决策与状态流转, 验收历史与审计展示

---

## 提交验收入口与门禁反馈

| Option | Description | Selected |
|--------|-------------|----------|
| 完整详情页为主，抽屉只给提示入口 | 抽屉显示可提交/不可提交提示和入口，真正提交、失败原因、补证说明都在任务完整详情页完成。 | ✓ |
| 任务抽屉直接提交验收 | 路径短，但抽屉会变重，证据、门禁失败和历史容易挤在一起。 | |
| 抽屉和详情页都能完整提交 | 最方便但实现和状态同步更复杂，Phase 4 UI 容易变散。 | |

**User's choice:** 1  
**Notes:** 提交验收以完整任务详情页为主，任务抽屉只提供轻量提示和入口。

| Option | Description | Selected |
|--------|-------------|----------|
| 按门禁项分组展示，可逐项修复 | 展示工作日志缺失、未解除阻塞、文档证据缺失、说明不足等具体问题和下一步动作。 | ✓ |
| 只显示一段汇总错误 | 实现简单，但说服力弱。 | |
| 弹窗展示失败原因 | 突出但不适合承载持续修复。 | |

**User's choice:** 1  
**Notes:** 门禁失败原因按门禁项分组展示，并提供逐项修复提示。

| Option | Description | Selected |
|--------|-------------|----------|
| 详情页实时预检 + 点击提交时强校验 | 前端提前展示缺口，后端提交时事务内强校验。 | ✓ |
| 只在点击提交时检查 | 实现更轻，但用户点了才知道缺什么。 | |
| 每次任务/日志/证据变化后自动弹出提示 | 反馈积极但容易打扰执行流程。 | |

**User's choice:** 1  
**Notes:** 前端实时预检，后端最终可信。

| Option | Description | Selected |
|--------|-------------|----------|
| 验收说明必填，证据按任务类型补齐 | 所有任务需填写不少于 10 字说明，文档/代码任务补齐对应证据。 | ✓ |
| 只要求选择证据，不要求说明 | 操作更快，但 Review 缺少提交人的交付解释。 | |
| 说明和证据都可选，系统只看已有数据 | 最轻，但削弱证据门禁可信度。 | |

**User's choice:** 1  
**Notes:** 普通任务看日志/子任务/说明，文档任务必须关联文档附件，代码任务必须关联 Commit、PR/MR 或代码审核记录。

---

## 三类任务的证据要求

| Option | Description | Selected |
|--------|-------------|----------|
| 项目/任务附件上传 + 作为验收证据选择 | 上传文档或附件，保存元数据、权限和软删除状态，提交验收时选择至少 1 个。 | ✓ |
| 只允许填写文档链接 | 实现更轻，但削弱可追溯证据可信度。 | |
| 先不做真实附件，只做占位证据记录 | 风险低，但 Phase 4 核心验收能力不足。 | |

**User's choice:** 1  
**Notes:** 文档任务支持项目/任务附件上传，并在提交验收时选择附件作为证据。

| Option | Description | Selected |
|--------|-------------|----------|
| 手工/模拟录入结构化代码证据 | 支持 Commit、PR/MR、代码审核记录三类证据，不连接 Git 平台。 | ✓ |
| 沿用工作日志里的可选 Commit 字段即可 | 实现轻，但证据和工作日志混在一起。 | |
| 直接接入真实 GitHub/GitLab | 体验强，但超出 Phase 4 边界。 | |

**User's choice:** 1  
**Notes:** 代码任务使用手工/模拟录入的结构化代码证据。

| Option | Description | Selected |
|--------|-------------|----------|
| 若选择代码审核记录作为证据，则未解决评论数必须为 0 | 贴合 ACPT-05，能演示代码审核只是证据，不等于完成。 | ✓ |
| 允许未解决评论，但要求提交人说明原因 | 灵活但削弱门禁硬度。 | |
| Phase 4 不检查未解决评论数，只保存字段 | 实现轻，但不满足硬门禁。 | |

**User's choice:** 1  
**Notes:** 代码审核记录作为证据时，未解决评论数必须为 0。

| Option | Description | Selected |
|--------|-------------|----------|
| 提交验收时保存证据引用快照 | 保存选择的附件/代码证据、门禁结果和提交说明，保证历史可追溯。 | ✓ |
| 只保存当前关联，历史页面实时读最新证据 | 实现轻，但历史不稳定。 | |
| 只保存提交说明，不保存证据快照 | 最轻，但和证据门禁冲突。 | |

**User's choice:** 1  
**Notes:** 提交验收时保存证据引用快照。

---

## Review 决策与状态流转

| Option | Description | Selected |
|--------|-------------|----------|
| 任务 Owner + 项目经理 | Owner 和项目经理可以通过、打回、要求补充证据；普通参与者只能提交验收。 | ✓ |
| 只有项目经理可以 Review | 权限集中，但削弱 Owner 对交付的责任。 | |
| Owner、项目经理、提交人都可以 Review | 灵活但破坏提交人不能直接完成任务的规则。 | |

**User's choice:** 1  
**Notes:** 任务 Owner + 项目经理可以执行验收 Review。

| Option | Description | Selected |
|--------|-------------|----------|
| 提交成功后进入 IN_REVIEW / 待验收 | 门禁通过并创建验收提交后进入待验收列。 | ✓ |
| 提交成功后仍保持当前执行状态，只增加待验收标记 | 状态保守，但看板不易识别待验收任务。 | |
| 提交成功后直接进入 DONE，再允许 Review 打回 | 破坏不能直接完成的核心价值。 | |

**User's choice:** 1  
**Notes:** 提交验收成功后，任务进入 `IN_REVIEW / 待验收`。

| Option | Description | Selected |
|--------|-------------|----------|
| 打回后进入 REJECTED / 打回修改 | 必须记录不少于 10 字打回原因，并支撑 Phase 5 被打回队列。 | ✓ |
| 打回后回到 IN_PROGRESS / 进行中 | 更像继续执行，但丢失被打回信号。 | |
| 打回后仍保持 IN_REVIEW，只记录打回原因 | 状态少变，但看板难区分待审和已打回。 | |

**User's choice:** 1  
**Notes:** Review 打回后进入 `REJECTED / 打回修改`。

| Option | Description | Selected |
|--------|-------------|----------|
| 保持 IN_REVIEW / 待验收，追加补证要求 | 任务仍在待验收列，提交记录标记需补证。 | ✓ |
| 进入 REJECTED / 打回修改 | 简单但补证会和验收失败打回混在一起。 | |
| 回到 IN_PROGRESS / 进行中 | 适合大改，但补证通常不是重新执行。 | |

**User's choice:** 1  
**Notes:** 要求补充证据时，任务保持 `IN_REVIEW / 待验收`。

---

## 验收历史与审计展示

| Option | Description | Selected |
|--------|-------------|----------|
| 按时间线展示完整验收链路 | 展示提交、门禁快照、补证、打回、通过和再次提交。 | ✓ |
| 只展示当前最新验收状态 | 页面简洁，但历史说服力弱。 | |
| 用表格展示所有提交和 Review | 信息密度高，但缺少交付故事感。 | |

**User's choice:** 1  
**Notes:** 任务详情页用时间线展示完整验收链路。

| Option | Description | Selected |
|--------|-------------|----------|
| 展示每个门禁项的通过/失败状态、原因和相关证据 | 最适合证明系统不是主观点完成。 | ✓ |
| 只展示整体通过/失败和失败数量 | 简洁但审计价值弱。 | |
| 默认折叠细节，只展示摘要 | 页面干净但会隐藏核心价值。 | |

**User's choice:** 1  
**Notes:** 门禁快照展示每个门禁项的通过/失败状态、原因和相关证据。

| Option | Description | Selected |
|--------|-------------|----------|
| 历史不可改，原始证据可软删除但不破坏快照 | 历史记录追加保存，证据软删除不影响当时快照。 | ✓ |
| 允许管理员编辑历史记录 | 运维灵活但破坏审计可信度。 | |
| 证据删除后历史也跟着失效 | 简单但会让已完成证明链断掉。 | |

**User's choice:** 1  
**Notes:** 验收历史不可改，只能追加；原始证据可软删除，但不能破坏历史快照。

| Option | Description | Selected |
|--------|-------------|----------|
| Phase 4 不做重新打开，DONE 视为当前闭环终点 | 聚焦证明验收闭环，不扩展归档/重开逻辑。 | ✓ |
| 允许 Owner/项目经理把 DONE 重新打回 | 更灵活，但扩大状态机和历史边界。 | |
| 允许提交人撤回已通过验收 | 破坏 Review 权威和权限边界。 | |

**User's choice:** 1  
**Notes:** Phase 4 不做重新打开，`DONE` 视为当前闭环终点。

## the agent's Discretion

- Exact API route names, table names, schema names, component names, and implementation decomposition are delegated to planning as long as they follow existing repo patterns.
- The exact acceptance panel layout may be chosen during planning, while preserving task detail as the primary surface and timeline as the audit surface.
- Storage implementation details for MVP attachments may be chosen during planning if metadata, permissions, download, soft delete, and evidence association are preserved.

## Deferred Ideas

- Real GitHub/GitLab integration and webhook/API synchronization.
- Real AI/Agent review.
- Phase 5 workbench queues, notifications, reports, and acceptance analytics.
- Reopening or reworking `DONE` tasks.
- Full document-management features beyond Phase 4 evidence needs.
