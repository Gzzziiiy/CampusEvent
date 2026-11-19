"""实验二 CampusEvent：业务服务层。

本文件体现两个设计任务：
1. 策略模式：RegistrationPolicy 为稳定抽象，DirectPolicy / ReviewPolicy 为两种实现；
   RegistrationService 只依赖抽象，主流程没有按活动类型硬编码的 if-else。
2. 观察者模式：报名动作产生事件，EventDispatcher 分发给通知观察者；
   报名业务不直接写站内消息，通知失败也不回滚报名事务。
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from abc import ABC, abstractmethod

import repository as repo
from domain import (
    Activity, Registration, Message,
    STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED, STATUS_CANCELLED,
    ACTIVE_STATUSES, POLICY_DIRECT, POLICY_REVIEW,
)


def new_id(prefix):
    return prefix + "-" + uuid.uuid4().hex[:12]


# ---------------- 策略模式 ----------------

class RegistrationPolicy(ABC):
    """报名策略抽象：决定合法报名创建后的初始状态。

    名额、时间、重复报名属于公共规则，放在 RegistrationService 中统一检查；
    策略只负责“通过还是待审核”的差异，避免两种活动重复实现公共规则。
    """

    type_code = ""
    label = ""
    requires_capacity = False

    @abstractmethod
    def decide_status(self, activity, student):
        raise NotImplementedError


class DirectPolicy(RegistrationPolicy):
    type_code = POLICY_DIRECT
    label = "直接报名"
    requires_capacity = True

    def decide_status(self, activity, student):
        return STATUS_APPROVED


class ReviewPolicy(RegistrationPolicy):
    type_code = POLICY_REVIEW
    label = "管理员审核"
    requires_capacity = False  # 待审核不占用名额，批准时再检查

    def decide_status(self, activity, student):
        return STATUS_PENDING


POLICIES = {p.type_code: p() for p in (DirectPolicy, ReviewPolicy)}


def get_policy(type_code):
    return POLICIES.get(type_code)


# ---------------- 观察者 / 事件分发 ----------------

@dataclass
class DomainEvent:
    kind: str
    registration_id: str
    activity_id: str
    student_id: str
    status: str
    title: str


class EventDispatcher:
    """轻量事件分发器：无需消息队列。"""

    def __init__(self):
        self._handlers = {}

    def subscribe(self, event_kind, handler):
        self._handlers.setdefault(event_kind, []).append(handler)

    def publish(self, event):
        for handler in self._handlers.get(event.kind, []):
            try:
                handler(event)
            except Exception as exc:  # 通知失败留痕，不影响已提交的报名事务
                repo.record_notification_failure(f"{event.kind}:{event.registration_id}", exc)


class MessageNotifier:
    """站内通知观察者：只负责写消息，不修改报名状态。"""

    def __call__(self, event):
        templates = {
            "registration.created": {
                STATUS_APPROVED: "活动《{title}》报名成功，状态：已通过。",
                STATUS_PENDING: "活动《{title}》报名已提交，等待管理员审核。",
            },
            "registration.approved": {
                STATUS_APPROVED: "活动《{title}》的报名已通过审核。",
            },
            "registration.rejected": {
                STATUS_REJECTED: "活动《{title}》的报名未通过审核。",
            },
            "registration.cancelled": {
                STATUS_CANCELLED: "活动《{title}》的报名已取消。",
            },
        }
        content = templates[event.kind][event.status].format(title=event.title)
        repo.insert_message(Message(
            message_id=new_id("M"),
            student_id=event.student_id,
            activity_id=event.activity_id,
            content=content,
            created_at=repo.now_text(),
            event_key=f"{event.kind}:{event.registration_id}",
        ))


# ---------------- 业务服务 ----------------

class ActivityService:
    def _parse_form(self, form):
        from domain import parse_start_at  # 局部导入，保持领域对象独立
        title = (form.get("title") or "").strip()
        if not title:
            return None, "活动名称不能为空"
        try:
            start = parse_start_at(form.get("start_at"))
        except ValueError as exc:
            return None, str(exc)
        try:
            capacity = int(form.get("capacity"))
        except (TypeError, ValueError):
            return None, "人数上限必须是正整数"
        if capacity <= 0:
            return None, "人数上限必须是正整数"
        policy_type = form.get("policy_type")
        if policy_type not in POLICIES:
            return None, "报名方式只能为直接报名或管理员审核"
        return {
            "title": title,
            "category": (form.get("category") or "未分类").strip(),
            "start_at": start.strftime("%Y-%m-%d %H:%M"),
            "location": (form.get("location") or "待定").strip(),
            "capacity": capacity,
            "policy_type": policy_type,
        }, None

    def create(self, form):
        data, error = self._parse_form(form)
        if error:
            return None, error
        activity = Activity(activity_id=new_id("A"), **data)
        repo.insert_activity(activity)
        return activity, None

    def update(self, activity_id, form):
        """管理员编辑活动；存在有效报名时只允许改地点，避免名额/规则不一致。"""
        activity = repo.get_activity(activity_id)
        if not activity or activity["deleted"]:
            return None, "活动不存在或已被删除"
        data, error = self._parse_form(form)
        if error:
            return None, error
        active = repo.list_registrations(activity_id=activity_id, statuses=ACTIVE_STATUSES)
        if active:
            changed = any(
                data[key] != activity[key]
                for key in ("title", "category", "start_at", "capacity", "policy_type")
            )
            if changed:
                return None, "该活动已有有效报名，不能修改名称/时间/容量/报名方式"
        updated = Activity(activity_id=activity_id, **data)
        repo.update_activity(updated)
        return updated, None

    def delete(self, activity_id):
        """选择“拒绝删除并提示”：存在有效报名时不允许删除，避免历史数据断链。"""
        activity = repo.get_activity(activity_id)
        if not activity or activity["deleted"]:
            return "活动不存在或已被删除"
        active = repo.list_registrations(activity_id=activity_id, statuses=ACTIVE_STATUSES)
        if active:
            return "该活动存在待审核或已通过的报名，不能删除"
        repo.soft_delete_activity(activity_id)
        return None

    def stats(self, activity_id):
        activity = repo.get_activity(activity_id)
        if not activity:
            return None
        approved = repo.count_approved(activity_id)
        pending = repo.count_pending(activity_id)
        return {
            "approved": approved,
            "pending": pending,
            "remaining": max(activity["capacity"] - approved, 0),
        }


class RegistrationService:
    def __init__(self, dispatcher=None):
        self.dispatcher = dispatcher or EventDispatcher()
        self.dispatcher.subscribe("registration.created", MessageNotifier())
        self.dispatcher.subscribe("registration.approved", MessageNotifier())
        self.dispatcher.subscribe("registration.rejected", MessageNotifier())
        self.dispatcher.subscribe("registration.cancelled", MessageNotifier())

    def _emit(self, kind, reg, title):
        def field(name):
            return reg[name] if isinstance(reg, dict) else getattr(reg, name)

        self.dispatcher.publish(DomainEvent(
            kind=kind,
            registration_id=field("registration_id"),
            activity_id=field("activity_id"),
            student_id=field("student_id"),
            status=field("status"),
            title=title,
        ))

    def register(self, activity_id, student_id):
        activity = repo.get_activity(activity_id)
        if not activity or activity["deleted"]:
            return False, "活动不存在或已被删除", None
        if datetime.strptime(activity["start_at"], "%Y-%m-%d %H:%M") <= datetime.now():
            return False, "活动已开始，不能报名", None

        # 公共规则 1：同一学生对同一活动不得存在重复有效报名
        active = repo.list_registrations(
            activity_id=activity_id, student_id=student_id, statuses=ACTIVE_STATUSES
        )
        if active:
            return False, "已存在该活动的有效报名，不能重复提交", None

        policy = get_policy(activity["policy_type"])
        if not policy:
            return False, "活动报名方式配置错误", None

        # 公共规则 2：需要立即占名额的策略（直接报名）才检查剩余名额
        if policy.requires_capacity and repo.count_approved(activity_id) >= activity["capacity"]:
            return False, "活动名额已满", None

        status = policy.decide_status(activity, student_id)
        reg = Registration(
            registration_id=new_id("R"),
            activity_id=activity_id,
            student_id=student_id,
            status=status,
            created_at=repo.now_text(),
            updated_at=repo.now_text(),
        )
        repo.insert_registration(reg)
        self._emit("registration.created", reg, activity["title"])
        return True, "报名成功", reg

    def approve(self, registration_id):
        reg = repo.get_registration(registration_id)
        if not reg or reg["status"] != STATUS_PENDING:
            return False, "只有待审核报名可以批准"
        activity = repo.get_activity(reg["activity_id"])
        # 批准时再次检查名额（规则 P2-F05）
        if repo.count_approved(reg["activity_id"]) >= activity["capacity"]:
            return False, "名额已满，批准失败"
        repo.update_registration_status(registration_id, STATUS_APPROVED)
        updated = repo.get_registration(registration_id)
        self._emit("registration.approved", updated, activity["title"])
        return True, "已批准"

    def reject(self, registration_id):
        reg = repo.get_registration(registration_id)
        if not reg or reg["status"] != STATUS_PENDING:
            return False, "只有待审核报名可以拒绝"
        activity = repo.get_activity(reg["activity_id"])
        repo.update_registration_status(registration_id, STATUS_REJECTED)
        updated = repo.get_registration(registration_id)
        self._emit("registration.rejected", updated, activity["title"])
        return True, "已拒绝"

    def cancel(self, registration_id, student_id):
        reg = repo.get_registration(registration_id)
        if not reg or reg["student_id"] != student_id:
            return False, "无权取消该报名"
        if reg["status"] not in (STATUS_PENDING, STATUS_APPROVED):
            return False, "该报名不能取消"
        activity = repo.get_activity(reg["activity_id"])
        repo.update_registration_status(registration_id, STATUS_CANCELLED)
        updated = repo.get_registration(registration_id)
        self._emit("registration.cancelled", updated, activity["title"])
        return True, "已取消"
