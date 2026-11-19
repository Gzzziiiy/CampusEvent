"""实验二 CampusEvent：领域对象定义。

设计说明：
- 领域对象只保存数据，不依赖 Flask，也不直接访问数据库。
- 状态与报名策略均使用英文枚举，展示层再映射为中文，便于程序判断。
"""

from dataclasses import dataclass
from datetime import datetime


STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
STATUS_CANCELLED = "cancelled"

VALID_STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED, STATUS_CANCELLED)
ACTIVE_STATUSES = (STATUS_PENDING, STATUS_APPROVED)

STATUS_LABELS = {
    STATUS_PENDING: "待审核",
    STATUS_APPROVED: "已通过",
    STATUS_REJECTED: "已拒绝",
    STATUS_CANCELLED: "已取消",
}

POLICY_DIRECT = "direct"
POLICY_REVIEW = "review"
VALID_POLICIES = (POLICY_DIRECT, POLICY_REVIEW)

POLICY_LABELS = {
    POLICY_DIRECT: "直接报名",
    POLICY_REVIEW: "管理员审核",
}


def parse_start_at(value):
    """把表单里的 datetime-local 字符串解析成 datetime。"""
    if not value:
        raise ValueError("开始时间不能为空")
    normalized = value.replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(normalized, fmt)
        except ValueError:
            continue
    raise ValueError("开始时间格式应为 YYYY-MM-DD HH:MM")


@dataclass
class Student:
    student_id: str
    name: str


@dataclass
class Activity:
    activity_id: str
    title: str
    category: str
    start_at: str
    location: str
    capacity: int
    policy_type: str
    deleted: bool = False


@dataclass
class Registration:
    registration_id: str
    activity_id: str
    student_id: str
    status: str
    created_at: str
    updated_at: str


@dataclass
class Message:
    message_id: str
    student_id: str
    activity_id: str
    content: str
    created_at: str
    is_read: bool = False
    event_key: str = ""
