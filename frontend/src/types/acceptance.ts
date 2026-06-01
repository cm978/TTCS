import type { TaskStatus, TaskType } from "./task";

export type AcceptanceSubmissionStatus = "SUBMITTED" | "APPROVED" | "REJECTED" | "NEEDS_EVIDENCE";
export type AcceptanceReviewResult = "APPROVED" | "REJECTED" | "NEEDS_EVIDENCE";
export type AcceptanceEvidenceType = "SUBTASK" | "WORK_LOG" | "DOCUMENT" | "ATTACHMENT" | "COMMIT" | "PR" | "CODE_REVIEW";
export type CodeEvidenceType = "COMMIT" | "PR" | "CODE_REVIEW";

export interface AcceptanceGateCheck {
  code: string;
  label: string;
  passed: boolean;
  message: string;
  action: string | null;
  evidence: Record<string, unknown>[];
}

export interface AcceptanceGateResult {
  task_id: number;
  task_type: TaskType;
  can_submit: boolean;
  checks: AcceptanceGateCheck[];
}

export interface TaskAttachment {
  id: number;
  project_id: number;
  task_id: number;
  uploaded_by_id: number;
  filename: string;
  content_type: string | null;
  size_bytes: number;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CodeEvidence {
  id: number;
  project_id: number;
  task_id: number;
  created_by_id: number;
  evidence_type: CodeEvidenceType;
  identifier: string;
  title: string;
  reference_url: string | null;
  status: string | null;
  unresolved_comment_count: number | null;
  metadata: Record<string, unknown>;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AcceptanceEvidence {
  id: number;
  submission_id: number;
  task_id: number;
  source_type: AcceptanceEvidenceType;
  source_id: number | null;
  title: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface AcceptanceReview {
  id: number;
  submission_id: number;
  task_id: number;
  reviewer_id: number;
  result: AcceptanceReviewResult;
  comment: string | null;
  created_at: string;
}

export interface AcceptanceSubmission {
  id: number;
  task_id: number;
  submitted_by_id: number;
  summary: string;
  status: AcceptanceSubmissionStatus;
  gate_snapshot: AcceptanceGateResult;
  submitted_at: string;
  created_at: string;
  updated_at: string;
  evidence: AcceptanceEvidence[];
  reviews: AcceptanceReview[];
}

export interface AcceptanceSubmissionResponse extends AcceptanceSubmission {
  task_status: TaskStatus;
}

export interface AcceptanceReviewResponse extends AcceptanceReview {
  task_status: TaskStatus;
}

export interface AcceptanceTimelineResponse {
  task_id: number;
  submissions: AcceptanceSubmission[];
}

export interface AcceptanceEvidenceSelection {
  source_type: AcceptanceEvidenceType;
  source_id: number | null;
}

export interface CodeEvidenceCreatePayload {
  evidence_type: CodeEvidenceType;
  identifier: string;
  title: string;
  reference_url?: string | null;
  status?: string | null;
  unresolved_comment_count?: number | null;
  metadata?: Record<string, unknown>;
}

export interface AcceptanceSubmitPayload {
  summary: string;
  evidence: AcceptanceEvidenceSelection[];
}

export interface AcceptanceReviewPayload {
  result: AcceptanceReviewResult;
  comment?: string | null;
}
