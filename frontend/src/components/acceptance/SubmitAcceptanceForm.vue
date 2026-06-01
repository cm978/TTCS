<template>
  <section class="acceptance-section">
    <h2>提交验收</h2>
    <label class="field">
      <span>验收说明</span>
      <textarea v-model="summaryProxy" rows="4" />
      <small>至少 10 个字符，说明本次交付内容和自测结果。</small>
    </label>
    <a-button type="primary" :disabled="!canSubmit" :loading="saving" @click="$emit('submit')">
      {{ canSubmit ? "提交验收" : "门禁未通过" }}
    </a-button>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ summary: string; canSubmit: boolean; saving?: boolean }>();
const emit = defineEmits<{ "update:summary": [value: string]; submit: [] }>();

const summaryProxy = computed({
  get: () => props.summary,
  set: (value) => emit("update:summary", value)
});
</script>

<style scoped>
.acceptance-section,
.field {
  display: grid;
  gap: 12px;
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
