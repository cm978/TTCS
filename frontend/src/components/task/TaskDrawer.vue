<template>
  <a-drawer :open="open" width="640" @close="emit('update:open', false)">
    <template #title>
      <span class="drawer-title">{{ task?.title || "任务详情" }}</span>
    </template>
    <a-skeleton v-if="loading" active :paragraph="{ rows: 8 }" />
    <a-alert v-else-if="error" type="error" show-icon>
      <template #message>{{ error }}</template>
    </a-alert>
    <div v-else-if="task" class="task-drawer">
      <div class="chip-row">
        <a-tag>{{ statusLabel(task.status) }}</a-tag>
        <a-tag>{{ typeLabel(task.task_type) }}</a-tag>
        <a-tag v-if="task.is_blocked" color="warning">阻塞中</a-tag>
      </div>
      <section class="acceptance-hint">
        <strong>{{ acceptanceHint }}</strong>
        <a-button @click="goDetail">打开验收详情</a-button>
      </section>

      <div class="task-form">
        <a-alert v-if="actionMessage" :type="actionMessage.type" show-icon class="drawer-alert">
          <template #message>{{ actionMessage.text }}</template>
        </a-alert>
        <a-alert v-if="!canEditBasics" type="info" show-icon class="drawer-alert">
          <template #message>只有任务负责人或项目经理可以保存任务基础信息。</template>
        </a-alert>
        <a-form-item label="任务标题" required>
          <a-input v-model:value="basicForm.title" :disabled="!canEditBasics" />
        </a-form-item>
        <a-form-item label="任务描述">
          <a-textarea v-model:value="basicForm.description" :rows="3" :disabled="!canEditBasics" />
        </a-form-item>
        <a-form-item label="负责人" required>
          <a-select v-model:value="basicForm.owner_id" placeholder="选择任务负责人" :disabled="!canEditBasics">
            <a-select-option v-for="member in projectMembers" :key="member.user.id" :value="member.user.id">
              {{ member.user.display_name || member.user.email }}
            </a-select-option>
          </a-select>
        </a-form-item>
        <section v-if="isOwnerChanging" class="handoff-panel" aria-label="负责人交接设置">
          <strong>负责人交接</strong>
          <p class="helper">默认不保留原负责人为参与者。保存后，原负责人将不再显示在参与者里。</p>
          <label class="handoff-toggle">
            <input v-model="keepPreviousOwnerAsParticipant" class="handoff-checkbox" type="checkbox" />
            <span>保留原负责人为参与者</span>
          </label>
        </section>
        <div class="form-grid">
          <a-form-item label="任务类型">
            <a-select v-model:value="basicForm.task_type" :disabled="!canEditBasics">
              <a-select-option value="GENERAL">普通</a-select-option>
              <a-select-option value="DOCUMENT">文档</a-select-option>
              <a-select-option value="CODE">代码</a-select-option>
            </a-select>
          </a-form-item>
          <a-form-item label="优先级">
            <a-select v-model:value="basicForm.priority" :disabled="!canEditBasics">
              <a-select-option value="URGENT">紧急</a-select-option>
              <a-select-option value="HIGH">高</a-select-option>
              <a-select-option value="MEDIUM">中</a-select-option>
              <a-select-option value="LOW">低</a-select-option>
            </a-select>
          </a-form-item>
        </div>
        <div class="form-grid">
          <label class="field">
            <span>开始日期</span>
            <input v-model="basicForm.start_date" class="native-input" type="date" :disabled="!canEditBasics" />
          </label>
          <label class="field">
            <span>截止日期</span>
            <input v-model="basicForm.due_date" class="native-input" type="date" :disabled="!canEditBasics" />
          </label>
        </div>
        <p class="helper">每个任务最多 5 名参与者，Owner 会自动计入。</p>
        <a-button type="primary" :loading="saving" :disabled="!canEditBasics || basicForm.title.trim().length < 2 || !basicForm.owner_id" @click="handleSaveBasics">保存任务</a-button>
      </div>

      <section class="drawer-section">
        <h3>任务流转</h3>
        <p class="helper">这里只提供 Phase 3 执行态流转；待验收和完成由后续验收流程处理。</p>
        <div class="action-row">
          <a-button
            v-for="action in phase3StatusActions"
            :key="action.status"
            type="primary"
            :loading="saving"
            @click="emit('change-status', action.status, action.columnId)"
          >
            {{ action.label }}
          </a-button>
          <span v-if="phase3StatusActions.length === 0" class="helper">当前状态暂无可执行流转。</span>
        </div>
      </section>

      <SubtaskChecklist
        :subtasks="task.subtasks"
        :updating-id="updatingSubtaskId"
        @add="emit('add-subtask', $event)"
        @toggle="handleToggleSubtask"
      />

      <section class="drawer-section">
        <header class="section-header">
          <div>
            <h3>工作日志</h3>
            <p class="helper">手动记录工作内容，可选填写代码引用。</p>
          </div>
          <a-button @click="workLogOpen = !workLogOpen">{{ workLogOpen ? "收起表单" : "记录工作日志" }}</a-button>
        </header>
        <WorkLogForm v-if="workLogOpen" :saving="saving" mode="log" @submit="handleWorkLogSubmit" />
      </section>

      <section class="drawer-section">
        <header class="section-header">
          <div>
            <h3>阻塞</h3>
            <p class="helper">无法推进时，单独标记阻塞并说明原因。</p>
          </div>
          <a-button @click="blockerOpen = !blockerOpen">{{ blockerOpen ? "收起表单" : "标记阻塞" }}</a-button>
        </header>
        <WorkLogForm v-if="blockerOpen" :saving="saving" mode="blocker" @submit="handleBlockerSubmit" />
      </section>

      <section v-if="unresolvedBlockers.length" class="drawer-section">
        <h3>解除阻塞</h3>
        <p class="helper">存在未解除阻塞时，任务后续不能提交验收。</p>
        <article v-for="log in unresolvedBlockers" :key="log.id" class="blocker-row">
          <strong>{{ log.blocked_reason }}</strong>
          <a-textarea v-model:value="resolutionNotes[log.id]" :rows="2" placeholder="处理说明，至少 10 个字符" />
          <a-button :disabled="(resolutionNotes[log.id] || '').trim().length < 10" @click="emit('resolve-blocker', log.id, resolutionNotes[log.id])">
            解除阻塞
          </a-button>
        </article>
      </section>

      <section v-if="isProjectManager" class="drawer-section danger-zone">
        <h3>危险操作</h3>
        <p class="helper">取消任务会执行软删除，历史日志和阻塞记录不会被物理删除。</p>
        <a-button danger :loading="saving" @click="emit('delete-task')">取消任务</a-button>
      </section>

      <a-button block @click="goDetail">打开完整详情</a-button>
    </div>
  </a-drawer>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";

