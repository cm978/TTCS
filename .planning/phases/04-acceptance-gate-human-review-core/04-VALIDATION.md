---
phase: 04
slug: acceptance-gate-human-review-core
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-06-01
---

# Phase 04 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Backend framework** | pytest 8.x |
| **Backend config file** | `backend/pyproject.toml` |
| **Frontend framework** | Vitest 2.x + Vue Test Utils |
| **Frontend config file** | `frontend/package.json` |
| **Quick run command** | `cd backend && uv run pytest tests/test_acceptance.py` |
| **Full suite command** | `cd backend && uv run pytest && cd ../frontend && npm run test:unit -- --run && npm run typecheck && npm run build` |
| **Estimated runtime** | ~120 seconds |

---

## Sampling Rate

- **After every task commit:** Run the targeted backend or frontend command listed for that task.
- **After every plan wave:** Run `cd backend && uv run pytest` plus relevant frontend unit/type checks for touched UI.
- **Before `$gsd-verify-work`:** Backend full tests, frontend unit tests, typecheck, build, and Alembic upgrade must be green.
- **Max feedback latency:** 120 seconds for the quick targeted suite; full suite allowed at wave/final boundaries.

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | ACPT-10, EVID-01, EVID-02 | T-04-01 | Evidence metadata and acceptance rows are append-only; deleted files cannot bypass access checks | unit/API | `cd backend && uv run pytest tests/test_acceptance.py` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 1 | ACPT-01, ACPT-02, ACPT-03, ACPT-04, ACPT-05, ACPT-06 | T-04-02 | Gate failures return structured reasons without creating submissions | unit/API | `cd backend && uv run pytest tests/test_acceptance.py` | ❌ W0 | ⬜ pending |
| 04-03-01 | 03 | 2 | ACPT-07, ACPT-08, ACPT-09, ACPT-10 | T-04-03 | Only Owner/project manager can Review; Review writes state and history transactionally | unit/API | `cd backend && uv run pytest tests/test_acceptance.py` | ❌ W0 | ⬜ pending |
| 04-04-01 | 04 | 2 | ACPT-01..10, EVID-01..05 | T-04-04 | UI exposes evidence gates and Review actions only to authorized users | component | `cd frontend && npm run test:unit -- --run src/views/acceptance.spec.ts` | ❌ W0 | ⬜ pending |
| 04-05-01 | 05 | 3 | ACPT-01..10, EVID-01..05, ARCH-05 | T-04-05 | End-to-end acceptance path passes full regression, build, and migration checks | integration | `cd backend && uv run pytest && cd ../frontend && npm run test:unit -- --run && npm run typecheck && npm run build` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/test_acceptance.py` — targeted backend acceptance service/API tests for Phase 4 requirements.
- [ ] `frontend/src/views/acceptance.spec.ts` — targeted frontend acceptance component/view tests.
- [ ] Test fixtures for task participants, project managers, document tasks, code tasks, attachments, code evidence, and unresolved blockers.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Visual acceptance timeline hierarchy and density | ACPT-10 | Automated component tests can check content but not final visual scanning quality | Open a task with at least submit, supplement, reject, resubmit, approve history; verify timeline reads top-to-bottom without overlapping text at desktop and mobile widths. |
| Attachment download through browser | EVID-01 | Unit/API tests cover authorization; browser download UX may need manual confirmation | Upload a document evidence file, submit acceptance, then download it from the task detail evidence panel as an authorized project member. |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies.
- [x] Sampling continuity: no 3 consecutive tasks without automated verify.
- [x] Wave 0 covers all MISSING references.
- [x] No watch-mode flags.
- [x] Feedback latency < 120s for targeted checks.
- [x] `nyquist_compliant: true` set in frontmatter.

**Approval:** pending
