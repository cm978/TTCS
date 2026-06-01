import { defineStore } from "pinia";

import {
  createCodeEvidence,
  deleteCodeEvidence,
  deleteTaskAttachment,
  getAcceptanceGate,
  listAcceptanceEvidence,
  listAcceptanceSubmissions,
  listCodeEvidence,
  listTaskAttachments,
  reviewAcceptance,
  submitAcceptance,
  uploadTaskAttachment
} from "../api/acceptance";
import type {
  AcceptanceEvidence,
  AcceptanceGateResult,
  AcceptanceReviewPayload,
  AcceptanceSubmission,
  AcceptanceSubmitPayload,
  CodeEvidence,
  CodeEvidenceCreatePayload,
  TaskAttachment
} from "../types/acceptance";

interface AcceptanceState {
  gatesByTask: Record<number, AcceptanceGateResult | null>;
  attachmentsByTask: Record<number, TaskAttachment[]>;
  codeEvidenceByTask: Record<number, CodeEvidence[]>;
  submissionsByTask: Record<number, AcceptanceSubmission[]>;
  snapshotsByTask: Record<number, AcceptanceEvidence[]>;
  loading: boolean;
  saving: boolean;
  error: string | null;
}

function acceptanceError(fallback: string): string {
  return fallback;
}

export const useAcceptanceStore = defineStore("acceptance", {
  state: (): AcceptanceState => ({
    gatesByTask: {},
    attachmentsByTask: {},
    codeEvidenceByTask: {},
    submissionsByTask: {},
    snapshotsByTask: {},
    loading: false,
    saving: false,
    error: null
  }),
  actions: {
    async loadWorkspace(taskId: number, summary = "", attachmentIds: number[] = [], codeEvidenceIds: number[] = []) {
      this.loading = true;
      this.error = null;
      try {
        const [gate, attachments, codeEvidence, submissions, snapshots] = await Promise.all([
          getAcceptanceGate(taskId, { summary, attachmentIds, codeEvidenceIds }),
          listTaskAttachments(taskId),
          listCodeEvidence(taskId),
          listAcceptanceSubmissions(taskId),
          listAcceptanceEvidence(taskId)
        ]);
        this.gatesByTask[taskId] = gate;
        this.attachmentsByTask[taskId] = attachments;
        this.codeEvidenceByTask[taskId] = codeEvidence;
        this.submissionsByTask[taskId] = submissions;
        this.snapshotsByTask[taskId] = snapshots;
        return gate;
      } catch {
        this.error = acceptanceError("验收信息加载失败，请稍后重试。");
        throw new Error(this.error);
      } finally {
        this.loading = false;
      }
    },
    async refreshGate(taskId: number, summary = "", attachmentIds: number[] = [], codeEvidenceIds: number[] = []) {
      const gate = await getAcceptanceGate(taskId, { summary, attachmentIds, codeEvidenceIds });
      this.gatesByTask[taskId] = gate;
      return gate;
    },
    async uploadAttachment(taskId: number, file: File) {
      this.saving = true;
      try {
        const attachment = await uploadTaskAttachment(taskId, file);
        this.attachmentsByTask[taskId] = [attachment, ...(this.attachmentsByTask[taskId] ?? [])];
        return attachment;
      } finally {
        this.saving = false;
      }
    },
    async deleteAttachment(taskId: number, attachmentId: number) {
      await deleteTaskAttachment(taskId, attachmentId);
      this.attachmentsByTask[taskId] = (this.attachmentsByTask[taskId] ?? []).filter((item) => item.id !== attachmentId);
    },
    async createCodeEvidence(taskId: number, payload: CodeEvidenceCreatePayload) {
      const evidence = await createCodeEvidence(taskId, payload);
      this.codeEvidenceByTask[taskId] = [evidence, ...(this.codeEvidenceByTask[taskId] ?? [])];
      return evidence;
    },
    async deleteCodeEvidence(taskId: number, evidenceId: number) {
      await deleteCodeEvidence(taskId, evidenceId);
      this.codeEvidenceByTask[taskId] = (this.codeEvidenceByTask[taskId] ?? []).filter((item) => item.id !== evidenceId);
    },
    async submit(taskId: number, payload: AcceptanceSubmitPayload) {
      this.saving = true;
      this.error = null;
      try {
        const response = await submitAcceptance(taskId, payload);
        this.submissionsByTask[taskId] = await listAcceptanceSubmissions(taskId);
        this.snapshotsByTask[taskId] = await listAcceptanceEvidence(taskId);
        return response;
      } catch {
        this.error = acceptanceError("提交验收失败，请检查门禁项后重试。");
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    },
    async review(taskId: number, payload: AcceptanceReviewPayload) {
      this.saving = true;
      this.error = null;
      try {
        const response = await reviewAcceptance(taskId, payload);
        this.submissionsByTask[taskId] = await listAcceptanceSubmissions(taskId);
        return response;
      } catch {
        this.error = acceptanceError("验收 Review 失败，请检查权限和状态后重试。");
        throw new Error(this.error);
      } finally {
        this.saving = false;
      }
    }
  }
});
