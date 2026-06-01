<template>
  <section class="acceptance-section">
    <header class="section-heading">
      <div>
        <p class="eyebrow">验收门禁</p>
        <h2>验收门禁</h2>
      </div>
      <a-tag :class="gate?.can_submit ? 'status-pass' : 'status-fail'">{{ gate?.can_submit ? "可提交验收" : "门禁未通过" }}</a-tag>
    </header>
    <a-alert v-if="gate && !gate.can_submit" type="warning" show-icon>
      <template #message>门禁未通过，请先处理下列问题。</template>
    </a-alert>
    <a-skeleton v-if="loading" active :paragraph="{ rows: 4 }" />
    <div v-else class="gate-groups">
      <section v-for="group in groups" :key="group.title" class="gate-group">
        <h3>{{ group.title }}</h3>
        <article v-for="check in group.checks" :key="check.code" class="gate-row" :class="{ passed: check.passed }">
          <CheckCircle2 v-if="check.passed" class="gate-icon pass" aria-hidden="true" />
          <AlertCircle v-else class="gate-icon fail" aria-hidden="true" />
          <div>
            <strong>{{ check.label }}</strong>
            <p>{{ check.message }}</p>
            <p v-if="check.action" class="action">{{ check.action }}</p>
          </div>
        </article>
        <p v-if="group.checks.length === 0" class="empty">当前任务无需此类门禁。</p>
      </section>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed } from "vue";
import { AlertCircle, CheckCircle2 } from "lucide-vue-next";

import type { AcceptanceGateCheck, AcceptanceGateResult } from "../../types/acceptance";

const props = defineProps<{ gate: AcceptanceGateResult | null; loading?: boolean }>();

const baseCodes = new Set(["ACTOR_CAN_SUBMIT", "SUBTASKS_COMPLETED", "SUMMARY_REQUIRED", "WORK_LOG_REQUIRED", "BLOCKER_UNRESOLVED"]);
const documentCodes = new Set(["DOCUMENT_REQUIRED"]);
const codeCodes = new Set(["CODE_EVIDENCE_REQUIRED", "CODE_REVIEW_COMMENTS_OPEN"]);

const groups = computed(() => {
  const checks = props.gate?.checks ?? [];
  const by = (predicate: (check: AcceptanceGateCheck) => boolean) => checks.filter(predicate);
  return [
    { title: "基础门禁", checks: by((check) => baseCodes.has(check.code)) },
    { title: "文档证据", checks: by((check) => documentCodes.has(check.code)) },
    { title: "代码证据", checks: by((check) => codeCodes.has(check.code)) }
  ];
});
</script>

<style scoped>
.acceptance-section,
.gate-groups,
.gate-group {
  display: grid;
  gap: 16px;
}

.section-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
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

h3 {
  font-size: 15px;
}

.gate-row {
  display: grid;
  grid-template-columns: 24px minmax(0, 1fr);
  gap: 12px;
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--color-danger) 28%, var(--color-border));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-danger) 6%, var(--color-surface));
}

.gate-row.passed {
  border-color: color-mix(in srgb, var(--color-success) 30%, var(--color-border));
  background: color-mix(in srgb, var(--color-success) 6%, var(--color-surface));
}

.gate-icon {
  width: 20px;
  height: 20px;
}

.pass {
  color: var(--color-success);
}

.fail {
  color: var(--color-danger);
}

.gate-row strong {
  display: block;
  margin-bottom: 4px;
}

.gate-row p,
.empty {
  color: var(--color-text-muted);
  line-height: 1.45;
}

.action {
  margin-top: 4px;
  color: var(--color-text);
  font-weight: 600;
}

.status-pass {
  color: var(--color-success);
}

.status-fail {
  color: var(--color-danger);
}
</style>
