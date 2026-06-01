<template>
  <section class="acceptance-panel">
    <div class="status-strip">
      <span>{{ statusLabel(task.status) }}</span>
      <span>{{ typeLabel(task.task_type) }}</span>
      <span>{{ task.is_blocked ? "阻塞中" : "无阻塞" }}</span>
      <span>{{ gate?.can_submit ? "可提交验收" : "待补证据" }}</span>
    </div>
    <AcceptanceGateChecklist :gate="gate" :loading="loading" />
    <EvidencePicker
      v-model:attachment-ids="attachmentIds"
      v-model:code-evidence-ids="codeEvidenceIds"
      :attachments="attachments"
      :code-evidence="codeEvidence"
      :saving="saving"
      @upload="handleUpload"
      @create-code="handleCreateCode"
    />
    <SubmitAcceptanceForm v-model:summary="summary" :can-submit="Boolean(gate?.can_submit)" :saving="saving" @submit="handleSubmit" />
    <ReviewAcceptanceModal :can-review="canReview" :saving="saving" @review="handleReview" />
    <AcceptanceHistoryTimeline :submissions="submissions" />
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";

import { useAcceptanceStore } from "../../stores/acceptance";
import type { CodeEvidenceCreatePayload } from "../../types/acceptance";
import type { TaskDetail, TaskStatus, TaskType } from "../../types/task";
import AcceptanceGateChecklist from "./AcceptanceGateChecklist.vue";
import AcceptanceHistoryTimeline from "./AcceptanceHistoryTimeline.vue";
import EvidencePicker from "./EvidencePicker.vue";
import ReviewAcceptanceModal from "./ReviewAcceptanceModal.vue";
import SubmitAcceptanceForm from "./SubmitAcceptanceForm.vue";

const props = defineProps<{ task: TaskDetail; currentUserId: number | null; isProjectManager?: boolean }>();
const emit = defineEmits<{ changed: [] }>();
const acceptance = useAcceptanceStore();
const summary = ref("");
const attachmentIds = ref<number[]>([]);
const codeEvidenceIds = ref<number[]>([]);
const gate = computed(() => acceptance.gatesByTask[props.task.id] ?? null);
const attachments = computed(() => acceptance.attachmentsByTask[props.task.id] ?? []);
const codeEvidence = computed(() => acceptance.codeEvidenceByTask[props.task.id] ?? []);
const submissions = computed(() => acceptance.submissionsByTask[props.task.id] ?? []);
const loading = computed(() => acceptance.loading);
const saving = computed(() => acceptance.saving);
const canReview = computed(
  () => props.task.status === "IN_REVIEW" && Boolean(props.currentUserId && (props.task.owner_id === props.currentUserId || props.isProjectManager))
);

function load() {
  void acceptance.loadWorkspace(props.task.id, summary.value, attachmentIds.value, codeEvidenceIds.value);
}

watch([summary, attachmentIds, codeEvidenceIds], () => {
  void acceptance.refreshGate(props.task.id, summary.value, attachmentIds.value, codeEvidenceIds.value);
});

watch(
  () => props.task.id,
  () => load()
);

onMounted(load);

async function handleUpload(file: File) {
  const attachment = await acceptance.uploadAttachment(props.task.id, file);
  attachmentIds.value = [...attachmentIds.value, attachment.id];
}

async function handleCreateCode(payload: CodeEvidenceCreatePayload) {
  const evidence = await acceptance.createCodeEvidence(props.task.id, payload);
  codeEvidenceIds.value = [...codeEvidenceIds.value, evidence.id];
}

async function handleSubmit() {
  await acceptance.submit(props.task.id, {
    summary: summary.value,
    evidence: [
      ...attachmentIds.value.map((id) => ({ source_type: "ATTACHMENT" as const, source_id: id })),
      ...codeEvidenceIds.value.map((id) => {
        const item = codeEvidence.value.find((evidence) => evidence.id === id);
        return { source_type: item?.evidence_type ?? ("COMMIT" as const), source_id: id };
      })
    ]
  });
  emit("changed");
}

async function handleReview(payload: { result: "APPROVED" | "REJECTED" | "NEEDS_EVIDENCE"; comment?: string | null }) {
  await acceptance.review(props.task.id, payload);
  emit("changed");
}

function statusLabel(status: TaskStatus) {
  return { TODO: "待办", IN_PROGRESS: "进行中", IN_REVIEW: "待验收", REJECTED: "打回修改", DONE: "已完成", CLOSED: "已关闭", DELETED: "已删除" }[status];
}

function typeLabel(type: TaskType) {
  return { GENERAL: "普通任务", DOCUMENT: "文档任务", CODE: "代码任务" }[type];
}
</script>

<style scoped>
.acceptance-panel {
  display: grid;
  gap: 20px;
}

.status-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.status-strip span {
  min-height: 32px;
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border: 1px solid color-mix(in srgb, var(--color-review) 28%, var(--color-border));
  border-radius: var(--radius-sm);
  color: var(--color-text);
  background: color-mix(in srgb, var(--color-review) 7%, var(--color-surface));
  font-size: 14px;
  font-weight: 700;
}
</style>
