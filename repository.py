"""实验二 CampusEvent：SQLite 持久化层。

注意：sqlite3 连接的 with 语句只管理事务，不关闭连接。
因此所有读写都通过 contextlib.closing 显式释放，避免 Windows 文件锁。
"""

import os
import sqlite3
from contextlib import closing
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("CAMPUSEVENT_DB", os.path.join(BASE_DIR, "campus.db"))


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    """建表并写入固定演示账号（无需注册与复杂权限）。"""
    with closing(get_db()) as db, db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activities (
                activity_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                start_at TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK(capacity > 0),
                policy_type TEXT NOT NULL,
                deleted INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS registrations (
                registration_id TEXT PRIMARY KEY,
                activity_id TEXT NOT NULL,
                student_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                activity_id TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                event_key TEXT NOT NULL UNIQUE
            );
            CREATE TABLE IF NOT EXISTS notification_failures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_key TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_reg_activity ON registrations(activity_id);
            CREATE INDEX IF NOT EXISTS idx_reg_student ON registrations(student_id);
            CREATE INDEX IF NOT EXISTS idx_msg_student ON messages(student_id);
            """
        )
        db.executemany(
            "INSERT OR IGNORE INTO students(student_id, name) VALUES (?, ?)",
            [("S001", "张三"), ("S002", "李四"), ("S003", "王五")],
        )


# ---------- 活动 ----------

def list_activities(keyword="", include_deleted=False):
    sql = "SELECT * FROM activities WHERE 1=1"
    params = []
    if not include_deleted:
        sql += " AND deleted = 0"
    if keyword:
        sql += " AND title LIKE ?"
        params.append(f"%{keyword}%")
    sql += " ORDER BY start_at"
    with closing(get_db()) as db:
        return [dict(r) for r in db.execute(sql, params).fetchall()]


def get_activity(activity_id):
    with closing(get_db()) as db:
        row = db.execute("SELECT * FROM activities WHERE activity_id = ?", (activity_id,)).fetchone()
    return dict(row) if row else None


def insert_activity(activity):
    with closing(get_db()) as db, db:
        db.execute(
            """INSERT INTO activities
               (activity_id, title, category, start_at, location, capacity, policy_type)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (activity.activity_id, activity.title, activity.category, activity.start_at,
             activity.location, activity.capacity, activity.policy_type),
        )


def soft_delete_activity(activity_id):
    with closing(get_db()) as db, db:
        db.execute("UPDATE activities SET deleted = 1 WHERE activity_id = ?", (activity_id,))


def update_activity(activity):
    with closing(get_db()) as db, db:
        db.execute(
            """UPDATE activities
               SET title = ?, category = ?, start_at = ?, location = ?,
                   capacity = ?, policy_type = ?
               WHERE activity_id = ?""",
            (activity.title, activity.category, activity.start_at, activity.location,
             activity.capacity, activity.policy_type, activity.activity_id),
        )


# ---------- 报名 ----------

def list_registrations(activity_id=None, student_id=None, statuses=None):
    sql = "SELECT * FROM registrations WHERE 1=1"
    params = []
    if activity_id:
        sql += " AND activity_id = ?"
        params.append(activity_id)
    if student_id:
        sql += " AND student_id = ?"
        params.append(student_id)
    if statuses:
        sql += f" AND status IN ({','.join('?' for _ in statuses)})"
        params.extend(statuses)
    sql += " ORDER BY created_at DESC"
    with closing(get_db()) as db:
        return [dict(r) for r in db.execute(sql, params).fetchall()]


def get_registration(registration_id):
    with closing(get_db()) as db:
        row = db.execute("SELECT * FROM registrations WHERE registration_id = ?", (registration_id,)).fetchone()
    return dict(row) if row else None


def insert_registration(reg):
    with closing(get_db()) as db, db:
        db.execute(
            """INSERT INTO registrations
               (registration_id, activity_id, student_id, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (reg.registration_id, reg.activity_id, reg.student_id,
             reg.status, reg.created_at, reg.updated_at),
        )


def update_registration_status(registration_id, status):
    with closing(get_db()) as db, db:
        db.execute(
            "UPDATE registrations SET status = ?, updated_at = ? WHERE registration_id = ?",
            (status, now_text(), registration_id),
        )


def count_approved(activity_id):
    with closing(get_db()) as db:
        row = db.execute(
            "SELECT COUNT(*) AS n FROM registrations WHERE activity_id = ? AND status = ?",
            (activity_id, "approved"),
        ).fetchone()
    return row["n"]


def count_pending(activity_id):
    with closing(get_db()) as db:
        row = db.execute(
            "SELECT COUNT(*) AS n FROM registrations WHERE activity_id = ? AND status = ?",
            (activity_id, "pending"),
        ).fetchone()
    return row["n"]


# ---------- 通知 ----------

def insert_message(message):
    """event_key 唯一，保证同一事件不会重复写入通知。"""
    with closing(get_db()) as db, db:
        db.execute(
            """INSERT INTO messages
               (message_id, student_id, activity_id, content, created_at, is_read, event_key)
               VALUES (?, ?, ?, ?, ?, 0, ?)""",
            (message.message_id, message.student_id, message.activity_id,
             message.content, message.created_at, message.event_key),
        )


def list_messages(student_id):
    with closing(get_db()) as db:
        return [dict(r) for r in db.execute(
            "SELECT * FROM messages WHERE student_id = ? ORDER BY created_at DESC",
            (student_id,),
        ).fetchall()]


def mark_message_read(message_id):
    with closing(get_db()) as db, db:
        db.execute("UPDATE messages SET is_read = 1 WHERE message_id = ?", (message_id,))


def record_notification_failure(event_key, reason):
    """通知失败留痕，但不影响报名事务。"""
    with closing(get_db()) as db, db:
        db.execute(
            "INSERT INTO notification_failures(event_key, reason, created_at) VALUES (?, ?, ?)",
            (event_key, str(reason), now_text()),
        )
