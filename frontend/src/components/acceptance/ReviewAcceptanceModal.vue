<template>
  <section v-if="canReview" class="review-actions">
    <h2>验收 Review</h2>
    <div class="review-buttons">
      <a-button @click="open('APPROVED')">通过验收</a-button>
      <a-button danger @click="open('REJECTED')">打回修改</a-button>
      <a-button @click="open('NEEDS_EVIDENCE')">要求补充证据</a-button>
    </div>
    <a-modal v-model:open="modalOpen" :title="modalTitle" :ok-text="primaryLabel" :ok-button-props="{ disabled: !valid }" @ok="submit">
      <a-radio-group v-model:value="result" class="result-group">
        <a-radio value="APPROVED">通过验收</a-radio>
        <a-radio value="REJECTED">打回修改</a-radio>
        <a-radio value="NEEDS_EVIDENCE">要求补充证据</a-radio>
      </a-radio-group>
      <label class="field">
        <span>{{ result === "APPROVED" ? "Review 备注" : "原因说明" }}</span>
        <textarea v-model="comment" rows="4" />
        <small v-if="result !== 'APPROVED'">至少 10 个字符。</small>
      </label>
    </a-modal>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";

import type { AcceptanceReviewPayload, AcceptanceReviewResult } from "../../types/acceptance";

defineProps<{ canReview: boolean; saving?: boolean }>();
const emit = defineEmits<{ review: [payload: AcceptanceReviewPayload] }>();

const modalOpen = ref(false);
const result = ref<AcceptanceReviewResult>("APPROVED");
const comment = ref("");
const primaryLabel = computed(() => {
  if (result.value === "APPROVED") return "确认通过";
  if (result.value === "REJECTED") return "确认打回";
  return "提交补证要求";
});
const modalTitle = computed(() => `验收 Review · ${primaryLabel.value}`);
const valid = computed(() => result.value === "APPROVED" || comment.value.trim().length >= 10);

function open(next: AcceptanceReviewResult) {
  result.value = next;
  comment.value = "";
  modalOpen.value = true;
}

function submit() {
  if (!valid.value) return;
  emit("review", { result: result.value, comment: comment.value.trim() || null });
  modalOpen.value = false;
}
</script>

<style scoped>
.review-actions,
.field {
  display: grid;
  gap: 12px;
}

.review-buttons,
.result-group {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

h2 {
  margin: 0;
  font-size: 20px;
}

.field span {
  font-weight: 700;
}

textarea {
  min-height: 96px;
  padding: 10px 12px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-text);
  resize: vertical;
}

small {
  color: var(--color-text-muted);
}
</style>
