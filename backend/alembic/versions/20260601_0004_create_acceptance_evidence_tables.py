"""create acceptance evidence tables

Revision ID: 20260601_0004
Revises: 20260518_0003
Create Date: 2026-06-01
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260601_0004"
down_revision: Union[str, None] = "20260518_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "task_attachments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=500), nullable=False),
        sa.Column("content_type", sa.String(length=120), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index("ix_task_attachments_deleted_at", "task_attachments", ["deleted_at"])
    op.create_index("ix_task_attachments_id", "task_attachments", ["id"])
    op.create_index("ix_task_attachments_project_id", "task_attachments", ["project_id"])
    op.create_index("ix_task_attachments_task_id", "task_attachments", ["task_id"])
    op.create_index("ix_task_attachments_uploaded_by_id", "task_attachments", ["uploaded_by_id"])

    op.create_table(
        "code_evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("created_by_id", sa.Integer(), nullable=False),
        sa.Column("evidence_type", sa.String(length=32), nullable=False),
        sa.Column("identifier", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("reference_url", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=80), nullable=True),
        sa.Column("unresolved_comment_count", sa.Integer(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_code_evidence_created_by_id", "code_evidence", ["created_by_id"])
    op.create_index("ix_code_evidence_deleted_at", "code_evidence", ["deleted_at"])
    op.create_index("ix_code_evidence_evidence_type", "code_evidence", ["evidence_type"])
    op.create_index("ix_code_evidence_id", "code_evidence", ["id"])
    op.create_index("ix_code_evidence_project_id", "code_evidence", ["project_id"])
    op.create_index("ix_code_evidence_task_id", "code_evidence", ["task_id"])

    op.create_table(
        "acceptance_submissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("submitted_by_id", sa.Integer(), nullable=False),
        sa.Column("summary", sa.String(length=2000), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("gate_snapshot", sa.JSON(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["submitted_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_acceptance_submissions_id", "acceptance_submissions", ["id"])
    op.create_index("ix_acceptance_submissions_status", "acceptance_submissions", ["status"])
    op.create_index("ix_acceptance_submissions_submitted_by_id", "acceptance_submissions", ["submitted_by_id"])
    op.create_index("ix_acceptance_submissions_task_id", "acceptance_submissions", ["task_id"])

    op.create_table(
        "acceptance_evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["submission_id"], ["acceptance_submissions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_acceptance_evidence_id", "acceptance_evidence", ["id"])
    op.create_index("ix_acceptance_evidence_source_id", "acceptance_evidence", ["source_id"])
    op.create_index("ix_acceptance_evidence_source_type", "acceptance_evidence", ["source_type"])
    op.create_index("ix_acceptance_evidence_submission_id", "acceptance_evidence", ["submission_id"])
    op.create_index("ix_acceptance_evidence_task_id", "acceptance_evidence", ["task_id"])

    op.create_table(
        "acceptance_reviews",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("submission_id", sa.Integer(), nullable=False),
        sa.Column("task_id", sa.Integer(), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), nullable=False),
        sa.Column("result", sa.String(length=32), nullable=False),
        sa.Column("comment", sa.String(length=2000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["submission_id"], ["acceptance_submissions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_acceptance_reviews_id", "acceptance_reviews", ["id"])
    op.create_index("ix_acceptance_reviews_result", "acceptance_reviews", ["result"])
    op.create_index("ix_acceptance_reviews_reviewer_id", "acceptance_reviews", ["reviewer_id"])
    op.create_index("ix_acceptance_reviews_submission_id", "acceptance_reviews", ["submission_id"])
    op.create_index("ix_acceptance_reviews_task_id", "acceptance_reviews", ["task_id"])


def downgrade() -> None:
    op.drop_index("ix_acceptance_reviews_task_id", table_name="acceptance_reviews")
    op.drop_index("ix_acceptance_reviews_submission_id", table_name="acceptance_reviews")
    op.drop_index("ix_acceptance_reviews_reviewer_id", table_name="acceptance_reviews")
    op.drop_index("ix_acceptance_reviews_result", table_name="acceptance_reviews")
    op.drop_index("ix_acceptance_reviews_id", table_name="acceptance_reviews")
    op.drop_table("acceptance_reviews")
    op.drop_index("ix_acceptance_evidence_task_id", table_name="acceptance_evidence")
    op.drop_index("ix_acceptance_evidence_submission_id", table_name="acceptance_evidence")
    op.drop_index("ix_acceptance_evidence_source_type", table_name="acceptance_evidence")
    op.drop_index("ix_acceptance_evidence_source_id", table_name="acceptance_evidence")
    op.drop_index("ix_acceptance_evidence_id", table_name="acceptance_evidence")
    op.drop_table("acceptance_evidence")
    op.drop_index("ix_acceptance_submissions_task_id", table_name="acceptance_submissions")
    op.drop_index("ix_acceptance_submissions_submitted_by_id", table_name="acceptance_submissions")
    op.drop_index("ix_acceptance_submissions_status", table_name="acceptance_submissions")
    op.drop_index("ix_acceptance_submissions_id", table_name="acceptance_submissions")
    op.drop_table("acceptance_submissions")
    op.drop_index("ix_code_evidence_task_id", table_name="code_evidence")
    op.drop_index("ix_code_evidence_project_id", table_name="code_evidence")
    op.drop_index("ix_code_evidence_id", table_name="code_evidence")
    op.drop_index("ix_code_evidence_evidence_type", table_name="code_evidence")
    op.drop_index("ix_code_evidence_deleted_at", table_name="code_evidence")
    op.drop_index("ix_code_evidence_created_by_id", table_name="code_evidence")
    op.drop_table("code_evidence")
    op.drop_index("ix_task_attachments_uploaded_by_id", table_name="task_attachments")
    op.drop_index("ix_task_attachments_task_id", table_name="task_attachments")
    op.drop_index("ix_task_attachments_project_id", table_name="task_attachments")
    op.drop_index("ix_task_attachments_id", table_name="task_attachments")
    op.drop_index("ix_task_attachments_deleted_at", table_name="task_attachments")
    op.drop_table("task_attachments")
