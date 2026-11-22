# AI_DEV_LOG —— CampusEvent 开发过程记录

> 项目：CampusEvent 校园活动报名与管理系统
> 技术栈：Python 3.13 + Flask 3.1 + SQLite
> 记录人：郭子雨（242806010125）
> 阶段：baseline-v1 初始版本

## 零、设计证据链（回应“不能只丢给 AI 就完成”）

老师要求“先设计、后编码”，证据分三层：

1. **设计材料**：`docs/SRS.md`、`docs/DESIGN.md`（类图、两张时序图、模式决策、设计取舍）。
   AI 只产出初稿，学生逐项核对并修改，修改记录写在 `docs/DESIGN_REVIEW.md` 第二节。
2. **Git 顺序**：`ccaf329 design:` 提交只包含设计文档，不含 `.py`；
   `6de8b84 feat:` 提交才包含实现代码。`git log` 可直接看出先后。
3. **人工评审**：`docs/DESIGN_REVIEW.md` 第三节必须由另一位同学填写检查项并签名，
   这是设计“由学生主导并通过评审”的直接凭证，不能由 AI 代签。

## 一、任务下达方式

采用“先设计、后编码”的两轮式下达：

**第 1 轮提示词（只出设计，禁止写代码）**

> 根据《软件工程实验指导书》实验二的初始需求（P2-F01~F08、C1~C10、附录B），
> 给出用例说明、UML 类图（Mermaid）、报名与审批两张时序图、
> 策略模式与通知解耦的设计方案，并说明名额检查应放在公共规则还是策略中。
> 本轮只输出设计材料，不要写实现代码。

人工审核点：确认类图覆盖 Activity / Student / Registration / RegistrationService /
RegistrationPolicy / NotificationService 职责；确认名额检查属于公共规则；
确认通知失败不得导致报名丢失。

**第 2 轮提示词**

> 按已评审的设计实现代码、测试与项目文档，不得擅自增加需求外功能。

## 二、AI 承担的任务

| 序号 | 任务 | 产出 | 人工介入点 |
|---|---|---|---|
| 1 | 需求拆解 | `docs/SRS.md` | 核对 P2-F01~F08 是否全覆盖 |
| 2 | 设计材料 | `docs/DESIGN.md` 类图、时序图、原则说明 | 决定名额检查位置、删除策略 |
| 3 | 后端实现 | `domain.py` `repository.py` `service.py` | 检查策略抽象与事件解耦是否真正落地 |
| 4 | 前端实现 | `templates/` 与 `static/style.css` | 确认身份切换与审批入口可用 |
| 5 | 自动化测试 | `tests/test_app.py`（C1~C10） | 执行并逐条核对结果 |
| 6 | 说明文档 | `README.md`、本日志 | 补充已知限制与后续变更说明 |

## 三、人工判断记录

| 编号 | 分歧点 | AI 建议 | 我的判定 | 依据 |
|---|---|---|---|---|
| D-01 | 名额检查放哪里 | 放在各策略内 | 放在公共流程，策略用 `requires_capacity` 声明 | 名额是跨策略公共规则，重复实现易不一致 |
| D-02 | 审核报名提交时是否检查名额 | 提交时检查 | 不检查，批准时再检查 | 需求明确“待审核不占用名额” |
| D-03 | 活动删除方式 | 物理删除 | 有有效报名则拒绝删除，否则软删除 | 保证历史报名可追溯 |
| D-04 | 通知失败处理 | 抛异常中断报名 | 捕获异常并留痕，不影响报名事务 | 附录B规则6明确要求 |
| D-05 | 是否引入登录鉴权 | 建议加简单登录 | 不加，使用固定演示账号 | 需求明确无需注册与复杂权限 |

## 四、问题与修复

### 问题 1：事件发布时对象与字典取值不一致

- 现象：运行 C2 等用例报 `TypeError: 'Registration' object is not subscriptable`。
- 根因：`RegistrationService.register()` 传入的是 `Registration` 数据类实例，而 `_emit()` 按字典下标取值。
- 修复：新增 `field()` 辅助函数，同时兼容 dict 与 dataclass。
- 回归：12 条测试全部通过。