import type { BoardColumn } from "../../types/project";
import type { ProjectMember } from "../../types/project";
import type { Subtask, TaskDetail, TaskPriority, TaskStatus, TaskType, WorkLog, WorkLogCreatePayload } from "../../types/task";
import SubtaskChecklist from "./SubtaskChecklist.vue";
import WorkLogForm from "./WorkLogForm.vue";

const props = defineProps<{
  open: boolean;
  task: TaskDetail | null;
  loading: boolean;
  saving: boolean;
  error: string | null;
  projectMembers: ProjectMember[];
  boardColumns: BoardColumn[];
  isProjectManager: boolean;
  currentUserId: number | null;
}>();
const emit = defineEmits<{
  "update:open": [value: boolean];
  "save-basics": [
    payload: {
      title: string;
      description: string | null;
      task_type: TaskType;
      priority: TaskPriority;
      owner_id: number;
      keep_previous_owner_as_participant: boolean;
      start_date?: string | null;
      due_date: string | null;
    }
  ];
  "change-status": [status: TaskStatus, columnId: number | null];
  "add-subtask": [title: string];
  "toggle-subtask": [subtask: Subtask, isCompleted: boolean];
  "create-work-log": [payload: WorkLogCreatePayload];
  "resolve-blocker": [logId: number, note: string];
  "delete-task": [];
}>();
const router = useRouter();
const basicForm = reactive({
  title: "",
  description: "",
  owner_id: null as number | null,
  task_type: "GENERAL" as TaskType,
  priority: "MEDIUM" as TaskPriority,
  start_date: "",
  due_date: ""
});
const resolutionNotes = reactive<Record<number, string>>({});
const workLogOpen = ref(false);
const blockerOpen = ref(false);
const updatingSubtaskId = ref<number | null>(null);
const keepPreviousOwnerAsParticipant = ref(false);
const actionMessage = ref<{ type: "success" | "error"; text: string } | null>(null);
const unresolvedBlockers = computed<WorkLog[]>(() =>
  (props.task?.work_logs ?? []).filter((log) => log.is_blocked && !log.resolved_at && !log.deleted_at)
);
const acceptanceHint = computed(() => {
  if (!props.task) return "待补证据";
  if (props.task.is_blocked) return "存在未解除阻塞";
  if (props.task.status === "IN_REVIEW") return "待 Owner/项目经理验收";
  if (props.task.status === "IN_PROGRESS" || props.task.status === "REJECTED") return "可提交验收";
  return "待补证据";
});
const inProgressColumn = computed(() => props.boardColumns.find((column) => column.status === "IN_PROGRESS"));
const phase3StatusActions = computed(() => {
  if (!props.task || !inProgressColumn.value) {
    return [];
  }
  if (props.task.status === "TODO") {
    return [{ label: "开始任务", status: "IN_PROGRESS" as TaskStatus, columnId: inProgressColumn.value.id }];
  }
  if (props.task.status === "REJECTED") {
    return [{ label: "重新处理", status: "IN_PROGRESS" as TaskStatus, columnId: inProgressColumn.value.id }];
  }
  return [];
});
const canEditBasics = computed(() => Boolean(props.task && (props.isProjectManager || props.task.owner_id === props.currentUserId)));
const isOwnerChanging = computed(() => Boolean(props.task && basicForm.owner_id !== null && basicForm.owner_id !== props.task.owner_id));

