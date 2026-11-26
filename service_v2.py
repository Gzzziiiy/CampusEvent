"""实验二 change-v2：服务层扩展（纯新增，不改动 service.py / repository.py）。

实现两项变更需求：
- CR-01 年级限定报名：新增 GradePolicy 策略，仅 grade∈{2,3} 的学生可报名。
- CR-02 邮件通知：新增 MockEmailSender + EmailNotifier 观察者，
  与站内消息并行发送模拟邮件，失败留痕且不回滚报名事务。

设计要点：
- 复用 service.RegistrationPolicy 抽象与 service.EventDispatcher 分发机制，
  不修改 RegistrationService 的核心流程。
- 通过子类 V2RegistrationService 继承 RegistrationService，仅在构造时
  额外注册新策略与新观察者，原注册、审批、拒绝、取消逻辑保持不变。
- 本模块自行完成 email_records 的写入（不新增 repository.py 函数），
  年级读取通过 repository 现有能力完成，做到“扩展而不修改”。
"""

import os
import sqlite3
from contextlib import closing

import repository as repo
from domain import (
    STATUS_APPROVED, STATUS_PENDING,
)
from service import (
    RegistrationPolicy, DirectPolicy, ReviewPolicy,
    RegistrationService, EventDispatcher, MessageNotifier, new_id,
    POLICIES,
)

# ---------------- CR-01：年级限定报名 ----------------

POLICY_GRADE = "grade"

GRADE_LABEL = {
    1: "大一",
    2: "大二",
    3: "大三",
    4: "大四",
}


class GradePolicy(RegistrationPolicy):
    """年级限定报名策略：仅大二、大三学生可报名，其余年级拒绝。

    采用“独立策略”而非“可组合规则”设计：
    - 名额、时间、重复报名等公共规则仍由 RegistrationService 统一执行；
    - 本策略只负责“年级是否合法”这一新增判断，职责单一；
    - 年级从数据库读取（通过 student_id），不依赖上游传参改动。
    """

    type_code = POLICY_GRADE
    label = "年级限定直接报名"
    requires_capacity = True  # 与直接报名一致，报名即占用名额
    VALID_GRADES = {2, 3}

    def decide_status(self, activity, student_id):
        # service.register 传入的是 student_id 字符串，此处自行查询年级
        grade = _get_student_grade(student_id)
        if grade in self.VALID_GRADES:
            return STATUS_APPROVED
        return STATUS_REJECTED


def _get_student_grade(student_id):
    """读取学生年级；数据库缺 grade 列时返回 None（视为不合法年级）。"""
    try:
        with closing(repo.get_db()) as db:
            row = db.execute(
                "SELECT grade FROM students WHERE student_id = ?", (student_id,)
            ).fetchone()
        return row["grade"] if row else None
    except sqlite3.OperationalError:
        # students 表尚未迁移出 grade 列时兜底
        return None


# 把 GradePolicy 注册进既有策略字典（不修改 service.py 的 POLICIES 字面量，
# 而是在本模块导入后追加注册，达到“扩展而不修改”的效果）。
POLICIES[POLICY_GRADE] = GradePolicy()


# ---------------- CR-02：邮件通知 ----------------

class MockEmailSender:
    """模拟邮件发送器：不接入真实邮件服务器，只记录并返回结果。

    可通过环境变量 MOCK_EMAIL_FAIL=1 模拟发送失败，用于 CR2-03 的验证
    （在云服务器上用该环境变量控制，重启服务后稳定生效）。
    """

    def send(self, recipient, subject, content):
        if os.environ.get("MOCK_EMAIL_FAIL") == "1":
            raise RuntimeError("模拟邮件发送失败（MockEmailSender）")
        return {
            "recipient": recipient,
            "subject": subject,
            "content": content,
            "status": "sent",
            "sent_at": repo.now_text(),
        }


