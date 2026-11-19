# CampusEvent —— 校园活动报名与管理系统

实验二初始版本（baseline-v1）。管理员发布活动，学生浏览并报名，支持“直接报名”与“管理员审核”两种策略，报名与审核结果通过站内消息通知。

技术栈：Python 3 + Flask + SQLite + Jinja2 + 原生 HTML/CSS。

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
