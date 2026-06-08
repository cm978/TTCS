from __future__ import annotations

import math
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path("/Users/moon/TTCS")
TASK_DIR = ROOT / ".planning/quick/260603-nqf-8-13-word"
ART = TASK_DIR / "artifacts"
OUT = ROOT / "第13组-团队任务协作管理系统项目数据库设计.docx"

FONT_REGULAR = "/System/Library/Fonts/STHeiti Light.ttc"
FONT_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"


TABLES = [
    {
        "name": "users",
        "desc": "用户账号表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "用户主键，自增"),
            ("email", "VARCHAR", "255", "否", "UK", "登录邮箱，唯一"),
            ("hashed_password", "VARCHAR", "255", "否", "", "加密后的密码"),
            ("display_name", "VARCHAR", "100", "是", "", "用户显示名"),
            ("is_active", "BOOLEAN", "", "否", "", "账号是否启用"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "teams",
        "desc": "团队表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "团队主键"),
            ("name", "VARCHAR", "100", "否", "UK", "团队名称，唯一"),
            ("description", "VARCHAR", "500", "是", "", "团队描述"),
            ("created_by_id", "BIGINT", "", "否", "FK->users.id", "创建人"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "team_members",
        "desc": "团队成员关系表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "成员关系主键"),
            ("team_id", "BIGINT", "", "否", "FK->teams.id", "所属团队"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "成员用户"),
            ("role", "VARCHAR", "32", "否", "", "TEAM_ADMIN / TEAM_MEMBER"),
            ("created_at", "DATETIME", "", "否", "", "加入时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
        "constraints": "UNIQUE(team_id, user_id)",
    },
    {
        "name": "team_invitations",
        "desc": "团队邀请表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "邀请主键"),
            ("team_id", "BIGINT", "", "否", "FK->teams.id", "目标团队"),
            ("email", "VARCHAR", "255", "否", "", "被邀请邮箱"),
            ("role", "VARCHAR", "32", "否", "", "邀请角色"),
            ("status", "VARCHAR", "32", "否", "", "PENDING / ACCEPTED / EXPIRED / CANCELLED"),
            ("invited_by_id", "BIGINT", "", "否", "FK->users.id", "邀请人"),
            ("accepted_by_id", "BIGINT", "", "是", "FK->users.id", "接受邀请的用户"),
            ("expires_at", "DATETIME", "", "否", "", "过期时间"),
            ("accepted_at", "DATETIME", "", "是", "", "接受时间"),
            ("cancelled_at", "DATETIME", "", "是", "", "取消时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "projects",
        "desc": "项目表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "项目主键"),
            ("team_id", "BIGINT", "", "否", "FK->teams.id", "所属团队"),
            ("name", "VARCHAR", "100", "否", "", "项目名称"),
            ("description", "VARCHAR", "1000", "是", "", "项目描述"),
            ("start_date", "DATE", "", "是", "", "开始日期"),
            ("end_date", "DATE", "", "是", "", "结束日期"),
            ("created_by_id", "BIGINT", "", "否", "FK->users.id", "创建人"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "project_members",
        "desc": "项目成员关系表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "项目成员主键"),
            ("project_id", "BIGINT", "", "否", "FK->projects.id", "所属项目"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "成员用户"),
            ("role", "VARCHAR", "32", "否", "", "PROJECT_MANAGER / PROJECT_MEMBER"),
            ("created_at", "DATETIME", "", "否", "", "加入时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
        "constraints": "UNIQUE(project_id, user_id)",
    },
    {
        "name": "board_columns",
        "desc": "项目看板列表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "看板列主键"),
            ("project_id", "BIGINT", "", "否", "FK->projects.id", "所属项目"),
            ("name", "VARCHAR", "50", "否", "", "列名称"),
            ("status", "VARCHAR", "32", "否", "", "TODO / IN_PROGRESS / IN_REVIEW / REJECTED / DONE"),
            ("position", "INT", "", "否", "", "排序位置"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
        "constraints": "UNIQUE(project_id, status); UNIQUE(project_id, position)",
    },
    {
        "name": "tasks",
        "desc": "任务表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "任务主键"),
            ("project_id", "BIGINT", "", "否", "FK->projects.id", "所属项目"),
            ("column_id", "BIGINT", "", "否", "FK->board_columns.id", "当前看板列"),
            ("owner_id", "BIGINT", "", "否", "FK->users.id", "任务负责人"),
            ("title", "VARCHAR", "160", "否", "", "任务标题"),
            ("description", "VARCHAR", "2000", "是", "", "任务描述"),
            ("task_type", "VARCHAR", "32", "否", "", "GENERAL / DOCUMENT / CODE"),
            ("status", "VARCHAR", "32", "否", "", "任务状态"),
            ("priority", "VARCHAR", "32", "否", "", "URGENT / HIGH / MEDIUM / LOW"),
            ("due_date", "DATE", "", "是", "", "截止日期"),
            ("labels", "JSON", "", "否", "", "标签数组"),
            ("progress", "INT", "", "否", "", "完成进度 0-100"),
            ("is_blocked", "BOOLEAN", "", "否", "", "是否阻塞"),
            ("current_blocker_summary", "VARCHAR", "500", "是", "", "当前阻塞摘要"),
            ("acceptance_summary", "VARCHAR", "1000", "是", "", "验收摘要"),
            ("deleted_at", "DATETIME", "", "是", "", "软删除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "task_participants",
        "desc": "任务参与者表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "参与关系主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "任务"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "参与者"),
            ("role", "VARCHAR", "32", "否", "", "PARTICIPANT"),
            ("removed_at", "DATETIME", "", "是", "", "移除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
        "constraints": "UNIQUE(task_id, user_id)",
    },
    {
        "name": "subtasks",
        "desc": "子任务表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "子任务主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "所属任务"),
            ("title", "VARCHAR", "160", "否", "", "子任务标题"),
            ("is_completed", "BOOLEAN", "", "否", "", "是否完成"),
            ("completed_by_id", "BIGINT", "", "是", "FK->users.id", "完成人"),
            ("completed_at", "DATETIME", "", "是", "", "完成时间"),
            ("position", "INT", "", "否", "", "排序位置"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "task_dependencies",
        "desc": "任务依赖表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "依赖关系主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "当前任务"),
            ("depends_on_task_id", "BIGINT", "", "否", "FK->tasks.id", "依赖任务"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
        ],
        "constraints": "UNIQUE(task_id, depends_on_task_id); task_id <> depends_on_task_id",
    },
    {
        "name": "work_logs",
        "desc": "工作日志与阻塞记录表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "日志主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "所属任务"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "填写人"),
            ("work_date", "DATE", "", "否", "", "工作日期"),
            ("hours", "DECIMAL", "5,2", "否", "", "工时"),
            ("content", "VARCHAR", "2000", "否", "", "工作内容"),
            ("work_type", "VARCHAR", "50", "否", "", "工作类型"),
            ("is_blocked", "BOOLEAN", "", "否", "", "是否阻塞"),
            ("blocked_reason", "VARCHAR", "500", "是", "", "阻塞原因"),
            ("resolved_at", "DATETIME", "", "是", "", "解决时间"),
            ("resolved_by_id", "BIGINT", "", "是", "FK->users.id", "解决人"),
            ("resolution_note", "VARCHAR", "500", "是", "", "解决说明"),
            ("commit_hash", "VARCHAR", "120", "是", "", "提交哈希"),
            ("branch_name", "VARCHAR", "255", "是", "", "分支名称"),
            ("repository_url", "VARCHAR", "500", "是", "", "仓库地址"),
            ("git_synced", "BOOLEAN", "", "否", "", "是否同步 Git"),
            ("deleted_at", "DATETIME", "", "是", "", "软删除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "task_attachments",
        "desc": "任务附件表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "附件主键"),
            ("project_id", "BIGINT", "", "否", "FK->projects.id", "所属项目"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "所属任务"),
            ("uploaded_by_id", "BIGINT", "", "否", "FK->users.id", "上传人"),
            ("filename", "VARCHAR", "255", "否", "", "原文件名"),
            ("storage_key", "VARCHAR", "500", "否", "UK", "对象存储键"),
            ("content_type", "VARCHAR", "120", "是", "", "文件 MIME 类型"),
            ("size_bytes", "BIGINT", "", "否", "", "文件大小"),
            ("deleted_at", "DATETIME", "", "是", "", "软删除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "code_evidence",
        "desc": "代码证据表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "代码证据主键"),
            ("project_id", "BIGINT", "", "否", "FK->projects.id", "所属项目"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "关联任务"),
            ("created_by_id", "BIGINT", "", "否", "FK->users.id", "创建人"),
            ("evidence_type", "VARCHAR", "32", "否", "", "COMMIT / PR / CODE_REVIEW"),
            ("identifier", "VARCHAR", "120", "否", "", "提交号或评审编号"),
            ("title", "VARCHAR", "255", "否", "", "证据标题"),
            ("reference_url", "VARCHAR", "500", "是", "", "参考链接"),
            ("status", "VARCHAR", "80", "是", "", "评审状态"),
            ("unresolved_comment_count", "INT", "", "是", "", "未解决评论数"),
            ("metadata", "JSON", "", "否", "", "扩展元数据"),
            ("deleted_at", "DATETIME", "", "是", "", "软删除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "comments",
        "desc": "任务评论表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "评论主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "所属任务"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "评论人"),
            ("parent_id", "BIGINT", "", "是", "FK->comments.id", "父评论"),
            ("content", "VARCHAR", "2000", "否", "", "评论内容"),
            ("mention_user_ids", "JSON", "", "否", "", "@ 提醒用户 ID 列表"),
            ("deleted_at", "DATETIME", "", "是", "", "软删除时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "notifications",
        "desc": "通知表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "通知主键"),
            ("user_id", "BIGINT", "", "否", "FK->users.id", "接收人"),
            ("actor_id", "BIGINT", "", "是", "FK->users.id", "触发人"),
            ("type", "VARCHAR", "50", "否", "", "通知类型"),
            ("title", "VARCHAR", "160", "否", "", "通知标题"),
            ("content", "VARCHAR", "1000", "是", "", "通知内容"),
            ("target_type", "VARCHAR", "50", "是", "", "目标类型"),
            ("target_id", "BIGINT", "", "是", "", "目标 ID"),
            ("is_read", "BOOLEAN", "", "否", "", "是否已读"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("read_at", "DATETIME", "", "是", "", "阅读时间"),
        ],
    },
    {
        "name": "acceptance_submissions",
        "desc": "任务验收提交表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "提交主键"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "关联任务"),
            ("submitted_by_id", "BIGINT", "", "否", "FK->users.id", "提交人"),
            ("summary", "VARCHAR", "2000", "否", "", "提交说明"),
            ("status", "VARCHAR", "32", "否", "", "SUBMITTED / APPROVED / REJECTED / NEEDS_EVIDENCE"),
            ("gate_snapshot", "JSON", "", "否", "", "门禁检查快照"),
            ("submitted_at", "DATETIME", "", "否", "", "提交时间"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
            ("updated_at", "DATETIME", "", "否", "", "更新时间"),
        ],
    },
    {
        "name": "acceptance_evidence",
        "desc": "验收证据快照表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "证据主键"),
            ("submission_id", "BIGINT", "", "否", "FK->acceptance_submissions.id", "所属提交"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "关联任务"),
            ("source_type", "VARCHAR", "32", "否", "", "SUBTASK / WORK_LOG / DOCUMENT / ATTACHMENT / COMMIT / PR / CODE_REVIEW"),
            ("source_id", "BIGINT", "", "是", "", "源数据 ID"),
            ("title", "VARCHAR", "255", "否", "", "证据标题"),
            ("metadata", "JSON", "", "否", "", "证据快照元数据"),
            ("created_at", "DATETIME", "", "否", "", "创建时间"),
        ],
    },
    {
        "name": "acceptance_reviews",
        "desc": "验收评审表",
        "fields": [
            ("id", "BIGINT", "", "否", "PK", "评审主键"),
            ("submission_id", "BIGINT", "", "否", "FK->acceptance_submissions.id", "所属提交"),
            ("task_id", "BIGINT", "", "否", "FK->tasks.id", "关联任务"),
            ("reviewer_id", "BIGINT", "", "否", "FK->users.id", "评审人"),
            ("result", "VARCHAR", "32", "否", "", "APPROVED / REJECTED / NEEDS_EVIDENCE"),
            ("comment", "VARCHAR", "2000", "是", "", "评审意见"),
            ("created_at", "DATETIME", "", "否", "", "评审时间"),
        ],
    },
]

VIEWS = [
    ("v_project_progress", "projects、tasks、work_logs", "按项目统计任务总数、完成数、阻塞数、总工时和进度百分比，支撑项目报表。"),
    ("v_user_workbench", "users、project_members、tasks、work_logs、acceptance_submissions", "展示当前用户待办、进行中、待验收、被打回任务和近期工时。"),
    ("v_blocker_summary", "tasks、work_logs、users、projects", "汇总未解决阻塞任务、阻塞原因、负责人、阻塞时长。"),
    ("v_acceptance_queue", "tasks、acceptance_submissions、project_members", "展示 Owner 或项目经理可 Review 的待验收任务。"),
]

ENUMS = [
    ("team_role", "TEAM_ADMIN / TEAM_MEMBER", "团队成员角色"),
    ("project_role", "PROJECT_MANAGER / PROJECT_MEMBER", "项目成员角色"),
    ("board_status", "TODO / IN_PROGRESS / IN_REVIEW / REJECTED / DONE", "看板列状态"),
    ("task_status", "TODO / IN_PROGRESS / IN_REVIEW / REJECTED / DONE / CLOSED / DELETED", "任务状态"),
    ("task_type", "GENERAL / DOCUMENT / CODE", "任务类型"),
    ("task_priority", "URGENT / HIGH / MEDIUM / LOW", "任务优先级"),
    ("invitation_status", "PENDING / ACCEPTED / EXPIRED / CANCELLED", "团队邀请状态"),
    ("acceptance_result", "APPROVED / REJECTED / NEEDS_EVIDENCE", "验收 Review 结果"),
    ("evidence_type", "SUBTASK / WORK_LOG / DOCUMENT / ATTACHMENT / COMMIT / PR / CODE_REVIEW", "验收证据来源类型"),
]


def font(size: int, bold: bool = False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def text_center(draw, box, text, size=24, bold=False, fill=(15, 23, 42)):
    f = font(size, bold)
    lines = str(text).split("\n")
    heights = []
    widths = []
    for line in lines:
        b = draw.textbbox((0, 0), line, font=f)
        widths.append(b[2] - b[0])
        heights.append(b[3] - b[1])
    total_h = sum(heights) + (len(lines) - 1) * 8
    x1, y1, x2, y2 = box
    y = y1 + ((y2 - y1) - total_h) / 2
    for line, w, h in zip(lines, widths, heights):
        draw.text((x1 + ((x2 - x1) - w) / 2, y), line, font=f, fill=fill)
        y += h + 8


def box(draw, xy, title, body=None, fill=(239, 246, 255), outline=(71, 85, 105)):
    draw.rounded_rectangle(xy, radius=18, fill=fill, outline=outline, width=3)
    x1, y1, x2, y2 = xy
    if body:
        draw.rectangle((x1, y1, x2, y1 + 46), fill=(219, 234, 254), outline=outline, width=2)
        text_center(draw, (x1, y1, x2, y1 + 46), title, 22, True)
        text_center(draw, (x1 + 8, y1 + 52, x2 - 8, y2 - 8), body, 17)
    else:
        text_center(draw, xy, title, 24, True)


def arrow(draw, start, end, label=None):
    draw.line((start, end), fill=(51, 65, 85), width=3)
    ang = math.atan2(end[1] - start[1], end[0] - start[0])
    for a in (ang + 2.55, ang - 2.55):
        draw.line((end[0], end[1], end[0] + 20 * math.cos(a), end[1] + 20 * math.sin(a)), fill=(51, 65, 85), width=3)
    if label:
        mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
        f = font(18)
        b = draw.textbbox((0, 0), label, font=f)
        draw.rounded_rectangle((mx - 8, my - 18, mx + (b[2] - b[0]) + 8, my + 14), radius=7, fill="white", outline=(203, 213, 225))
        draw.text((mx, my - 14), label, font=f, fill=(71, 85, 105))


def draw_class_diagram(path: Path):
    img = Image.new("RGB", (2200, 1500), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.text((70, 45), "实体类图", font=font(44, True), fill=(15, 23, 42))
    nodes = {
        "User": (80, 160, 390, 340, "id PK\nemail UK\ndisplay_name\nis_active"),
        "Team": (510, 160, 820, 340, "id PK\nname UK\ncreated_by_id FK"),
        "Project": (940, 160, 1250, 340, "id PK\nteam_id FK\nname\nstart/end_date"),
        "BoardColumn": (1370, 160, 1680, 340, "id PK\nproject_id FK\nstatus\nposition"),
        "Task": (940, 520, 1250, 760, "id PK\nproject_id FK\nowner_id FK\nstatus\npriority\nprogress"),
        "WorkLog": (510, 900, 820, 1120, "id PK\ntask_id FK\nuser_id FK\nhours\nis_blocked"),
        "Subtask": (80, 900, 390, 1080, "id PK\ntask_id FK\ntitle\nis_completed"),
        "Attachment": (940, 900, 1250, 1080, "id PK\ntask_id FK\nstorage_key UK"),
        "CodeEvidence": (1370, 900, 1680, 1080, "id PK\ntask_id FK\nevidence_type\nidentifier"),
        "Acceptance": (1770, 520, 2130, 760, "Submission\nEvidence\nReview\nappend-only"),
        "Comment": (1370, 520, 1680, 700, "id PK\ntask_id FK\nuser_id FK\ncontent"),
    }
    for title, (x1, y1, x2, y2, body) in nodes.items():
        box(d, (x1, y1, x2, y2), title, body)
    arrow(d, (390, 250), (510, 250), "1:N")
    arrow(d, (820, 250), (940, 250), "1:N")
    arrow(d, (1250, 250), (1370, 250), "1:N")
    arrow(d, (1100, 340), (1100, 520), "1:N")
    arrow(d, (940, 640), (820, 1000), "1:N")
    arrow(d, (940, 680), (390, 990), "1:N")
    arrow(d, (1100, 760), (1100, 900), "1:N")
    arrow(d, (1250, 1000), (1370, 1000), "1:N")
    arrow(d, (1250, 610), (1370, 610), "1:N")
    arrow(d, (1250, 640), (1770, 640), "1:N")
    arrow(d, (235, 340), (665, 900), "1:N")
    img.save(path)


def draw_er_diagram(path: Path):
    img = Image.new("RGB", (2400, 1600), "white")
    d = ImageDraw.Draw(img)
    d.text((70, 45), "数据库 ER / 关系图", font=font(44, True), fill=(15, 23, 42))
    nodes = {
        "users": (120, 170, 400, 260),
        "teams": (560, 170, 840, 260),
        "projects": (1000, 170, 1280, 260),
        "tasks": (1440, 170, 1720, 260),
        "team_members": (460, 430, 780, 520),
        "team_invitations": (820, 430, 1160, 520),
        "project_members": (900, 650, 1240, 740),
        "board_columns": (1260, 650, 1580, 740),
        "task_participants": (260, 980, 620, 1070),
        "subtasks": (680, 980, 960, 1070),
        "task_dependencies": (1020, 980, 1380, 1070),
        "work_logs": (1440, 980, 1720, 1070),
        "comments": (1780, 980, 2060, 1070),
        "task_attachments": (260, 1240, 620, 1330),
        "code_evidence": (680, 1240, 1020, 1330),
        "acceptance_submissions": (1120, 1240, 1540, 1330),
        "acceptance_evidence": (1580, 1240, 1960, 1330),
        "acceptance_reviews": (1980, 1240, 2320, 1330),
        "notifications": (1800, 430, 2120, 520),
    }
    for name, xy in nodes.items():
        box(d, xy, name, None, (236, 253, 245), (34, 94, 73))
    def c(name, side):
        x1, y1, x2, y2 = nodes[name]
        return {
            "l": (x1, (y1 + y2) // 2),
            "r": (x2, (y1 + y2) // 2),
            "t": ((x1 + x2) // 2, y1),
            "b": ((x1 + x2) // 2, y2),
        }[side]
    # Main spine and grouped child tables. Detailed FK constraints are listed in the following table.
    for a, sa, b, sb, lab in [
        ("users", "r", "teams", "l", "创建 1:N"),
        ("teams", "r", "projects", "l", "1:N"),
        ("projects", "r", "tasks", "l", "1:N"),
        ("teams", "b", "team_members", "t", "1:N"),
        ("teams", "b", "team_invitations", "t", "1:N"),
        ("projects", "b", "project_members", "t", "1:N"),
        ("projects", "b", "board_columns", "t", "1:N"),
        ("tasks", "b", "task_participants", "t", "1:N"),
        ("tasks", "b", "subtasks", "t", "1:N"),
        ("tasks", "b", "task_dependencies", "t", "M:N 自关联"),
        ("tasks", "b", "work_logs", "t", "1:N"),
        ("tasks", "b", "comments", "t", "1:N"),
        ("tasks", "b", "task_attachments", "t", "1:N"),
        ("tasks", "b", "code_evidence", "t", "1:N"),
        ("tasks", "b", "acceptance_submissions", "t", "1:N"),
        ("acceptance_submissions", "r", "acceptance_evidence", "l", "1:N"),
        ("acceptance_submissions", "r", "acceptance_reviews", "l", "1:N"),
        ("users", "r", "notifications", "l", "1:N"),
    ]:
        arrow(d, c(a, sa), c(b, sb), lab)
    d.text((120, 350), "团队域", font=font(28, True), fill=(22, 101, 52))
    d.text((900, 570), "项目域", font=font(28, True), fill=(22, 101, 52))
    d.text((260, 900), "任务执行域", font=font(28, True), fill=(22, 101, 52))
    d.text((260, 1165), "证据与验收域", font=font(28, True), fill=(22, 101, 52))
    img.save(path)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = tc_pr.find(qn("w:tcMar"))
    if mar is None:
        mar = OxmlElement("w:tcMar")
        tc_pr.append(mar)
    for side, val in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            mar.append(node)
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")


def table_fixed(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    for row in table.rows:
        for i, cell in enumerate(row.cells):
            if i < len(widths):
                set_cell_width(cell, widths[i])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def style_doc(doc: Document):
    section = doc.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)
    section.header_distance = Inches(0.4)
    section.footer_distance = Inches(0.4)

    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(10)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(5)
    for name, size, color in [("Heading 1", 16, "1F4D78"), ("Heading 2", 13, "2E74B5"), ("Heading 3", 11, "1F4D78")]:
        s = doc.styles[name]
        s.font.name = "Arial"
        s._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = RGBColor.from_string(color)
        s.paragraph_format.space_before = Pt(9)
        s.paragraph_format.space_after = Pt(4)


def p(doc, text="", style=None, align=None, bold=False):
    para = doc.add_paragraph(style=style)
    if text:
        r = para.add_run(text)
        r.bold = bold
    if align is not None:
        para.alignment = align
    return para


def add_caption(doc, text):
    para = p(doc, text, align=WD_ALIGN_PARAGRAPH.CENTER)
    for run in para.runs:
        run.font.size = Pt(9)
        run.font.bold = True
        run.font.color.rgb = RGBColor(80, 80, 80)


def add_image(doc, path: Path, caption, width=6.6):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.add_run().add_picture(str(path), width=Inches(width))
    add_caption(doc, caption)


def add_table(doc, headers, rows, widths, font_size=8.2):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table_fixed(table, widths)
    for i, h in enumerate(headers):
        table.cell(0, i).text = h
        set_cell_shading(table.cell(0, i), "E8EEF5")
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    table_fixed(table, widths)
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                para.paragraph_format.space_after = Pt(0)
                for run in para.runs:
                    run.font.size = Pt(font_size)
    for cell in table.rows[0].cells:
        for para in cell.paragraphs:
            for run in para.runs:
                run.bold = True
    return table


def add_kv(doc, rows):
    return add_table(doc, ["项目", "内容"], rows, [1700, 7660], 9)


def add_landscape_section(doc):
    sec = doc.add_section()
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = sec.page_height, sec.page_width
    sec.top_margin = Inches(0.55)
    sec.bottom_margin = Inches(0.55)
    sec.left_margin = Inches(0.55)
    sec.right_margin = Inches(0.55)
    return sec


def add_portrait_section(doc):
    sec = doc.add_section()
    sec.orientation = WD_ORIENT.PORTRAIT
    sec.page_width = Inches(8.27)
    sec.page_height = Inches(11.69)
    sec.top_margin = Inches(0.7)
    sec.bottom_margin = Inches(0.7)
    sec.left_margin = Inches(0.65)
    sec.right_margin = Inches(0.65)
    return sec


def build_docx():
    ART.mkdir(parents=True, exist_ok=True)
    class_img = ART / "entity-class-diagram.png"
    er_img = ART / "database-er-diagram.png"
    draw_class_diagram(class_img)
    draw_er_diagram(er_img)

    doc = Document()
    style_doc(doc)

    title = p(doc, "第13组-团队任务协作管理系统项目数据库设计", align=WD_ALIGN_PARAGRAPH.CENTER)
    title.runs[0].font.size = Pt(22)
    title.runs[0].font.bold = True
    title.runs[0].font.color.rgb = RGBColor(15, 23, 42)
    p(doc, "实验8：数据库设计", align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc)
    add_kv(doc, [
        ("项目名称", "团队任务协作管理系统（TTCS）"),
        ("小组", "第 13 组"),
        ("文档版本", "V1.0"),
        ("设计依据", "实验4项目业务分析、实验5用例模型、实验7需求规格说明书、当前 TTCS 后端数据模型"),
        ("编写日期", "2026 年 6 月 3 日"),
    ])
    doc.add_page_break()

    p(doc, "目录", "Heading 1")
    for item in ["1 设计目标与依据", "2 实体类识别与类图", "3 实体关系与约束", "4 数据库表结构", "5 视图设计", "6 数据字典", "7 索引与完整性设计"]:
        p(doc, item)
    doc.add_page_break()

    p(doc, "1 设计目标与依据", "Heading 1")
    p(doc, "本数据库设计面向团队任务协作管理系统（TTCS），覆盖账号身份、团队、项目、看板、任务、工作日志、阻塞上报、附件、代码证据、验收提交、评审、评论、通知和报表视图等数据。设计目标是保证核心业务数据可追踪、主外键关系清晰、约束可验证，并为后续开发和测试提供表结构依据。")
    add_table(doc, ["来源", "用于本设计的内容"], [
        ("实验4项目业务分析", "业务对象、业务流程、页面字段、数据业务和代码业务。"),
        ("实验5系统需求建模", "参与者、用例、任务协作和系统管理边界。"),
        ("实验7需求规格说明书", "功能需求、非功能需求、故障处理和视图/报表需要。"),
        ("TTCS后端模型", "users、teams、projects、tasks、work_logs、acceptance_* 等已实现模型字段。"),
    ], [2600, 6760], 9)

    p(doc, "2 实体类识别与类图", "Heading 1")
    p(doc, "根据实验4业务分析，系统实体类包括用户、团队、团队成员、邀请、项目、项目成员、看板列、任务、任务参与者、子任务、任务依赖、工作日志、附件、代码证据、评论、通知、验收提交、验收证据和验收评审。")
    add_image(doc, class_img, "图 2-1 实体类图", 6.7)
    add_table(doc, ["实体类", "业务含义", "主要关联"], [
        ("User", "系统账号与身份主体", "创建团队/项目，参与任务，提交日志、评论、评审"),
        ("Team", "团队组织空间", "包含团队成员、团队邀请、项目"),
        ("Project", "团队下的项目空间", "包含项目成员、看板列、任务"),
        ("Task", "协作和验收的核心工作对象", "关联负责人、参与者、子任务、日志、证据、验收"),
        ("WorkLog", "任务执行记录和阻塞记录", "关联任务和填写人，可触发阻塞报表"),
        ("AcceptanceSubmission", "任务提交验收记录", "关联验收证据和评审记录，追加保存"),
    ], [1600, 3900, 3860], 9)

    p(doc, "3 实体关系与约束", "Heading 1")
    add_image(doc, er_img, "图 3-1 数据库 ER / 关系图", 6.8)
    add_table(doc, ["关系", "类型", "主外键说明", "约束说明"], [
        ("users - teams", "1:N", "teams.created_by_id -> users.id", "团队必须有创建人。"),
        ("teams - team_members - users", "M:N", "team_members.team_id / user_id", "UNIQUE(team_id, user_id)，同一用户在同一团队只出现一次。"),
        ("teams - projects", "1:N", "projects.team_id -> teams.id", "项目必须属于一个团队。"),
        ("projects - project_members - users", "M:N", "project_members.project_id / user_id", "UNIQUE(project_id, user_id)，项目至少保留一名项目经理。"),
        ("projects - board_columns", "1:N", "board_columns.project_id -> projects.id", "同一项目下 status 和 position 唯一。"),
        ("projects - tasks", "1:N", "tasks.project_id -> projects.id", "任务必须属于一个项目。"),
        ("board_columns - tasks", "1:N", "tasks.column_id -> board_columns.id", "任务状态需与看板列状态保持一致。"),
        ("tasks - subtasks", "1:N", "subtasks.task_id -> tasks.id", "任务删除时级联删除子任务。"),
        ("tasks - work_logs", "1:N", "work_logs.task_id -> tasks.id", "日志保存任务执行和阻塞记录。"),
        ("tasks - acceptance_submissions", "1:N", "acceptance_submissions.task_id -> tasks.id", "验收提交追加保存，不覆盖历史。"),
        ("acceptance_submissions - acceptance_reviews", "1:N", "acceptance_reviews.submission_id -> acceptance_submissions.id", "每次 Review 形成独立记录。"),
    ], [2100, 1000, 3300, 2960], 8.5)

    p(doc, "4 数据库表结构", "Heading 1")
    p(doc, "表结构按核心业务顺序排列。字段类型以 MySQL 8.0 为目标，也可映射到 PostgreSQL 或 SQLite 的等价类型。")
    for table in TABLES:
        p(doc, f"4.x {table['name']}（{table['desc']}）", "Heading 2")
        rows = table["fields"]
        add_table(doc, ["字段名", "数据类型", "长度/精度", "是否为空", "键说明", "备注"], rows, [1700, 1350, 1050, 950, 1900, 2410], 7.8)
        if table.get("constraints"):
            p(doc, f"约束：{table['constraints']}")

    p(doc, "5 视图设计", "Heading 1")
    p(doc, "实验8要求根据业务流程判断是否需要视图。TTCS 存在工作台、阻塞清单、项目报表和待验收队列等跨表查询场景，因此建议设计只读统计视图，降低页面查询复杂度。")
    add_table(doc, ["视图名", "依赖表", "用途"], VIEWS, [2100, 3000, 4260], 8.7)

    p(doc, "6 数据字典", "Heading 1")
    p(doc, "6.1 数据表字典", "Heading 2")
    add_table(doc, ["表名", "中文名称", "主要用途"], [(t["name"], t["desc"], f"存储{t['desc']}相关数据。") for t in TABLES], [2400, 2400, 4560], 8.7)
    p(doc, "6.2 枚举值字典", "Heading 2")
    add_table(doc, ["字段/枚举", "字段取值", "备注"], ENUMS, [2100, 4700, 2560], 8.7)

    p(doc, "7 索引与完整性设计", "Heading 1")
    add_table(doc, ["设计项", "说明"], [
        ("主键", "所有业务表使用 id 作为主键，便于引用和扩展。"),
        ("外键", "团队、项目、任务、日志、验收等核心关系均通过外键保持引用完整性。"),
        ("唯一约束", "users.email、teams.name、task_attachments.storage_key、团队成员关系、项目成员关系、任务依赖关系等使用唯一约束。"),
        ("级联删除", "团队删除时级联团队成员/邀请，项目删除时级联看板列/任务，任务删除时级联子任务、日志、附件和验收数据；业务上优先使用软删除。"),
        ("状态约束", "任务状态、邀请状态、验收状态、角色字段必须取数据字典中的合法枚举值。"),
        ("检查约束", "progress 建议限制在 0-100；work_logs.hours 应大于 0；阻塞日志必须填写 blocked_reason。"),
        ("索引", "建议为外键字段、状态字段、日期字段、任务 owner_id、is_blocked、submitted_by_id、reviewer_id 建立索引。"),
        ("审计要求", "created_at、updated_at、submitted_at、created_at(review) 等时间字段用于追踪业务历史；验收提交和 Review 记录只追加不覆盖。"),
    ], [2100, 7260], 9)

    footer = doc.sections[0].footer.paragraphs[0]
    footer.text = "第13组 - TTCS 项目数据库设计"
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in footer.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(100, 116, 139)

    doc.save(OUT)
    return OUT


def verify(path: Path):
    doc = Document(path)
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        media = [n for n in z.namelist() if n.startswith("word/media/")]
    print(path)
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)} images={len(doc.inline_shapes)} media={len(media)} bytes={path.stat().st_size}")
    print(f"floating_anchor={'<wp:anchor' in xml} textboxes={'w:txbxContent' in xml or 'v:textbox' in xml} vml={'<v:shape' in xml}")


if __name__ == "__main__":
    out = build_docx()
    verify(out)
