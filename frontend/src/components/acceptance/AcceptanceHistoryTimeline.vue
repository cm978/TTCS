<template>
  <section class="acceptance-section">
    <header class="section-heading">
      <div>
        <p class="eyebrow">验收历史</p>
        <h2>验收历史</h2>
      </div>
    </header>
    <p v-if="submissions.length === 0" class="empty">暂无验收记录</p>
    <article v-for="submission in submissions" :key="submission.id" class="timeline-item">
      <div class="marker" aria-hidden="true" />
      <div class="timeline-body">
        <header>
          <strong>{{ statusLabel(submission.status) }}</strong>
          <span>{{ submission.submitted_at }}</span>
        </header>
        <p>提交人 #{{ submission.submitted_by_id }}：{{ submission.summary }}</p>
        <p>门禁快照：{{ passedCount(submission) }}/{{ submission.gate_snapshot.checks.length }} 通过</p>
        <ul>
          <li v-for="check in submission.gate_snapshot.checks" :key="check.code">
            {{ check.passed ? "通过" : "未通过" }} · {{ check.label }} · {{ check.message }}
          </li>
        </ul>
        <p v-if="submission.evidence.length">证据快照：{{ submission.evidence.map((item) => item.title).join("、") }}</p>
        <p v-else>证据快照：无</p>
        <div v-for="review in submission.reviews" :key="review.id" class="review-row">
          <strong>{{ reviewLabel(review.result) }}</strong>
          <span>Reviewer #{{ review.reviewer_id }}</span>
          <p v-if="review.comment">{{ review.comment }}</p>
        </div>
      </div>
    </article>
  </section>
</template>

<script setup lang="ts">
import type { AcceptanceReviewResult, AcceptanceSubmission, AcceptanceSubmissionStatus } from "../../types/acceptance";

defineProps<{ submissions: AcceptanceSubmission[] }>();

function statusLabel(status: AcceptanceSubmissionStatus) {
  return {
    SUBMITTED: "已提交验收",
    APPROVED: "验收通过",
    REJECTED: "打回修改",
    NEEDS_EVIDENCE: "需补证据"
  }[status];
}

function reviewLabel(result: AcceptanceReviewResult) {
  return {
    APPROVED: "确认通过",
    REJECTED: "确认打回",
    NEEDS_EVIDENCE: "提交补证要求"
  }[result];
}

function passedCount(submission: AcceptanceSubmission) {
  return submission.gate_snapshot.checks.filter((check) => check.passed).length;
}
</script>

<style scoped>
.acceptance-section {
  display: grid;
  gap: 16px;
}

.section-heading {
  display: flex;
  justify-content: space-between;
}

.eyebrow,
h2,
p,
ul {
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

.empty {
  color: var(--color-text-muted);
}

.timeline-item {
  display: grid;
  grid-template-columns: 18px minmax(0, 1fr);
  gap: 12px;
}

.marker {
  width: 12px;
  height: 12px;
  margin-top: 8px;
  border-radius: 50%;
  background: var(--color-review);
}

.timeline-body {
  display: grid;
  gap: 8px;
  padding: 14px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface-raised);
}

.timeline-body header,
.review-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.timeline-body span,
.timeline-body p,
.timeline-body li {
  color: var(--color-text-muted);
  line-height: 1.45;
}

ul {
  padding-left: 18px;
}
</style>
