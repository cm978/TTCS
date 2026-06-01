<template>
  <section class="acceptance-section">
    <header class="section-heading">
      <div>
        <p class="eyebrow">验收证据</p>
        <h2>验收证据</h2>
      </div>
    </header>
    <div class="evidence-grid">
      <section class="evidence-block">
        <h3>交付文档</h3>
        <p class="helper">上传交付文档，作为文档任务的验收证据。</p>
        <label class="upload-label">
          <input type="file" @change="handleFile" />
          <UploadCloud aria-hidden="true" />
          <span>上传交付文档</span>
        </label>
        <label v-for="attachment in attachments" :key="attachment.id" class="choice-row">
          <input v-model="selectedAttachments" type="checkbox" :value="attachment.id" />
          <span class="wrap">{{ attachment.filename }}</span>
        </label>
        <p v-if="attachments.length === 0" class="empty">暂无附件证据。</p>
      </section>
      <section class="evidence-block">
        <h3>代码证据</h3>
        <p class="helper">手工/模拟记录，不连接 Git 平台。</p>
        <div class="code-form">
          <label class="field">
            <span>类型</span>
            <select v-model="codeForm.evidence_type">
              <option value="COMMIT">Commit</option>
              <option value="PR">PR/MR</option>
              <option value="CODE_REVIEW">代码审核</option>
            </select>
          </label>
          <label class="field">
            <span>标识</span>
            <input v-model="codeForm.identifier" placeholder="abc123 / PR-12 / CR-8" />
          </label>
          <label class="field">
            <span>标题</span>
            <input v-model="codeForm.title" />
          </label>
          <label class="field">
            <span>链接</span>
            <input v-model="codeForm.reference_url" />
          </label>
          <label class="field">
            <span>未解决评论数</span>
            <input v-model.number="codeForm.unresolved_comment_count" min="0" type="number" />
          </label>
          <a-button :disabled="!canCreateCode" @click="createCode">添加代码证据</a-button>
        </div>
        <label v-for="item in codeEvidence" :key="item.id" class="choice-row">
          <input v-model="selectedCodeEvidence" type="checkbox" :value="item.id" />
          <span class="wrap" :title="`${item.identifier} ${item.reference_url || ''}`">{{ evidenceLabel(item) }}</span>
        </label>
        <p v-if="codeEvidence.length === 0" class="empty">暂无代码证据。</p>
      </section>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, reactive, watch } from "vue";
import { UploadCloud } from "lucide-vue-next";

import type { CodeEvidence, CodeEvidenceCreatePayload, CodeEvidenceType, TaskAttachment } from "../../types/acceptance";

const props = defineProps<{
  attachments: TaskAttachment[];
  codeEvidence: CodeEvidence[];
  attachmentIds: number[];
  codeEvidenceIds: number[];
  saving?: boolean;
}>();
const emit = defineEmits<{
  "update:attachmentIds": [ids: number[]];
  "update:codeEvidenceIds": [ids: number[]];
  upload: [file: File];
  "create-code": [payload: CodeEvidenceCreatePayload];
}>();

const selectedAttachments = computed({
  get: () => props.attachmentIds,
  set: (ids) => emit("update:attachmentIds", ids)
});
const selectedCodeEvidence = computed({
  get: () => props.codeEvidenceIds,
  set: (ids) => emit("update:codeEvidenceIds", ids)
});
const codeForm = reactive({
  evidence_type: "COMMIT" as CodeEvidenceType,
  identifier: "",
  title: "",
  reference_url: "",
  unresolved_comment_count: 0
});
const canCreateCode = computed(() => codeForm.identifier.trim().length > 0 && codeForm.title.trim().length >= 2);

watch(
  () => codeForm.evidence_type,
  (type) => {
    codeForm.unresolved_comment_count = type === "CODE_REVIEW" ? codeForm.unresolved_comment_count : 0;
  }
);

function handleFile(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0];
  if (file) {
    emit("upload", file);
  }
}

function createCode() {
  if (!canCreateCode.value) return;
  emit("create-code", {
    evidence_type: codeForm.evidence_type,
    identifier: codeForm.identifier.trim(),
    title: codeForm.title.trim(),
    reference_url: codeForm.reference_url.trim() || null,
    status: codeForm.evidence_type === "CODE_REVIEW" ? "APPROVED" : "RECORDED",
    unresolved_comment_count: codeForm.evidence_type === "CODE_REVIEW" ? codeForm.unresolved_comment_count : null,
    metadata: { manual: true }
  });
  codeForm.identifier = "";
  codeForm.title = "";
  codeForm.reference_url = "";
  codeForm.unresolved_comment_count = 0;
}

function evidenceLabel(item: CodeEvidence) {
  return `${item.evidence_type} · ${item.identifier} · ${item.title}`;
}
</script>

<style scoped>
.acceptance-section,
.evidence-block,
.code-form {
  display: grid;
  gap: 12px;
}

.section-heading,
.evidence-grid {
  display: grid;
  gap: 16px;
}

.evidence-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.eyebrow,
h2,
h3,
p {
  margin: 0;
}

.eyebrow {
  color: var(--color-review);
  font-size: 13px;
  font-weight: 700;
}

h2 {
  font-size: 20px;
}

.helper,
.empty {
  color: var(--color-text-muted);
  line-height: 1.45;
}

.upload-label,
.choice-row,
.field {
  display: grid;
  gap: 8px;
}

.upload-label,
.choice-row {
  grid-template-columns: 20px minmax(0, 1fr);
  align-items: center;
}

.upload-label {
  min-height: 44px;
  padding: 10px 12px;
  border: 1px dashed var(--color-review);
  border-radius: var(--radius-md);
  cursor: pointer;
}

.upload-label input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}

.field span {
  font-size: 14px;
  font-weight: 700;
}

.field input,
.field select {
  min-height: 40px;
  padding: 6px 10px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
}

.wrap {
  min-width: 0;
  overflow-wrap: anywhere;
}

@media (max-width: 900px) {
  .evidence-grid {
    grid-template-columns: 1fr;
  }
}
</style>
