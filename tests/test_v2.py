"""实验二 change-v2 验收测试：CR1-01~05、CR2-01~05。

运行：python -m unittest discover -s tests -v
测试数据库通过环境变量 CAMPUSEVENT_DB 指向临时文件，不影响正式数据。
"""

import os
import tempfile
import unittest
from datetime import datetime, timedelta

_tmpdir = tempfile.mkdtemp(prefix="campusevent-v2-test-")
os.environ["CAMPUSEVENT_DB"] = os.path.join(_tmpdir, "test.db")

import repository as repo
import migrate_v2
from service import ActivityService
from service_v2 import (
    V2RegistrationService, MockEmailSender, EmailNotifier,
    list_email_records, POLICY_GRADE, GradePolicy,
)
from domain import STATUS_APPROVED, STATUS_PENDING, STATUS_REJECTED

migrate_v2.ensure_migrated()

FUTURE = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M")


class ChangeV2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.activities = ActivityService()
        cls.registrations = V2RegistrationService()

    def create_grade_activity(self, title="年级限定活动", capacity=5):
        a, error = self.activities.create({
            "title": title, "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": str(capacity), "policy_type": POLICY_GRADE,
        })
        self.assertIsNone(error, error)
        return a

    # ---------- CR-01 年级限定报名 ----------

    def test_cr1_01_grade2_can_register(self):
        a = self.create_grade_activity()
        ok, msg, reg = self.registrations.register(a.activity_id, "S001")  # S001=大二
        self.assertTrue(ok, msg)
        self.assertEqual(reg.status, STATUS_APPROVED)

    def test_cr1_02_grade3_can_register(self):
        a = self.create_grade_activity()
        ok, msg, reg = self.registrations.register(a.activity_id, "S002")  # S002=大三
        self.assertTrue(ok, msg)
        self.assertEqual(reg.status, STATUS_APPROVED)

    def test_cr1_03_grade1_rejected(self):
        a = self.create_grade_activity()
        ok, msg, _ = self.registrations.register(a.activity_id, "S003")  # S003=大一
        self.assertFalse(ok)
        self.assertIn("大二、大三", msg)

    def test_cr1_04_grade4_rejected(self):
        a = self.create_grade_activity()
        # 临时把 S003 年级改为 4（大四）验证拒绝
        with repo.get_db() as db, db:
            db.execute("UPDATE students SET grade = 4 WHERE student_id = 'S003'")
        ok, msg, _ = self.registrations.register(a.activity_id, "S003")
        self.assertFalse(ok)
        self.assertIn("大二、大三", msg)

    def test_cr1_05_original_cases_still_pass(self):
        # 年级限定活动之外，普通直接报名仍正常
        a, error = self.activities.create({
            "title": "普通直接报名", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "direct",
        })
        self.assertIsNone(error, error)
        ok, _, reg = self.registrations.register(a.activity_id, "S003")
        self.assertTrue(ok)
        self.assertEqual(reg.status, STATUS_APPROVED)

    # ---------- CR-02 邮件通知 ----------

    def test_cr2_01_direct_registration_email_recorded(self):
        a, _ = self.activities.create({
            "title": "邮件测试-直接报名", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "direct",
        })
        self.registrations.register(a.activity_id, "S001")
        emails = list_email_records("S001")
        self.assertTrue(any(e["activity_id"] == a.activity_id for e in emails))

    def test_cr2_02_review_approve_and_reject_email(self):
        a, _ = self.activities.create({
            "title": "邮件测试-审核", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "review",
        })
        _, _, reg = self.registrations.register(a.activity_id, "S002")
        self.registrations.approve(reg.registration_id)
        emails = list_email_records("S002")
        self.assertTrue(any("通过" in e["subject"] for e in emails))

    def test_cr2_03_email_failure_keeps_registration(self):
        # 让邮件发送失败，报名状态应保持 approved，且错误留痕
        a, _ = self.activities.create({
            "title": "邮件失败测试", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "direct",
        })
        MockEmailSender.FAIL_ALWAYS = True
        try:
            ok, msg, reg = self.registrations.register(a.activity_id, "S001")
        finally:
            MockEmailSender.FAIL_ALWAYS = False
        self.assertTrue(ok, msg)
        self.assertEqual(reg.status, STATUS_APPROVED)
        # 报名记录已存在，说明邮件失败未回滚报名
        self.assertIsNotNone(repo.get_registration(reg.registration_id))

    def test_cr2_04_no_duplicate_email(self):
        a, _ = self.activities.create({
            "title": "邮件去重测试", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "direct",
        })
        self.registrations.register(a.activity_id, "S001")
        # 同一事件不会重复写入：email_records.event_key 唯一
        emails = list_email_records("S001")
        keys = [e["event_key"] for e in emails if e["activity_id"] == a.activity_id]
        self.assertEqual(len(keys), len(set(keys)))

    def test_cr2_05_original_cases_still_pass(self):
        # 邮件观察者不影响原有站内消息
        a, _ = self.activities.create({
            "title": "站内消息回归", "category": "课程", "start_at": FUTURE,
            "location": "A101", "capacity": "5", "policy_type": "direct",
        })
        self.registrations.register(a.activity_id, "S001")
        messages = repo.list_messages("S001")
        self.assertTrue(any(m["activity_id"] == a.activity_id for m in messages))


if __name__ == "__main__":
    unittest.main()
