"""实验二 change-v2：数据库迁移（纯新增，不改动 repository.py）。

职责：
1. 给 students 表增加 grade 字段（取值 1~4，对应大一到大四）。
2. 新建 email_records 表，记录模拟邮件发送结果（收件人/主题/内容/状态/时间）。
3. 为演示账号 S001~S003 设置年级，便于现场验收 CR-01。

说明：本文件通过“迁移 + 兜底”方式与既有库共存，对已存在的表只做
“列缺失时补列”的幂等操作，不会覆盖或破坏原有数据。
"""

import os
import sqlite3
from contextlib import closing

import repository as repo


# 演示账号默认年级：S001 大二、S002 大三、S003 大一。
# 用于现场验收 CR-01（年级限定报名：仅大二/大三可报名）。
DEFAULT_GRADES = {
    "S001": 2,
    "S002": 3,
    "S003": 1,
}


def _column_names(db, table):
    """返回某张表当前的列名集合，用于判断是否需要补列。"""
    rows = db.execute(f"PRAGMA table_info({table})").fetchall()
    return {r["name"] for r in rows}


def migrate():
    """执行 change-v2 迁移，幂等，可重复调用。"""
    with closing(repo.get_db()) as db, db:
        # 1) students 表补 grade 列
        if "students" in _tables(db):
            cols = _column_names(db, "students")
            if "grade" not in cols:
                db.execute("ALTER TABLE students ADD COLUMN grade INTEGER")

        # 2) 新建 email_records 表（模拟邮件记录）
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS email_records (
                email_id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                activity_id TEXT NOT NULL,
                recipient TEXT NOT NULL,
                subject TEXT NOT NULL,
                content TEXT NOT NULL,
                status TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                event_key TEXT NOT NULL UNIQUE
            );
            CREATE INDEX IF NOT EXISTS idx_email_student ON email_records(student_id);
            """
        )

        # 3) 为演示账号补齐年级
        for sid, grade in DEFAULT_GRADES.items():
            db.execute(
                "UPDATE students SET grade = ? WHERE student_id = ? AND grade IS NULL",
                (grade, sid),
            )


def _tables(db):
    rows = db.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    return {r["name"] for r in rows}


# 供 app_v2 调用，确保建表后立刻迁移
def ensure_migrated():
    repo.init_db()
    migrate()


if __name__ == "__main__":
    ensure_migrated()
    print("change-v2 迁移完成：students.grade 已补齐，email_records 表已就绪。")
