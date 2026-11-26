"""实验二 change-v2：Flask 装配入口（纯新增，不改动 app.py）。

通过 monkey-patch 方式，让原 app.py 的 create_app() 使用 V2 报名服务
（年级限定 + 邮件通知），并扩展报名方式的显示标签，实现“扩展而不修改”。

部署方式（网址/端口不变，仅 WSGI 入口由 app:app 改为 app_v2:app）：
    gunicorn -w 2 -b 0.0.0.0:8001 app_v2:app
本地运行：
    python app_v2.py
"""

import domain
import service
import service_v2
import migrate_v2
from flask import render_template, session
from service_v2 import (
    POLICY_GRADE, GRADE_LABEL, V2RegistrationService, list_email_records,
)


# 1) 扩展报名方式显示标签（原地扩展 dict，不改动 domain.py 文件）
domain.POLICY_LABELS[POLICY_GRADE] = "年级限定直接报名"

# 2) 扩展 VALID_POLICIES（虽未参与校验，保持完整性）
if POLICY_GRADE not in domain.VALID_POLICIES:
    domain.VALID_POLICIES = domain.VALID_POLICIES + (POLICY_GRADE,)

# 3) 让 service 模块的 POLICIES 已含 grade 策略（service_v2 导入时已注册）
#    确保 get_policy 与 ActivityService._parse_form 能识别 grade。

# 4) 数据库迁移（补 students.grade、建 email_records、演示账号设年级）
migrate_v2.ensure_migrated()

# 5) 将 app 模块命名空间中的 RegistrationService 替换为 V2 版本，
#    再重新调用 create_app()，使路由实际使用 V2 报名服务。
import app as app_module

app_module.RegistrationService = V2RegistrationService
app = app_module.create_app()

# 6) 把年级标签与“邮件记录页”开关注入模板上下文
@app.context_processor
def inject_grade_helpers():
    return {"grade_label": GRADE_LABEL, "has_emails": True}


# 7) change-v2 新增：邮件记录查看页（不改动 app.py 原有路由）
@app.route("/emails")
def emails():
    # 学生看自己的邮件记录，管理员看全部
    if session.get("role") == "admin":
        items = list_email_records()
    else:
        items = list_email_records(student_id=session.get("student_id", "S001"))
    return render_template("emails.html", emails=items)


if __name__ == "__main__":
    app_module.seed_demo_data()
    app.run(host="127.0.0.1", port=5001, debug=True)
