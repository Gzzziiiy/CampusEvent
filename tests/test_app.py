"""实验二初始版本验收测试：C1~C10。

运行：python -m unittest discover -s tests -v
测试数据库通过环境变量 CAMPUSEVENT_DB 指向临时文件，不影响正式数据。
"""

import os
import tempfile
import unittest
from datetime import datetime, timedelta

_tmpdir = tempfile.mkdtemp(prefix="campusevent-test-")
os.environ["CAMPUSEVENT_DB"] = os.path.join(_tmpdir, "test.db")

import app as app_module
import repository as repo
from domain import (
    STATUS_APPROVED, STATUS_PENDING, STATUS_REJECTED, STATUS_CANCELLED,
)
from service import ActivityService, RegistrationService


FUTURE = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M")


class CampusEventAcceptanceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = app_module.app.test_client()
        cls.activities = ActivityService()
        cls.registrations = RegistrationService()

    def create_activity(self, title="测试活动", capacity=2, policy_type="direct"):
        activity, error = self.activities.create({
            "title": title,
            "category": "课程",
            "start_at": FUTURE,
            "location": "A101",
            "capacity": str(capacity),
            "policy_type": policy_type,
        })
        self.assertIsNone(error, error)
        return activity

    # C1
    def test_c1_create_direct_activity(self):
        a = self.create_activity("C1 直接报名活动", 2)
        self.assertEqual(a.policy_type, "direct")
        self.assertIsNotNone(repo.get_activity(a.activity_id))

    def test_activity_edit_and_guard(self):
        a = self.create_activity("可编辑活动", 2)
        updated, error = self.activities.update(a.activity_id, {
            "title": "改名后的活动", "category": "课程", "start_at": FUTURE,
            "location": "B202", "capacity": "3", "policy_type": "direct",
        })
        self.assertIsNone(error, error)
        self.assertEqual(repo.get_activity(a.activity_id)["title"], "改名后的活动")
        # 产生有效报名后，关键字段修改应被拒绝
        self.registrations.register(a.activity_id, "S001")
        _, error = self.activities.update(a.activity_id, {
            "title": "再次改名", "category": "课程", "start_at": FUTURE,
            "location": "B202", "capacity": "3", "policy_type": "direct",
        })
        self.assertIsNotNone(error)
        self.assertIn("不能修改", error)

    # C2
    def test_c2_direct_registration_auto_approved_and_notified(self):
        a = self.create_activity("C2 直接报名")
        ok, _, reg = self.registrations.register(a.activity_id, "S001")
        self.assertTrue(ok)
        self.assertEqual(reg.status, STATUS_APPROVED)
        messages = repo.list_messages("S001")
        self.assertTrue(any(a.activity_id == m["activity_id"] for m in messages))

    # C3
    def test_c3_duplicate_active_registration_rejected(self):
        a = self.create_activity("C3 重复报名")
        self.registrations.register(a.activity_id, "S001")
        ok, message, _ = self.registrations.register(a.activity_id, "S001")
        self.assertFalse(ok)
        self.assertIn("重复", message)

    # C4
    def test_c4_capacity_limit(self):
        a = self.create_activity("C4 容量2", 2)
        ok1, _, _ = self.registrations.register(a.activity_id, "S001")
        ok2, _, _ = self.registrations.register(a.activity_id, "S002")
        ok3, message, _ = self.registrations.register(a.activity_id, "S003")
        self.assertTrue(ok1 and ok2)
        self.assertFalse(ok3)
        self.assertIn("名额已满", message)
        self.assertEqual(repo.count_approved(a.activity_id), 2)

    # C5
    def test_c5_review_registration_pending(self):
        a = self.create_activity("C5 审核活动", policy_type="review")
        ok, _, reg = self.registrations.register(a.activity_id, "S001")
        self.assertTrue(ok)
        self.assertEqual(reg.status, STATUS_PENDING)
        self.assertEqual(repo.count_approved(a.activity_id), 0)

    # C6
    def test_c6_approve_generates_notification(self):
        a = self.create_activity("C6 批准", policy_type="review")
        _, _, reg = self.registrations.register(a.activity_id, "S001")
        ok, _ = self.registrations.approve(reg.registration_id)
        self.assertTrue(ok)
        updated = repo.get_registration(reg.registration_id)
        self.assertEqual(updated["status"], STATUS_APPROVED)
        self.assertTrue(any(
            m["activity_id"] == a.activity_id and "通过审核" in m["content"]
            for m in repo.list_messages("S001")
        ))

    # C7
    def test_c7_reject_generates_notification(self):
        a = self.create_activity("C7 拒绝", policy_type="review")
        _, _, reg = self.registrations.register(a.activity_id, "S002")
        ok, _ = self.registrations.reject(reg.registration_id)
        self.assertTrue(ok)
        self.assertEqual(repo.get_registration(reg.registration_id)["status"], STATUS_REJECTED)
        self.assertTrue(any("未通过审核" in m["content"] for m in repo.list_messages("S002")))

    # C8
    def test_c8_approval_rechecks_capacity(self):
        a = self.create_activity("C8 批准时满员", 1, policy_type="review")
        _, _, pending_reg = self.registrations.register(a.activity_id, "S001")
        # 人为先占满名额（模拟并发下其他报名已通过）
        repo.insert_registration(type("R", (), {
            "registration_id": "R-FILL", "activity_id": a.activity_id, "student_id": "S003",
            "status": STATUS_APPROVED, "created_at": FUTURE, "updated_at": FUTURE,
        })())
        ok, message = self.registrations.approve(pending_reg.registration_id)
        self.assertFalse(ok)
        self.assertIn("名额已满", message)
        self.assertEqual(repo.get_registration(pending_reg.registration_id)["status"], STATUS_PENDING)

    # C9
    def test_c9_cancel_updates_status_and_stats(self):
        a = self.create_activity("C9 取消", 2, policy_type="review")
        _, _, reg = self.registrations.register(a.activity_id, "S001")
        self.assertEqual(self.activities.stats(a.activity_id)["pending"], 1)
        ok, _ = self.registrations.cancel(reg.registration_id, "S001")
        self.assertTrue(ok)
        self.assertEqual(repo.get_registration(reg.registration_id)["status"], STATUS_CANCELLED)
        self.assertEqual(self.activities.stats(a.activity_id)["pending"], 0)

    # C10
    def test_c10_data_persists_after_new_connection(self):
        a = self.create_activity("C10 持久化")
        self.registrations.register(a.activity_id, "S001")
        # 新建连接重新读取，模拟服务重启后的查询
        fresh = repo.get_db()
        activity_row = fresh.execute(
            "SELECT title FROM activities WHERE activity_id = ?", (a.activity_id,)
        ).fetchone()
        reg_row = fresh.execute(
            "SELECT status FROM registrations WHERE activity_id = ?", (a.activity_id,)
        ).fetchone()
        msg_row = fresh.execute(
            "SELECT content FROM messages WHERE activity_id = ?", (a.activity_id,)
        ).fetchone()
        fresh.close()
        self.assertEqual(activity_row["title"], "C10 持久化")
        self.assertEqual(reg_row["status"], STATUS_APPROVED)
        self.assertIsNotNone(msg_row)

    def test_web_index_and_messages(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        resp = self.client.get("/messages")
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