watch(
  () => props.task,
  (task) => {
    if (!task) {
      return;
    }
    basicForm.title = task.title;
    basicForm.description = task.description ?? "";
    basicForm.owner_id = task.owner_id;
    basicForm.task_type = task.task_type;
    basicForm.priority = task.priority;
    basicForm.start_date = "";
    basicForm.due_date = task.due_date ?? "";
    keepPreviousOwnerAsParticipant.value = false;
    actionMessage.value = null;
  },
  { immediate: true }
);

function handleSaveBasics() {
  if (!canEditBasics.value) {
    setMessage("error", "只有任务负责人或项目经理可以保存任务基础信息。");
    return;
  }
  if (!basicForm.owner_id) {
    setMessage("error", "请选择任务负责人。");
    return;
  }
  emit("save-basics", {
    ...basicForm,
    owner_id: basicForm.owner_id,
    keep_previous_owner_as_participant: isOwnerChanging.value ? keepPreviousOwnerAsParticipant.value : true,
    description: basicForm.description || null,
    start_date: basicForm.start_date || null,
    due_date: basicForm.due_date || null
  });
}

function handleToggleSubtask(subtask: Subtask, isCompleted: boolean) {
  updatingSubtaskId.value = subtask.id;
  emit("toggle-subtask", subtask, isCompleted);
}

function handleWorkLogSubmit(payload: WorkLogCreatePayload) {
  emit("create-work-log", payload);
  workLogOpen.value = false;
}

function handleBlockerSubmit(payload: WorkLogCreatePayload) {
  emit("create-work-log", { ...payload, is_blocked: true });
  blockerOpen.value = false;
}

function setMessage(type: "success" | "error", text: string) {
  actionMessage.value = { type, text };
  updatingSubtaskId.value = null;
}

defineExpose({ setMessage });

function goDetail() {
  if (props.task) {
    void router.push({ name: "task-detail", params: { taskId: props.task.id } });
  }
}

function statusLabel(status: TaskStatus) {
  return { TODO: "待办", IN_PROGRESS: "进行中", IN_REVIEW: "待验收", REJECTED: "打回修改", DONE: "已完成", CLOSED: "已关闭", DELETED: "已删除" }[status];
}

function typeLabel(type: TaskType) {
  return { GENERAL: "普通", DOCUMENT: "文档", CODE: "代码" }[type];
}
</script>

<style scoped>
.task-drawer,
.task-form,
.drawer-section,
.blocker-row {
  display: grid;
  gap: 16px;
}

.drawer-title {
  font-weight: 700;
}

.chip-row,
.form-grid,
.action-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.form-grid > * {
  flex: 1 1 180px;
}

.helper {
  margin: 0;
  color: var(--color-text-muted);
  font-size: 14px;
}

.section-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.section-header h3 {
  margin: 0 0 4px;
}

.drawer-alert {
  margin-bottom: 8px;
}

.handoff-panel {
  display: grid;
  gap: 8px;
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--color-warning) 35%, var(--color-border));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-warning) 8%, var(--color-surface));
}

.handoff-panel strong {
  color: var(--color-text);
}

.handoff-toggle {
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--color-text);
  font-weight: 650;
  cursor: pointer;
}

.handoff-checkbox {
  width: 18px;
  height: 18px;
  accent-color: var(--color-primary);
  cursor: pointer;
}

.field {
  display: grid;
  gap: 8px;
  color: var(--color-text);
  font-weight: 600;
}

.native-input {
  min-height: 40px;
  padding: 6px 11px;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
}

.native-input:focus {
  border-color: var(--color-primary);
  outline: 2px solid color-mix(in srgb, var(--color-primary) 18%, transparent);
}

.native-input:disabled {
  cursor: not-allowed;
  background: color-mix(in srgb, var(--color-surface-muted, var(--color-surface)) 70%, var(--color-surface));
  color: var(--color-text-muted);
}

.blocker-row {
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--color-warning) 35%, var(--color-border));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-warning) 8%, var(--color-surface));
}

.danger-zone {
  padding: 12px;
  border: 1px solid color-mix(in srgb, var(--color-danger) 35%, var(--color-border));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-danger) 6%, var(--color-surface));
}

.acceptance-hint {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 52px;
  padding: 10px 12px;
  border: 1px solid color-mix(in srgb, var(--color-review) 30%, var(--color-border));
  border-radius: var(--radius-md);
  background: color-mix(in srgb, var(--color-review) 7%, var(--color-surface));
}

.acceptance-hint strong {
  color: var(--color-text);
}
</style>
