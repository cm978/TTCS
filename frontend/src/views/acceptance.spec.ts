import { shallowMount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AcceptanceGateChecklist from "../components/acceptance/AcceptanceGateChecklist.vue";
import AcceptanceHistoryTimeline from "../components/acceptance/AcceptanceHistoryTimeline.vue";
import AcceptancePanel from "../components/acceptance/AcceptancePanel.vue";
import EvidencePicker from "../components/acceptance/EvidencePicker.vue";
import ReviewAcceptanceModal from "../components/acceptance/ReviewAcceptanceModal.vue";
import SubmitAcceptanceForm from "../components/acceptance/SubmitAcceptanceForm.vue";
import type { AcceptanceGateResult, AcceptanceSubmission, CodeEvidence } from "../types/acceptance";
import type { TaskDetail } from "../types/task";

vi.mock("../api/acceptance", () => ({
  getAcceptanceGate: vi.fn(async () => ({
    task_id: 1,
    task_type: "CODE",
    can_submit: true,
    checks: []
  })),
  listTaskAttachments: vi.fn(async () => []),
  listCodeEvidence: vi.fn(async () => []),
  listAcceptanceSubmissions: vi.fn(async () => []),
  listAcceptanceEvidence: vi.fn(async () => []),
  submitAcceptance: vi.fn(async () => ({ task_status: "IN_REVIEW" })),
  reviewAcceptance: vi.fn(async () => ({ task_status: "DONE" })),
  uploadTaskAttachment: vi.fn(),
  deleteTaskAttachment: vi.fn(),
  createCodeEvidence: vi.fn(),
  deleteCodeEvidence: vi.fn(),
  downloadTaskAttachment: vi.fn()
}));

const gateFail: AcceptanceGateResult = {
  task_id: 1,
  task_type: "CODE",
  can_submit: false,
  checks: [
    { code: "ACTOR_CAN_SUBMIT", label: "提交权限", passed: true, message: "可以提交验收", action: null, evidence: [] },
    { code: "WORK_LOG_REQUIRED", label: "工作日志", passed: false, message: "缺少可用工作日志", action: "先填写工作日志", evidence: [] },
    { code: "CODE_EVIDENCE_REQUIRED", label: "代码证据", passed: false, message: "代码任务需要 Commit、PR/MR 或代码审核证据", action: "添加或选择代码证据", evidence: [] }
  ]
};

const gatePass: AcceptanceGateResult = {
  ...gateFail,
  can_submit: true,
  checks: gateFail.checks.map((check) => ({ ...check, passed: true, message: `${check.label}已通过`, action: null }))
};

const longEvidence: CodeEvidence = {
  id: 7,
  project_id: 1,
  task_id: 1,
  created_by_id: 1,
  evidence_type: "CODE_REVIEW",
  identifier: "CR-VERY-LONG-IDENTIFIER-20260601-ACCEPTANCE-GATE-HUMAN-REVIEW",
  title: "代码审核记录",
  reference_url: "https://example.com/reviews/CR-VERY-LONG-IDENTIFIER-20260601-ACCEPTANCE-GATE-HUMAN-REVIEW",
  status: "APPROVED",
  unresolved_comment_count: 0,
  metadata: {},
  deleted_at: null,
  created_at: "2026-06-01T00:00:00Z",
  updated_at: "2026-06-01T00:00:00Z"
};

const submission: AcceptanceSubmission = {
  id: 3,
  task_id: 1,
  submitted_by_id: 1,
  summary: "Ready for acceptance Review",
  status: "NEEDS_EVIDENCE",
  gate_snapshot: gatePass,
  submitted_at: "2026-06-01T00:00:00Z",
  created_at: "2026-06-01T00:00:00Z",
  updated_at: "2026-06-01T00:00:00Z",
  evidence: [
    {
      id: 5,
      submission_id: 3,
      task_id: 1,
      source_type: "CODE_REVIEW",
      source_id: 7,
      title: "代码审核记录",
      metadata: { unresolved_comment_count: 0 },
      created_at: "2026-06-01T00:00:00Z"
    }
  ],
  reviews: [
    {
      id: 6,
      submission_id: 3,
      task_id: 1,
      reviewer_id: 2,
      result: "NEEDS_EVIDENCE",
      comment: "Please provide demo screenshot",
      created_at: "2026-06-01T00:00:00Z"
    }
  ]
};

const task: TaskDetail = {
  id: 1,
  project_id: 1,
  column_id: 1,
  owner_id: 9,
  title: "验收任务",
  description: null,
  task_type: "CODE",
  status: "IN_REVIEW",
  priority: "HIGH",
  due_date: null,
  labels: [],
  progress: 80,
  is_blocked: false,
  current_blocker_summary: null,
  acceptance_summary: null,
  deleted_at: null,
  created_at: "2026-06-01T00:00:00Z",
  updated_at: "2026-06-01T00:00:00Z",
  participants: [],
  subtasks: [],
  dependencies: [],
  work_logs: [],
  column: null,
  owner: null,
  blocker_summary: null
};

const stubs = {
  "a-alert": { template: "<div><slot name='message' /></div>" },
  "a-skeleton": { template: "<div />" },
  "a-tag": { template: "<span><slot /></span>" },
  "a-button": { props: ["disabled"], template: "<button :disabled='disabled'><slot /></button>" },
  "a-modal": { template: "<div><slot /></div>" },
  "a-radio-group": { template: "<div><slot /></div>" },
  "a-radio": { template: "<label><slot /></label>" }
};

describe("acceptance workspace UI", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("renders grouped failed gate copy with text status", () => {
    const wrapper = shallowMount(AcceptanceGateChecklist, {
      props: { gate: gateFail },
      global: { stubs }
    });

    expect(wrapper.text()).toContain("门禁未通过，请先处理下列问题。");
    expect(wrapper.text()).toContain("基础门禁");
    expect(wrapper.text()).toContain("代码证据");
    expect(wrapper.text()).toContain("先填写工作日志");
  });

  it("disables submit when gate fails and enables when it passes", async () => {
    const wrapper = shallowMount(SubmitAcceptanceForm, {
      props: { summary: "Ready for acceptance", canSubmit: false },
      global: { stubs }
    });

    expect(wrapper.text()).toContain("验收说明");
    expect(wrapper.text()).toContain("至少 10 个字符，说明本次交付内容和自测结果。");
    expect(wrapper.find("button").attributes("disabled")).toBeDefined();
    await wrapper.setProps({ canSubmit: true });
    expect(wrapper.find("button").attributes("disabled")).toBeUndefined();
    expect(wrapper.text()).toContain("提交验收");
  });

  it("renders evidence picker upload/manual-git copy and wraps long evidence text", () => {
    const wrapper = shallowMount(EvidencePicker, {
      props: { attachments: [], codeEvidence: [longEvidence], attachmentIds: [], codeEvidenceIds: [] },
      global: { stubs }
    });

    expect(wrapper.text()).toContain("上传交付文档");
    expect(wrapper.text()).toContain("手工/模拟记录，不连接 Git 平台。");
    expect(wrapper.text()).toContain("CR-VERY-LONG-IDENTIFIER");
    expect(wrapper.find(".wrap").exists()).toBe(true);
  });

  it("renders Review controls only when actor can Review", async () => {
    const hidden = shallowMount(ReviewAcceptanceModal, {
      props: { canReview: false },
      global: { stubs }
    });
    expect(hidden.text()).not.toContain("通过验收");

    const visible = shallowMount(ReviewAcceptanceModal, {
      props: { canReview: true },
      global: { stubs }
    });
    expect(visible.text()).toContain("通过验收");
    expect(visible.text()).toContain("打回修改");
    expect(visible.text()).toContain("要求补充证据");
  });

  it("renders empty and populated acceptance timeline proof", () => {
    const empty = shallowMount(AcceptanceHistoryTimeline, { props: { submissions: [] } });
    expect(empty.text()).toContain("暂无验收记录");

    const wrapper = shallowMount(AcceptanceHistoryTimeline, { props: { submissions: [submission] } });
    expect(wrapper.text()).toContain("提交补证要求");
    expect(wrapper.text()).toContain("门禁快照");
    expect(wrapper.text()).toContain("证据快照");
    expect(wrapper.text()).toContain("Please provide demo screenshot");
  });

  it("passes Review visibility into the integrated AcceptancePanel", async () => {
    const wrapper = shallowMount(AcceptancePanel, {
      props: { task, currentUserId: 9, isProjectManager: false },
      global: {
        plugins: [createPinia()],
        stubs: {
          AcceptanceGateChecklist: true,
          EvidencePicker: true,
          SubmitAcceptanceForm: true,
          AcceptanceHistoryTimeline: true,
          ReviewAcceptanceModal: true
        }
      }
    });

    const review = wrapper.findComponent({ name: "ReviewAcceptanceModal" });
    expect(review.props("canReview")).toBe(true);
  });
});
