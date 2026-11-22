"""实验二 CampusEvent 云服务器部署脚本（通过 SSH/SFTP 自动执行）。

用法：
    set CAMPUSEVENT_SSH_PWD=你的服务器密码
    python deploy_to_server.py

部署目标：
    主机 121.43.32.48   目录 /opt/campusevent   端口 8001
    进程由 systemd 托管，服务名 campusevent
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

# 需要上传的本地文件（相对于本脚本所在目录）
LOCAL_FILES = [
    "app.py", "domain.py", "repository.py", "service.py", "requirements.txt",
    "templates/base.html", "templates/index.html", "templates/detail.html",
    "templates/admin.html", "templates/messages.html", "templates/edit.html",
    "static/style.css",
]

SYSTEMD_UNIT = f"""[Unit]
Description=CampusEvent Flask App
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
Environment="CAMPUSEVENT_DB={REMOTE_DIR}/campus.db"
Environment="CAMPUSEVENT_SECRET=campusevent-demo-secret-2026"
ExecStart={REMOTE_DIR}/.venv/bin/gunicorn -w 2 -b 0.0.0.0:{APP_PORT} app:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""

SEED_CODE = (
    "import sys; sys.path.insert(0, '%s'); "
    "import app; app.seed_demo_data(); "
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
        # 1. 环境与目录
        print("--- 1. 准备目录与运行环境 ---")
        run_ssh(ssh, f"mkdir -p {REMOTE_DIR}/templates {REMOTE_DIR}/static")
        run_ssh(ssh, "python3 --version")
        # 实验一已装过 venv/pip，这里做幂等检查
        run_ssh(ssh, "command -v python3 && python3 -m venv --help >/dev/null 2>&1 && echo VENV_OK")
        run_ssh(ssh, f"test -x {REMOTE_DIR}/.venv/bin/gunicorn && echo VENV_EXISTS || echo VENV_MISSING")

        # 2. SFTP 上传源码
        print("\n--- 2. 上传源码 ---")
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

        # 3. 虚拟环境与依赖
        print("\n--- 3. 安装依赖 ---")
        code, _, _ = run_ssh(ssh, f"test -x {REMOTE_DIR}/.venv/bin/gunicorn", show=False)
        if code != 0:
            run_ssh(ssh, f"cd {REMOTE_DIR} && python3 -m venv .venv", timeout=180)
            run_ssh(
                ssh,
                f"{REMOTE_DIR}/.venv/bin/pip install -i https://mirrors.aliyun.com/pypi/simple/ flask gunicorn",
                timeout=300,
            )
        else:
            print("[SKIP] 虚拟环境已存在，跳过依赖安装")

        # 4. 初始化演示数据
        print("\n--- 4. 初始化演示数据 ---")
        run_ssh(
            ssh,
            f"cd {REMOTE_DIR} && CAMPUSEVENT_DB={REMOTE_DIR}/campus.db "
            f"{REMOTE_DIR}/.venv/bin/python -c \"{SEED_CODE}\"",
            timeout=120,
        )

        # 5. systemd 服务
        print("\n--- 5. 配置 systemd 服务 ---")
        sftp = ssh.open_sftp()
        unit_path = "/tmp/campusevent.service"
        with sftp.open(unit_path, "w") as f:
            f.write(SYSTEMD_UNIT)
        sftp.close()
        run_ssh(ssh, f"mv {unit_path} /etc/systemd/system/{SERVICE}.service")
        run_ssh(ssh, "systemctl daemon-reload")
        run_ssh(ssh, f"systemctl enable --now {SERVICE}")
        time.sleep(3)
        run_ssh(ssh, f"systemctl is-active {SERVICE} && systemctl is-enabled {SERVICE}")

        # 6. 本机验证
        print("\n--- 6. 云端本机验证 ---")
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
        print(f"部署完成！访问地址：http://{HOST}:{APP_PORT}")
        print("注意：需确认阿里云安全组已放行 TCP 8001（授权对象 0.0.0.0/0）")
        print("=" * 56)
    finally:
        ssh.close()


if __name__ == "__main__":
    main()
