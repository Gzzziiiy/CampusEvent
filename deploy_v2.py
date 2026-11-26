"""实验二 change-v2 云服务器部署脚本（新增，不改动 deploy_to_server.py）。

在 baseline-v1 已部署的基础上，追加 change-v2 新增文件，并把
gunicorn 入口由 app:app 切换为 app_v2:app（网址/端口不变）。

用法：
    set CAMPUSEVENT_SSH_PWD=你的服务器密码
    python deploy_v2.py
"""

import os
import sys
import time

import paramiko

HOST = "121.43.32.48"
USER = "root"
PORT = 22
REMOTE_DIR = "/opt/campusevent"
SERVICE = "campusevent"
APP_PORT = 8001

# change-v2 需要上传的文件（原有文件 + 新增文件）
LOCAL_FILES = [
    # 原有（保持不变，重新上传以保证最新）
    "app.py", "domain.py", "repository.py", "service.py", "requirements.txt",
    "templates/base.html", "templates/index.html", "templates/detail.html",
    "templates/admin.html", "templates/messages.html", "templates/edit.html",
    "static/style.css",
    # change-v2 新增
    "app_v2.py", "service_v2.py", "migrate_v2.py",
]

SYSTEMD_UNIT = f"""[Unit]
Description=CampusEvent Flask App (change-v2)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
Environment="CAMPUSEVENT_DB={REMOTE_DIR}/campus.db"
Environment="CAMPUSEVENT_SECRET=campusevent-demo-secret-2026"
ExecStart={REMOTE_DIR}/.venv/bin/gunicorn -w 2 -b 0.0.0.0:{APP_PORT} app_v2:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

# 迁移 + 种子数据（app_v2 导入时已自动迁移，这里只跑种子）
SEED_CODE = (
    "import sys; sys.path.insert(0, '%s'); "
    "import app_v2; "
    "import repository as r; print('ACTIVITIES', len(r.list_activities()))" % REMOTE_DIR
)


def run_ssh(ssh, cmd, timeout=120, show=True):
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    code = stdout.channel.recv_exit_status()
    if show:
        tag = "OK " if code == 0 else "ERR"
        print(f"[{tag}] {cmd[:90]}  ->  {out.strip()[:160] or err.strip()[:160]}")
    if code != 0:
        print(f"      完整错误: {err.strip()[:500]}")
    return code, out, err


def main():
    password = os.environ.get("CAMPUSEVENT_SSH_PWD")
    if not password:
        print("错误：请先设置环境变量 CAMPUSEVENT_SSH_PWD 为服务器 root 密码")
        sys.exit(1)

    base = os.path.dirname(os.path.abspath(__file__))
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f"连接 {USER}@{HOST}:{PORT} ...")
    ssh.connect(HOST, port=PORT, username=USER, password=password, timeout=30)
    print("SSH 连接成功\n")

    try:
        # 1. 上传源码（含新增文件）
        print("--- 1. 上传源码（含 change-v2 新增文件）---")
        sftp = ssh.open_sftp()
        for rel in LOCAL_FILES:
            local = os.path.join(base, rel.replace("/", os.sep))
            remote = f"{REMOTE_DIR}/{rel}"
            if not os.path.exists(local):
                print(f"[MISS] 本地缺少 {rel}")
                continue
            sftp.put(local, remote)
            print(f"[PUT ] {rel}")
        sftp.close()

        # 2. 运行迁移（app_v2 导入时自动执行 migrate_v2.ensure_migrated）
        print("\n--- 2. 初始化演示数据并迁移 ---")
        run_ssh(
            ssh,
            f"cd {REMOTE_DIR} && CAMPUSEVENT_DB={REMOTE_DIR}/campus.db "
            f"{REMOTE_DIR}/.venv/bin/python -c \"{SEED_CODE}\"",
            timeout=120,
        )

        # 3. 更新 systemd 服务（入口改为 app_v2:app）
        print("\n--- 3. 更新 systemd 服务 ---")
        sftp = ssh.open_sftp()
        unit_path = "/tmp/campusevent.service"
        with sftp.open(unit_path, "w") as f:
            f.write(SYSTEMD_UNIT)
        sftp.close()
        run_ssh(ssh, f"mv {unit_path} /etc/systemd/system/{SERVICE}.service")
        run_ssh(ssh, "systemctl daemon-reload")
        run_ssh(ssh, f"systemctl restart {SERVICE}")
        time.sleep(3)
        run_ssh(ssh, f"systemctl is-active {SERVICE}")

        # 4. 验证
        print("\n--- 4. 云端本机验证 ---")
        for _ in range(6):
            code, out, _ = run_ssh(ssh, f"curl -s -o /dev/null -w '%{{http_code}}' http://127.0.0.1:{APP_PORT}/", show=False)
            if out.strip() == "200":
                print("[OK ] 云端本机 HTTP 200")
                break
            time.sleep(2)
        else:
            print("[WARN] 云端本机未返回 200，请检查 journalctl -u campusevent")

        run_ssh(ssh, f"journalctl -u {SERVICE} -n 8 --no-pager")

        print("\n" + "=" * 56)
        print(f"change-v2 部署完成！访问地址：http://{HOST}:{APP_PORT}")
        print("现在页面应包含「年级限定直接报名」报名方式选项")
        print("=" * 56)
    finally:
        ssh.close()


if __name__ == "__main__":
    main()
