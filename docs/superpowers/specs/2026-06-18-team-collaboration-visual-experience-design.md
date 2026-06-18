# TTCS Team Collaboration Visual Experience Design

Date: 2026-06-18
Status: Approved direction, pending implementation plan
Scope: Frontend experience first, using existing data and minimal derived state

## Goal

Improve the Phase 2/5 collaboration experience so TTCS reads as a team task collaboration system rather than a set of plain lists. The first implementation should make team/project context, reports, member responsibility, and collaboration activity visible with richer visual elements while avoiding a larger backend rewrite.

## Design Direction

Use a "team operations room" structure:

- Team and project are shown as one collaboration map, not two unrelated lists.
- Reports favor visual status, progress, quality, and risk signals over text-heavy panels.
- Members become visible in the workbench, sidebar, and a dedicated member detail page.
- Notification center becomes a collaboration activity surface.

This direction keeps the current MVP boundaries: no real private messaging, no real WebSocket online presence, no fake AI/Git data, and no second acceptance workspace.

## Team And Project Page

Replace the current two-column list emphasis with a team operations overview.

Primary surfaces:

- Team operation cards with team identity, member count, online or recent activity status, active project count, open task count, and risk count.
- Project progress cards nested under the selected team, showing completion percent, task status distribution, waiting review count, and blocker count.
- Member presence strip for the selected team, using avatars or initials, role labels, and derived status such as active, busy, or offline.
- Recent collaboration activity strip for task assignment, status changes, work logs, acceptance events, and comments when available.

Expected behavior:

- Selecting a team updates the project cards, member strip, and activity context.
- Project cards link to project detail, board, and reports.
- Member avatars link to the member detail page.
- Empty states explain what is currently missing without inventing future data.

## Report Visualization

Project reports should move from form-like text blocks to scan-friendly visual modules.

Recommended modules:

- Progress ring for overall completion.
- Stacked status distribution bar for TODO, IN_PROGRESS, IN_REVIEW, REJECTED, and DONE.
- Acceptance quality ring showing pass rate, rejection count, and waiting review count.
- Risk heatmap for blockers, overdue tasks, rejected tasks, and missing work logs.
- Member contribution bars for work hours, owned tasks, and completed tasks when available.
- Blocker timeline for unresolved blockers, sorted by age.

The report can still include a compact fallback table for accessibility and exact values, but the visual summary should be the first scan target.

## Member Detail Page

Add a dedicated route:

```text
/teams/:teamId/members/:memberId
```

The page should satisfy the SRS member homepage requirement without requiring the full future analytics system.

Sections:

- Profile summary: avatar or initials, display name, role, email visibility, joined date if available, and skill tags when available or editable.
- Responsibility summary: owned task count, completed task count, current blockers, waiting review involvement, and this-week work hours when available.
- Current responsibilities: visual task cards grouped by status or priority.
- Project involvement: compact project cards with role, progress, and open work count.
- Recent work trail: work logs, task status changes, acceptance activity, and notifications involving this member.
- Self-edit affordance: when the viewed member is the current user, show an "edit profile" action for editable profile fields.

Initial implementation may derive missing profile fields conservatively from existing user/team/task data. If skills, title, or join date are not present, show a neutral empty state rather than fake data.

## Workbench And Sidebar Member Visibility

Add lightweight member context to the daily work surface.

Workbench:

- Add a "team members" compact panel showing members, derived status, owned work count, and blockers.
- Member cards link to the member detail page.
- Show who owns today's highest-risk work where relevant.

Sidebar:

- Add a small team presence section where layout space allows.
- Show avatar or initials, name, derived status, and owned task count.
- Use accessible text and icons; do not rely on color alone.

Derived status rules for this pass:

- Active: member has recent task, work log, notification, or acceptance activity.
- Busy: member owns blocked, rejected, or waiting-review work.
- Offline: no recent visible activity in the current data.

These are product-facing derived states, not real realtime presence.

## Collaboration Activity Without Private Messaging

Do not build real private messages in this pass.

Instead, represent collaboration through task-context comments and activity:

- Task detail can expose a comment or message-like collaboration area if the backing data exists or is added as a minimal task-comment endpoint later.
- Notification center should present activity categories such as comments, mentions, task assignment, status change, blocker updates, acceptance submission, approval, rejection, and supplement request.
- Member detail should show recent activity involving that member.
- Workbench should surface recent notifications as a live feed.

If comment creation is not implemented in this pass, the UI must avoid pretending that a message was sent. It may show read-only activity and a disabled or deferred comment affordance with clear copy.

## Testing Strategy

Frontend unit tests:

- Team/project page renders operation cards, project visual cards, member strip, and links.
- Project report renders visual modules with accessible labels and exact numeric text.
- Member detail route renders profile summary, responsibility metrics, current tasks, project involvement, and recent activity.
- Current-user member page shows edit affordance; other member pages do not show self-edit controls.
- Workbench/sidebar member cards link to member detail.
- Notification center renders activity categories and empty states without private-message claims.

Browser QA:

- Verify `/teams-projects` or the existing team/project route at desktop and mobile widths.
- Verify a project report page shows visual charts without horizontal overflow.
- Verify member detail pages from workbench/sidebar/team page navigation.
- Verify notification center appears as collaboration activity, not an idle empty panel when notification data exists.

Manual UAT:

- Seed or create a small scenario with one team, one project, multiple members, two task statuses, one blocker, and at least one notification/activity.
- Confirm the same collaboration context is visible from team/project, workbench, report, notification center, and member detail.
- Confirm no UI claims real private messaging or realtime online status.

## Non-Goals

- Real private chat or direct messages.
- WebSocket-backed online, busy, or offline presence.
- Full member analytics beyond currently available task/work-log/notification data.
- Report export or configurable BI dashboards.
- AI, Git synchronization, or future-phase fake data.
- Duplicating the task detail acceptance workspace.

## Implementation Notes

- Follow `design-system/MASTER.md`: operational SaaS cockpit, semantic tokens, lucide icons, visible focus states, accessible labels, and responsive layout.
- Keep components bounded: shared visual widgets are acceptable when they reduce duplication, but avoid a broad design-system rewrite.
- Use existing Pinia/API patterns first. Add new API only if current data cannot support a credible member detail page.
- Preserve the fixed task status contract: TODO, IN_PROGRESS, IN_REVIEW, REJECTED, DONE.
- Prefer honest empty states over decorative filler.