def _insert_email_record(record):
    """写入 email_records 表（本模块自实现，不修改 repository.py）。"""
    with closing(repo.get_db()) as db, db:
        db.execute(
            """INSERT INTO email_records
               (email_id, student_id, activity_id, recipient, subject, content, status, sent_at, event_key)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (record["email_id"], record["student_id"], record["activity_id"],
             record["recipient"], record["subject"], record["content"],
             record["status"], record["sent_at"], record["event_key"]),
        )


def list_email_records(student_id=None):
    """查询模拟邮件记录（供验收与测试使用）。"""
    sql = "SELECT * FROM email_records"
    params = []
    if student_id:
        sql += " WHERE student_id = ?"
        params.append(student_id)
    sql += " ORDER BY sent_at DESC"
    with closing(repo.get_db()) as db:
        return [dict(r) for r in db.execute(sql, params).fetchall()]


class EmailNotifier:
    """邮件通知观察者：订阅报名通过/审批通过/拒绝事件，发送模拟邮件。

    - 与 MessageNotifier 并列注册到同一 EventDispatcher；
    - 调用 MockEmailSender 发送，并把结果写入 email_records 表留痕；
    - event_key 唯一约束防止同一业务事件重复发送；
    - 发送失败时抛出异常，由 EventDispatcher 捕获并写入
      notification_failures，不会回滚已提交的报名事务。
    """

    def __init__(self, sender=None):
        self.sender = sender or MockEmailSender()

    def __call__(self, event):
        subject_map = {
            "registration.created": "报名结果通知",
            "registration.approved": "报名审核通过",
            "registration.rejected": "报名审核未通过",
        }
        if event.kind not in subject_map:
            return

        recipient = self._recipient(event.student_id)
        subject = subject_map[event.kind]
        content = self._content(event)
        try:
            result = self.sender.send(recipient, subject, content)
            status = result["status"]
            sent_at = result["sent_at"]
        except Exception as exc:
            # 发送失败：写一条 failed 记录留痕，报名事务不回滚
            status = "failed"
            sent_at = repo.now_text()
            repo.record_notification_failure(
                f"{event.kind}:{event.registration_id}", exc
            )

        _insert_email_record({
            "email_id": new_id("E"),
            "student_id": event.student_id,
            "activity_id": event.activity_id,
            "recipient": recipient,
            "subject": subject,
            "content": content,
            "status": status,
            "sent_at": sent_at,
            "event_key": f"{event.kind}:{event.registration_id}",
        })

    @staticmethod
    def _recipient(student_id):
        return f"{student_id}@campus.example.com"

    @staticmethod
    def _content(event):
        title = event.title
        if event.status == STATUS_APPROVED:
            return f"同学您好：您报名的活动《{title}》已通过，欢迎按时参加。"
        if event.status == STATUS_PENDING:
            return f"同学您好：您报名的活动《{title}》已提交，等待管理员审核。"
        return f"同学您好：很遗憾，您报名的活动《{title}》未通过审核。"


class V2RegistrationService(RegistrationService):
    """change-v2 报名服务：在既有服务基础上，追加年级限定报名与邮件通知。

    继承自 RegistrationService，approve/reject/cancel 完全沿用父类实现；
    仅 register 方法做最小扩展：对“年级限定”活动先做年级拦截，
    年级合法时委托父类 register 完成原有流程（名额/时间/重复检查不变）。
    邮件通知则通过构造时向 dispatcher 追加观察者实现，核心流程零修改。
    """

    def __init__(self, dispatcher=None):
        # 确保 GradePolicy 已注册（幂等）
        POLICIES.setdefault(POLICY_GRADE, GradePolicy())
        super().__init__(dispatcher=dispatcher)
        # 追加邮件观察者到三类“通过/审批”事件（取消事件不发邮件）
        self.dispatcher.subscribe("registration.created", EmailNotifier())
        self.dispatcher.subscribe("registration.approved", EmailNotifier())
        self.dispatcher.subscribe("registration.rejected", EmailNotifier())

    def register(self, activity_id, student_id):
        """在父类报名流程前，增加年级限定活动的年级拦截。

        仅当活动为年级限定类型且学生年级不合法时提前拒绝；
        其余情况完全委托父类 register，保持原有行为不变。
        """
        activity = repo.get_activity(activity_id)
        if activity and not activity.get("deleted") and activity["policy_type"] == POLICY_GRADE:
            grade = _get_student_grade(student_id)
            if grade not in GradePolicy.VALID_GRADES:
                return False, "仅限大二、大三学生报名", None
        return super().register(activity_id, student_id)
