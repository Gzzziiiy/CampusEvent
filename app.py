"""实验二 CampusEvent：Flask 入口与路由。"""

import os
from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, flash, session

import repository as repo
from domain import (
    STATUS_LABELS, POLICY_LABELS, VALID_POLICIES,
    STATUS_PENDING, STATUS_APPROVED,
)
from service import ActivityService, RegistrationService, EventDispatcher


def create_app():
    app = Flask(__name__)
    app.secret_key = os.environ.get("CAMPUSEVENT_SECRET", "campusevent-demo-secret")
    repo.init_db()

    dispatcher = EventDispatcher()
    activity_service = ActivityService()
    registration_service = RegistrationService(dispatcher)
    app.extensions["activity_service"] = activity_service
    app.extensions["registration_service"] = registration_service

    def current_student():
        return session.get("student_id", "S001")

    @app.context_processor
    def inject_helpers():
        return {
            "status_labels": STATUS_LABELS,
            "policy_labels": POLICY_LABELS,
            "current_student": current_student(),
            "is_admin": session.get("role") == "admin",
        }

    @app.route("/")
    def index():
        keyword = request.args.get("keyword", "").strip()
        activities = repo.list_activities(keyword)
        items = []
        for a in activities:
            stats = activity_service.stats(a["activity_id"])
            registered = repo.list_registrations(
                activity_id=a["activity_id"], student_id=current_student(),
                statuses=(STATUS_PENDING, STATUS_APPROVED),
            )
            items.append({
                "activity": a,
                "stats": stats,
                "my_status": registered[0]["status"] if registered else "",
            })
        return render_template("index.html", items=items, keyword=keyword)

    @app.route("/switch", methods=["POST"])
    def switch_role():
        role = request.form.get("role")
        if role == "admin":
            session["role"] = "admin"
        else:
            session.pop("role", None)
            session["student_id"] = request.form.get("student_id", "S001")
        flash("已切换身份")
        return redirect(url_for("index"))

    @app.route("/activity/<activity_id>")
    def activity_detail(activity_id):
        activity = repo.get_activity(activity_id)
        if not activity or activity["deleted"]:
            flash("活动不存在")
            return redirect(url_for("index"))
        registrations = repo.list_registrations(activity_id=activity_id)
        mine = [r for r in registrations if r["student_id"] == current_student()]
        return render_template(
            "detail.html",
            activity=activity,
            stats=activity_service.stats(activity_id),
            mine=mine[0] if mine else None,
        )

    @app.route("/activity/<activity_id>/register", methods=["POST"])
    def register(activity_id):
        ok, message, _ = registration_service.register(activity_id, current_student())
        flash(message, "ok" if ok else "error")
        return redirect(url_for("activity_detail", activity_id=activity_id))

    @app.route("/registration/<registration_id>/cancel", methods=["POST"])
    def cancel(registration_id):
        ok, message = registration_service.cancel(registration_id, current_student())
        flash(message, "ok" if ok else "error")
        return redirect(url_for("index"))

    @app.route("/admin")
    def admin():
        if session.get("role") != "admin":
            flash("请先切换到管理员身份")
            return redirect(url_for("index"))
        pending = repo.list_registrations(statuses=(STATUS_PENDING,))
        return render_template("admin.html", pending=pending)

    @app.route("/admin/activity/create", methods=["POST"])
    def create_activity():
        if session.get("role") != "admin":
            flash("无权限操作")
            return redirect(url_for("index"))
        activity, error = activity_service.create(request.form)
        flash("活动创建成功" if activity else error, "ok" if activity else "error")
        return redirect(url_for("index"))

    @app.route("/admin/activity/<activity_id>/edit", methods=["GET", "POST"])
    def edit_activity(activity_id):
        if session.get("role") != "admin":
            flash("无权限操作")
            return redirect(url_for("index"))
        activity = repo.get_activity(activity_id)
        if not activity or activity["deleted"]:
            flash("活动不存在")
            return redirect(url_for("index"))
        if request.method == "POST":
            updated, error = activity_service.update(activity_id, request.form)
            flash("活动已更新" if updated else error, "ok" if updated else "error")
            if updated:
                return redirect(url_for("index"))
        return render_template("edit.html", activity=activity)

    @app.route("/admin/activity/<activity_id>/delete", methods=["POST"])
    def delete_activity(activity_id):
        if session.get("role") != "admin":
            flash("无权限操作")
            return redirect(url_for("index"))
        error = activity_service.delete(activity_id)
        flash("活动已删除（软删除）" if not error else error, "ok" if not error else "error")
        return redirect(url_for("index"))

    @app.route("/admin/registration/<registration_id>/<action>", methods=["POST"])
    def review(registration_id, action):
        if session.get("role") != "admin":
            flash("无权限操作")
            return redirect(url_for("index"))
        if action == "approve":
            ok, message = registration_service.approve(registration_id)
        elif action == "reject":
            ok, message = registration_service.reject(registration_id)
        else:
            ok, message = False, "不支持的审批操作"
        flash(message, "ok" if ok else "error")
        return redirect(url_for("admin"))

    @app.route("/messages")
    def messages():
        items = repo.list_messages(current_student())
        return render_template("messages.html", items=items)

    @app.route("/messages/<message_id>/read", methods=["POST"])
    def read_message(message_id):
        repo.mark_message_read(message_id)
        return redirect(url_for("messages"))

    return app


# 演示数据：首次启动时创建一个直接报名活动和一个审核活动，便于现场验收。
def seed_demo_data():
    repo.init_db()
    if repo.list_activities(include_deleted=True):
        return
    start = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M")
    activity_service = ActivityService()
    activity_service.create({
        "title": "软件工程课程设计动员会",
        "category": "课程",
        "start_at": start,
        "location": "教学楼 A101",
        "capacity": "2",
        "policy_type": "direct",
    })
    activity_service.create({
        "title": "校园志愿者招募",
        "category": "实践",
        "start_at": start,
        "location": "学生活动中心",
        "capacity": "2",
        "policy_type": "review",
    })


app = create_app()

if __name__ == "__main__":
    seed_demo_data()
    app.run(host="127.0.0.1", port=5001, debug=True)
