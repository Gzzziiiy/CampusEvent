# CampusEvent —— 校园活动报名与管理系统

实验二初始版本（baseline-v1）。管理员发布活动，学生浏览并报名，支持“直接报名”与“管理员审核”两种策略，报名与审核结果通过站内消息通知。

技术栈：Python 3 + Flask + SQLite + Jinja2 + 原生 HTML/CSS。

**代码仓库（GitHub）：<https://github.com/Gzzziiiy/CampusEvent>**

**在线访问地址（云服务器）：<http://121.43.32.48:8001>**（阿里云 ECS，7×24 运行；本地运行为 <http://127.0.0.1:5001>）

设计说明见 `docs/DESIGN.md`（含 UML 类图、两张时序图、策略模式与观察者模式说明），需求见 `docs/SRS.md`。

## 一、环境要求

- Python 3.9 及以上（开发环境 3.13）
- Flask 3.x（见 `requirements.txt`）
- 浏览器支持 HTML5 表单即可

## 二、安装与启动

```powershell
cd D:\CampusEvent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

浏览器访问 <http://127.0.0.1:5001>。

本机已复制一份可用虚拟环境到 `env_flask`，可直接执行：

```powershell
.\env_flask\Scripts\python.exe app.py
```

首次启动自动建表。若需演示数据，执行：

```powershell
.\env_flask\Scripts\python.exe -c "import app; app.seed_demo_data()"
```

## 三、身份切换

页面右上角可切换：

- 学生 S001 张三 / S002 李四 / S003 王五
- 管理员（进入后可创建活动、审批报名）

## 四、测试

```powershell
.\env_flask\Scripts\python.exe -m unittest discover -s tests -v
```

预期：`Ran 12 tests ... OK`，覆盖 C1~C10 与页面冒烟测试。测试使用临时数据库，不影响正式数据。

## 五、目录结构

```
CampusEvent/
├── app.py                  # Flask 路由与入口
├── domain.py               # 领域对象与枚举
├── repository.py           # SQLite 持久化
├── service.py              # 业务服务：策略模式 + 事件通知
├── templates/              # 页面模板
├── static/style.css        # 样式
├── tests/test_app.py       # C1~C10 自动化测试
├── docs/
│   ├── SRS.md              # 初始需求分析
│   ├── DESIGN.md           # 设计文档（类图/时序图/模式说明）
│   ├── 设计任务A-D.md      # 严格对应指导书3.3节四项任务的说明书
│   ├── DESIGN_REVIEW.md    # 设计评审与签名表
│   ├── TEST_RECORD.md      # 验收记录
│   └── CHANGE_ANALYSIS_TEMPLATE.md
├── AI_DEV_LOG.md           # AI 协作记录
├── deploy_to_server.py     # 云服务器一键部署脚本
├── requirements.txt
└── README.md
```

## 六、关键规则

- 名额按“已通过”报名计算，待审核不占名额；批准时再次检查名额。
- 同一学生对同一活动不得存在重复有效报名；取消/拒绝保留历史，允许再次申请。
- 活动已开始后不可报名。
- 存在有效报名的活动不允许删除；其余活动执行软删除。
- 通知失败写入 `notification_failures` 留痕，不影响报名结果。

## 七、Git 版本与“先设计后实现”证据

提交历史按“设计在前、实现在后”拆开，可用 `git log` 直接核验：

```
6de8b84 feat: 按已评审设计实现CampusEvent并通过C1-C10与编辑功能
ccaf329 design: 先完成CampusEvent设计材料(SRS/类图/时序图/模式决策)待评审
```

- `git show ccaf329 --stat`：只包含 `docs/SRS.md`、`docs/DESIGN.md`、`docs/DESIGN_REVIEW.md` 等设计材料，**不含任何 .py 代码**，证明先完成设计。
- `git show 6de8b84 --stat`：才包含 `app.py`、`service.py` 等实现文件，证明实现发生在设计之后。
- 设计评审签名见 `docs/DESIGN_REVIEW.md`，需由其他同学填写并签名。
- `baseline-v1`：初始验收版本（指向 `6de8b84`）。
- 需求变更将在 `change-v2` 分支完成，最终打标签 `change-v2`。

## 九、change-v2 需求变更说明

基于教师发布的变更单 CR-01（年级限定报名）与 CR-02（邮件通知），
以“新增文件、不改动既有代码”的方式扩展系统：

| 变更 | 内容 | 实现文件 |
|---|---|---|
| CR-01 | `Student` 增加 `grade` 字段；新增“年级限定直接报名”策略，仅大二、大三可报名 | `migrate_v2.py`、`service_v2.py` |
| CR-02 | 新增模拟邮件通知（`MockEmailSender` + `EmailNotifier`），失败留痕不回滚 | `service_v2.py` |

**启动方式（网址/端口不变，仅 WSGI 入口由 app 改为 app_v2）**：

```powershell
.\env_flask\Scripts\python.exe app_v2.py
```

**change-v2 变更测试（共 22 条：原有 C1~C10 + 新增 CR1/CR2）**：

```powershell
.\env_flask\Scripts\python.exe -m unittest discover -s tests -v
```

预期：`Ran 22 tests ... OK`。

**change-v2 交付材料索引**：

| 材料 | 文件 |
|---|---|
| 需求变更说明（SRS v2） | `docs/SRS_v2.md` |
| 变更设计文档（类图/时序图/用例） | `docs/DESIGN_v2.md` |
| 变更验收测试记录 | `docs/TEST_RECORD_v2.md` |
| 变更实验报告（含 10 张验收截图） | `docs/实验报告_v2.docx` / `实验报告_v2.md` |
| 验收截图说明 | `docs/验收截图说明_v2.md` |
| 现场验收截图（10 张） | `docs/screenshots/v2/` |
| 变更自动化测试 | `tests/test_v2.py`（CR1-01~05、CR2-01~05） |
| 变更部署脚本 | `deploy_v2.py` |

- 原有 `app.py` 入口与 `tests/test_app.py`（C1~C10）保持不变，仍可独立运行。
- 变更在 `change-v2` 分支完成，打标签 `change-v2`；`baseline-v1` 保持不变。



## 八、云服务器部署

访问地址：<http://121.43.32.48:8001>

| 项 | 内容 |
|---|---|
| 云服务器 | 阿里云 ECS，华东1（杭州），2 核 2G，Ubuntu 22.04.5 LTS |
| 公网 IP | 121.43.32.48 |
| 应用目录 | `/opt/campusevent` |
| 端口 | 8001（实验一 StudyTask 占用 8000，两者互不干扰） |
| Python | 3.10.12，依赖装在 `/opt/campusevent/.venv` |
| 运行方式 | gunicorn 2 进程，监听 `0.0.0.0:8001` |
| 服务管理 | systemd 服务名 `campusevent`，开机自启、崩溃自动拉起 |
| 数据库 | `/opt/campusevent/campus.db`，由环境变量 `CAMPUSEVENT_DB` 指定 |

服务管理命令：

```bash
systemctl status campusevent     # 查看状态
systemctl restart campusevent    # 重启
journalctl -u campusevent -f     # 实时日志
```

部署脚本为项目根目录的 `deploy_to_server.py`，通过 SSH/SFTP 自动完成上传源码、安装依赖、初始化演示数据、配置 systemd 与验证。云端已复跑 12 条测试全部通过。前置条件：阿里云安全组入方向放行 TCP 8001（授权对象 0.0.0.0/0）。