### 问题 2：依赖安装网络失败

- 现象：`pip install flask` 报代理 502。
- 处理：复用实验一已装好 Flask 的虚拟环境，复制到 `env_flask`；正式交付仍保留 `requirements.txt`。

## 五、验收结果

| 用例 | 结果 | 说明 |
|---|---|---|
| C1 创建直接报名活动 | 通过 | 活动落库，容量 2 |
| C2 直接报名自动通过并通知 | 通过 | 状态 approved，生成站内消息 |
| C3 重复有效报名 | 通过 | 被拒绝，提示含“重复” |
| C4 名额已满 | 通过 | 第 3 人报名失败，已通过数保持 2 |
| C5 审核报名待审核 | 通过 | 状态 pending，不占名额 |
| C6 批准并通知 | 通过 | 状态 approved，消息含“通过审核” |
| C7 拒绝并通知 | 通过 | 状态 rejected，消息含“未通过审核” |
| C8 批准时满员 | 通过 | 批准失败，状态保持 pending |
| C9 取消报名 | 通过 | 状态 cancelled，待审核统计减 1 |
| C10 重启后数据一致 | 通过 | 新连接查询活动、报名、消息均保留 |

自动化测试输出：`Ran 12 tests in 1.1s / OK`。

## 六、已知限制

- 无真实鉴权，仅演示账号切换。
- 通知为进程内事件分发，不支持跨进程消息队列。
- 活动已有有效报名时，编辑只允许改地点（名称/时间/容量/报名方式被锁定），避免统计与规则不一致。

## 七、云端部署记录

验收通过后，将系统部署至公网，使教师可远程访问，不依赖答辩现场电脑。此步骤复用实验一的阿里云 ECS。

**环境**：阿里云 ECS，华东1（杭州），2 核 2G，Ubuntu 22.04.5 LTS，公网 IP `121.43.32.48`，Python 3.10.12。实验一 StudyTask 已占用 8000 端口，本系统使用独立端口 8001，两者共存于同一台服务器。

**部署过程**（由 AI 编写 `deploy_to_server.py` 通过 SSH/SFTP 自动执行，学生在阿里云控制台提供 root 密码并放行安全组端口）：

| 步骤 | 执行内容 | 结果 |
|---|---|---|
| 1 | SSH 连接 root@121.43.32.48，检查 Python 环境 | 连接成功，Python 3.10.12 |
| 2 | 创建 `/opt/campusevent`，SFTP 上传 12 个源码文件 | 上传成功 |
| 3 | `python3 -m venv .venv` + 阿里云镜像装 `flask gunicorn` | 依赖安装成功 |
| 4 | 设置 `CAMPUSEVENT_DB` 初始化数据库并写入演示数据 | ACTIVITIES 2 |
| 5 | 编写 `/etc/systemd/system/campusevent.service`，`enable --now` | active + enabled |
| 6 | 云端本机 `curl 127.0.0.1:8001` | HTTP 200 |
| 7 | 云端复跑 12 条自动化测试 | Ran 12 tests ... OK |
| 8 | 控制台安全组放行 TCP 8000/8001 | 外网可访问 |

systemd 单元关键配置：

```ini
[Service]
WorkingDirectory=/opt/campusevent
Environment="CAMPUSEVENT_DB=/opt/campusevent/campus.db"
ExecStart=/opt/campusevent/.venv/bin/gunicorn -w 2 -b 0.0.0.0:8001 app:app
Restart=always
RestartSec=3
```

**为什么用 gunicorn + systemd**：`app.run()` 是开发服务器，单进程、无守护，且 debug 模式会暴露源码与调试器；gunicorn 多进程配合 systemd 才具备崩溃自动拉起与开机自启能力，这是"部署"与"本机能跑"的区别。

**为什么换端口而不是复用 8000**：实验一 StudyTask 已通过 8000 端口对外提供访问并写入其实验报告，若停掉会使其在线证据失效。改用 8001 并新增安全组规则，可使两个实验的在线地址同时有效。

**在线访问地址**：<http://121.43.32.48:8001>
