import { apiClient } from "./client";
import type {
  AcceptanceEvidence,
  AcceptanceGateResult,
  AcceptanceReviewPayload,
  AcceptanceReviewResponse,
  AcceptanceSubmission,
  AcceptanceSubmissionResponse,
  AcceptanceSubmitPayload,
  CodeEvidence,
  CodeEvidenceCreatePayload,
  TaskAttachment
} from "../types/acceptance";

export async function getAcceptanceGate(
  taskId: number,
  params: { summary?: string; attachmentIds?: number[]; codeEvidenceIds?: number[] } = {}
): Promise<AcceptanceGateResult> {
  const { data } = await apiClient.get<AcceptanceGateResult>(`/tasks/${taskId}/acceptance-gate`, {
    params: {
      summary: params.summary,
      attachment_ids: params.attachmentIds?.join(","),
      code_evidence_ids: params.codeEvidenceIds?.join(",")
    }
  });
  return data;
}

export async function submitAcceptance(taskId: number, payload: AcceptanceSubmitPayload): Promise<AcceptanceSubmissionResponse> {
  const { data } = await apiClient.post<AcceptanceSubmissionResponse>(`/tasks/${taskId}/acceptance-submissions`, payload);
  return data;
}

export async function listAcceptanceSubmissions(taskId: number): Promise<AcceptanceSubmission[]> {
  const { data } = await apiClient.get<AcceptanceSubmission[]>(`/tasks/${taskId}/acceptance-submissions`);
  return data;
}

export async function listAcceptanceEvidence(taskId: number): Promise<AcceptanceEvidence[]> {
  const { data } = await apiClient.get<AcceptanceEvidence[]>(`/tasks/${taskId}/acceptance-evidence`);
  return data;
}

export async function reviewAcceptance(taskId: number, payload: AcceptanceReviewPayload): Promise<AcceptanceReviewResponse> {
  const { data } = await apiClient.post<AcceptanceReviewResponse>(`/tasks/${taskId}/acceptance-reviews`, payload);
  return data;
}

export async function uploadTaskAttachment(taskId: number, file: File): Promise<TaskAttachment> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await apiClient.post<TaskAttachment>(`/tasks/${taskId}/attachments`, form, {
    headers: { "Content-Type": "multipart/form-data" }
  });
  return data;
}

export async function listTaskAttachments(taskId: number): Promise<TaskAttachment[]> {
  const { data } = await apiClient.get<TaskAttachment[]>(`/tasks/${taskId}/attachments`);
  return data;
}

export async function downloadTaskAttachment(taskId: number, attachmentId: number): Promise<Blob> {
  const { data } = await apiClient.get<Blob>(`/tasks/${taskId}/attachments/${attachmentId}/download`, {
    responseType: "blob"
  });
  return data;
}

export async function deleteTaskAttachment(taskId: number, attachmentId: number): Promise<TaskAttachment> {
  const { data } = await apiClient.delete<TaskAttachment>(`/tasks/${taskId}/attachments/${attachmentId}`);
  return data;
}

export async function createCodeEvidence(taskId: number, payload: CodeEvidenceCreatePayload): Promise<CodeEvidence> {
  const { data } = await apiClient.post<CodeEvidence>(`/tasks/${taskId}/code-evidence`, payload);
  return data;
}

export async function listCodeEvidence(taskId: number): Promise<CodeEvidence[]> {
  const { data } = await apiClient.get<CodeEvidence[]>(`/tasks/${taskId}/code-evidence`);
  return data;
}

export async function deleteCodeEvidence(taskId: number, evidenceId: number): Promise<CodeEvidence> {
  const { data } = await apiClient.delete<CodeEvidence>(`/tasks/${taskId}/code-evidence/${evidenceId}`);
  return data;
}
