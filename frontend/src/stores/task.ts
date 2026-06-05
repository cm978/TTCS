import { defineStore } from "pinia";
import { isAxiosError } from "axios";

import {
  addTaskParticipant,
  createProjectTask,
  createSubtask,
  createWorkLog as createWorkLogApi,
  deleteTask as deleteTaskApi,
  getTaskDetail,
  listProjectTasks,
  removeTaskParticipant,
  resolveBlocker as resolveBlockerApi,
  updateSubtask,
  updateTask as updateTaskApi,
  updateTaskStatus
} from "../api/tasks";
import type {
  BlockerResolvePayload,
  Subtask,
  TaskBoardCard,
  TaskCreatePayload,
  TaskDetail,
  TaskStatus,
  TaskStatusUpdatePayload,
  TaskUpdatePayload,
  WorkLogCreatePayload
} from "../types/task";

interface TaskState {
  tasksByProject: Record<number, TaskBoardCard[]>;
  activeTask: TaskDetail | null;
  drawerTaskId: number | null;
  loading: boolean;
  saving: boolean;
  error: string | null;
}

function taskError(fallback: string, error?: unknown): string {
  if (!isAxiosError(error)) {
    return fallback;
  }
  const detail = error.response?.data?.detail;
  const message = Array.isArray(detail)
    ? detail.map((item) => item?.msg).filter(Boolean).join("；")
    : typeof detail === "string"
      ? detail
      : "";
  if (message.includes("Task Owner or project manager required")) {
    return "只有任务负责人或项目经理可以保存任务基础信息。";
  }
  if (message.includes("Task participants cannot exceed 5 including Owner")) {
    return "任务最多 5 名参与者，切换负责人前请先移除一名参与者。";
  }
  if (message.includes("Project manager required")) {
    return "只有项目经理可以执行此操作。";
  }
  if (message.trim().length > 0) {
    return message;
  }
  return fallback;
}

export const useTaskStore = defineStore("task", {
  state: (): TaskState => ({
    tasksByProject: {},
    activeTask: null,
    drawerTaskId: null,
    loading: false,
    saving: false,
    error: null
  }),
  getters: {
    tasksForProject:
      (state) =>
      (projectId: number): TaskBoardCard[] =>
        state.tasksByProject[projectId] ?? [],
    tasksByStatus:
      (state) =>
      (projectId: number, status: TaskStatus): TaskBoardCard[] =>
        (state.tasksByProject[projectId] ?? []).filter((task) => task.status === status)
  },
  actions: {
    openDrawer(taskId: number) {
      this.drawerTaskId = taskId;
    },
    closeDrawer() {
      this.drawerTaskId = null;
    },
    async loadProjectTasks(projectId: number) {
      this.loading = true;
      this.error = null;
      try {
        const tasks = await listProjectTasks(projectId);
        this.tasksByProject[projectId] = tasks;
        return tasks;
      } catch (error) {
        this.error = taskError("项目任务加载失败，请稍后重试。", error);
        throw new Error(this.error);
      } finally {
        this.loading = false;
      }
    },
    async loadTaskDetail(taskId: number) {
      this.loading = true;
      this.error = null;
      try {
        this.activeTask = await getTaskDetail(taskId);
        return this.activeTask;
      } catch (error) {
        this.error = taskError("任务加载失败，请稍后重试。", error);
        throw new Error(this.error);
      } finally {
        this.loading = false;
      }
    },
    async createTask(projectId: number, payload: TaskCreatePayload) {
      this.saving = true;
      this.error = null;
      try {
        const task = await createProjectTask(projectId, payload);
        await this.loadProjectTasks(projectId);
        this.activeTask = task;
        return task;
      } catch (error) {
        this.error = taskError("任务创建失败，请检查字段后重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async updateTask(taskId: number, payload: TaskUpdatePayload) {
      this.saving = true;
      this.error = null;
      try {
        const task = await updateTaskApi(taskId, payload);
        this.activeTask = task;
        await this.loadProjectTasks(task.project_id);
        return task;
      } catch (error) {
        this.error = taskError("任务保存失败，请检查字段后重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async changeTaskStatus(taskId: number, payload: TaskStatusUpdatePayload) {
      this.saving = true;
      this.error = null;
      try {
        const task = await updateTaskStatus(taskId, payload);
        this.activeTask = task;
        await this.loadProjectTasks(task.project_id);
        return task;
      } catch (error) {
        this.error = taskError("任务状态更新失败，请按合法流程重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async deleteTask(taskId: number) {
      this.saving = true;
      this.error = null;
      try {
        const projectId = this.activeTask?.project_id;
        await deleteTaskApi(taskId);
        this.activeTask = null;
        this.drawerTaskId = null;
        if (projectId) {
          await this.loadProjectTasks(projectId);
        }
      } catch (error) {
        this.error = taskError("任务取消失败，请确认权限后重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async addParticipant(taskId: number, userId: number) {
      await addTaskParticipant(taskId, userId);
      return this.loadTaskDetail(taskId);
    },
    async removeParticipant(taskId: number, userId: number) {
      this.error = null;
      try {
        const participant = await removeTaskParticipant(taskId, userId);
        const task = await this.loadTaskDetail(taskId);
        await this.loadProjectTasks(task.project_id);
        return participant;
      } catch (error) {
        this.error = taskError("参与者移除失败，请确认权限后重试。", error);
        throw new Error(this.error);
      }
    },
    async addSubtask(taskId: number, title: string): Promise<Subtask> {
      this.error = null;
      try {
        const subtask = await createSubtask(taskId, title);
        await this.loadTaskDetail(taskId);
        if (this.activeTask) {
          await this.loadProjectTasks(this.activeTask.project_id);
        }
        return subtask;
      } catch (error) {
        this.error = taskError("子任务添加失败，请稍后重试。", error);
        throw new Error(this.error);
      }
    },
    async toggleSubtask(taskId: number, subtask: Subtask, isCompleted: boolean) {
      this.error = null;
      try {
        const updated = await updateSubtask(taskId, subtask.id, { is_completed: isCompleted });
        await this.loadTaskDetail(taskId);
        if (this.activeTask) {
          await this.loadProjectTasks(this.activeTask.project_id);
        }
        return updated;
      } catch (error) {
        this.error = taskError("子任务状态更新失败，请稍后重试。", error);
        throw new Error(this.error);
      }
    },
    async createWorkLog(taskId: number, payload: WorkLogCreatePayload) {
      this.saving = true;
      this.error = null;
      try {
        const log = await createWorkLogApi(taskId, payload);
        const task = await this.loadTaskDetail(taskId);
        await this.loadProjectTasks(task.project_id);
        return log;
      } catch (error) {
        this.error = taskError("工作日志保存失败，请检查字段后重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async resolveBlocker(taskId: number, logId: number, payload: BlockerResolvePayload) {
      this.saving = true;
      this.error = null;
      try {
        const log = await resolveBlockerApi(taskId, logId, payload);
        const task = await this.loadTaskDetail(taskId);
        await this.loadProjectTasks(task.project_id);
        return log;
      } catch (error) {
        this.error = taskError("解除阻塞失败，请填写处理说明后重试。", error);
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    }
  }
});
