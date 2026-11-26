# CampusEvent 设计文档（change-v2）

---

## 1. 需求变更说明（SRS v2）

### 1.1 CR-01：新增年级限定报名

**变更背景**：学校新增仅面向大二、大三学生的活动类别。

**需求要点**：

- `Activity` 新增"年级限定直接报名"规则（新增一种 `policy_type`）。
- `Student` 新增 `grade` 字段，取值 1~4，分别表示大一至大四。
- 仅 `grade ∈ {2, 3}` 的学生可报名此类活动，其他年级收到明确提示。
- 该规则同时遵守名额限制、活动开始时间、重复报名等公共约束。
- 原有"直接报名"与"审核报名"行为不得改变。

**期望设计**：学生可通过新增独立策略实现，或采用可组合规则设计，但需解释设计选择；尽量不修改 `RegistrationService` 核心流程。

### 1.2 CR-02：新增邮件通知

**变更背景**：管理员希望在站内消息之外，同步向报名学生发送邮件通知。出于教学便利，不接入真实邮件服务器，由 `MockEmailSender` 模拟发送，记录收件人、主题、内容、状态与时间。

**需求要点**：

- 对于"报名通过""审核通过""审核拒绝"事件，原有站内通知继续运行，同时新增模拟邮件发送。
- 邮件发送故障必须记录错误，但不得错误回滚已成功提交的报名。
- 应避免同一业务事件被重复发送两次。

**期望设计**：使用观察者模式或事件通知结构，新增邮件订阅者/处理器，不要求把邮件发送代码直接写入 `RegistrationService`。

---

## 2. 用例说明（v2）

在 baseline-v1 七个用例基础上，新增/调整如下用例：

| 用例            | 参与者 | 目标        | 主要流程                                                | 变更类型   |
| ------------- | --- | --------- | --------------------------------------------------- | ------ |
| UC-01 浏览活动    | 学生  | 找到可报名活动   | 打开列表 → 按名称筛选 → 查看详情与剩余名额                            | 不变     |
| UC-02 直接报名    | 学生  | 立即获得报名结果  | 选择直接报名活动 → 提交 → 检查公共规则 → 状态置"已通过" → 生成通知            | 不变     |
| UC-02a 年级限定报名 | 学生  | 报名年级限定活动  | 选择年级限定活动 → 检查 grade ∈ {2,3} → 通过则进入直接报名流程，否则拒绝并提示原因 | **新增** |
| UC-03 审核报名    | 学生  | 申请参加审核型活动 | 提交 → 状态置"待审核" → 生成通知                                | 不变     |
| UC-04 审批报名    | 管理员 | 决定报名是否通过  | 打开待审核列表 → 批准/拒绝 → 检查名额（批准时）→ 更新状态 → 生成站内消息 + 邮件     | 通知渠道扩展 |
| UC-05 取消报名    | 学生  | 放弃报名      | 对有效报名点取消 → 状态置"已取消" → 生成通知                          | 不变     |
| UC-06 管理活动    | 管理员 | 发布/删除活动   | 填写表单创建；新增"年级限定"报名方式选项                               | 活动字段扩展 |
| UC-07 查看通知    | 学生  | 了解报名结果    | 打开站内消息列表 → 标记已读                                     | 不变     |

---

## 3. UML 类图（v2）

相对 baseline-v1 的变化：

1. `Student` 新增 `+grade: int` 属性。
2. 新增策略 `GradePolicy`（继承 `RegistrationPolicy`），实现年级限定报名规则，内部持有年级合法性判断。
3. 新增通知观察者 `EmailNotifier`，与 `MessageNotifier` 并列，均订阅 `EventDispatcher` 分发的业务事件。
4. 新增模拟邮件发送器 `MockEmailSender`，由 `EmailNotifier` 依赖调用。

```mermaid
classDiagram
    class Student {
        +student_id: str
        +name: str
        +grade: int
    }
    class Activity {
        +activity_id: str
        +title: str
        +category: str
        +start_at: str
        +location: str
        +capacity: int
        +policy_type: str
        +deleted: bool
    }
    class Registration {
        +registration_id: str
        +activity_id: str
        +student_id: str
        +status: str
        +created_at: str
        +updated_at: str
    }
    class Message {
        +message_id: str
        +student_id: str
        +activity_id: str
        +content: str
        +is_read: bool
        +event_key: str
    }
    class EmailRecord {
        +email_id: str
        +student_id: str
        +recipient: str
        +subject: str
        +content: str
        +status: str
        +sent_at: str
        +event_key: str
    }
    class RegistrationPolicy {
        <<abstract>>
        +type_code: str
        +requires_capacity: bool
        +decide_status() str
    }
    class DirectPolicy {
        +decide_status() str
    }
    class ReviewPolicy {
        +decide_status() str
    }
    class GradePolicy {
        +valid_grades: set
        +decide_status() str
    }
    class EventDispatcher {
        -handlers: dict
        +subscribe(kind, handler)
        +publish(event)
    }
    class MessageNotifier {
        +__call__(event)
    }
    class EmailNotifier {
        -sender: MockEmailSender
        +__call__(event)
    }
    class MockEmailSender {
        +send(recipient, subject, content) bool
    }
    class RegistrationService {
        -dispatcher: EventDispatcher
        +register(activity_id, student_id)
        +approve(registration_id)
        +reject(registration_id)
        +cancel(registration_id, student_id)
    }
    class ActivityService {
        +create(form)
        +update(activity_id, form)
        +delete(activity_id)
        +stats(activity_id)
    }
    class Repository {
        +init_db()
        +list_activities()
        +list_registrations()
        +insert_message()
        +insert_email_record()
    }

    RegistrationPolicy <|-- DirectPolicy
    RegistrationPolicy <|-- ReviewPolicy
    RegistrationPolicy <|-- GradePolicy
    RegistrationService --> RegistrationPolicy : 依赖抽象
    RegistrationService --> EventDispatcher : 发布事件
    EventDispatcher --> MessageNotifier : 通知观察者
    EventDispatcher --> EmailNotifier : 通知观察者
    EmailNotifier --> MockEmailSender : 调用发送
    MessageNotifier ..> Message : 写入
    EmailNotifier ..> EmailRecord : 写入
    RegistrationService ..> Registration : 创建/改状态
    ActivityService ..> Activity : 创建/删除
    Repository ..> Activity
    Repository ..> Registration
    Repository ..> Message
    Repository ..> EmailRecord
    Student "1" -- "*" Registration
    Activity "1" -- "*" Registration
```

**类图文字版（可直接粘贴至 Word）**：

1. `Student` 与 `Registration`：一对多关联（baseline-v1 已存在）；`Student` 新增 `grade` 属性。
2. `Activity` 与 `Registration`：一对多关联（不变）。
3. `GradePolicy` 与 `RegistrationPolicy`：新增的泛化关系，`GradePolicy` 继承 `RegistrationPolicy` 抽象。
4. `RegistrationService` 与 `RegistrationPolicy`：依赖关系不变，新增策略不影响核心服务主流程。
5. `EmailNotifier` 与 `EventDispatcher`：新增的订阅关系，邮件观察者注册到同一分发器。
6. `EmailNotifier` 与 `MockEmailSender`：新增的依赖关系，邮件观察者调用模拟发送器。
7. `EmailNotifier` 与 `EmailRecord`：新增的写入关系，观察者写入邮件发送记录。
8. `Repository` 与 `EmailRecord`：新增的持久化访问关系。

---

## 4. 关键交互时序图（v2）

### 4.1 年级限定报名（对应 CR1-01~CR1-04）

```mermaid
sequenceDiagram
    participant S as 学生
    participant V as Flask路由
    participant RS as RegistrationService
    participant P as GradePolicy
    participant D as EventDispatcher
    participant N as MessageNotifier
    participant R as Repository

    S->>V: POST /activity/<id>/register
    V->>RS: register(activity_id, student_id)
    RS->>R: 查活动、查学生 grade、查重复有效报名、查已通过数
    R-->>RS: 返回活动类型与 grade
    RS->>P: decide_status(student_grade)
    alt grade ∈ {2,3}
        P-->>RS: approved（年级合法）
        RS->>R: 创建 Registration(approved)
        RS->>D: publish(registration.created)
        D->>N: 通知观察者（站内 + 邮件）
        N->>R: 写入 Message / EmailRecord(event_key 去重)
        RS-->>V: 报名成功
        V-->>S: 页面显示"已通过"
    else grade ∉ {2,3}
        P-->>RS: rejected（年级不符）
        RS-->>V: 报名失败
        V-->>S: 提示"仅限大二、大三学生报名"
    end
```

### 4.2 审核批准 + 邮件通知（对应 CR2-01、CR2-02）

```mermaid
sequenceDiagram
    participant A as 管理员
    participant V as Flask路由
    participant RS as RegistrationService
    participant R as Repository
    participant D as EventDispatcher
    participant N as MessageNotifier
    participant E as EmailNotifier
    participant M as MockEmailSender

    A->>V: POST /admin/registration/<id>/approve
    V->>RS: approve(registration_id)
    RS->>R: 读取报名，确认状态为 pending
    RS->>R: 再次统计已通过数并与 capacity 比较
    alt 名额已满
        RS-->>V: 批准失败，不修改状态
    else 名额充足
        RS->>R: 状态改为 approved
        RS->>D: publish(registration.approved)
        par 站内通知
            D->>N: 通知观察者
            N->>R: 写入 Message
        and 邮件通知
            D->>E: 通知观察者
            E->>M: send(recipient, subject, content)
            M-->>E: 发送结果
            E->>R: 写入 EmailRecord(状态/时间)
        end
        RS-->>V: 已批准
    end
    V-->>A: 显示结果
```

### 4.3 邮件发送失败（对应 CR2-03）

```mermaid
sequenceDiagram
    participant RS as RegistrationService
    participant D as EventDispatcher
    participant E as EmailNotifier
    participant M as MockEmailSender
    participant R as Repository

    RS->>D: publish(registration.approved)
    D->>E: 通知观察者
    E->>M: send(recipient, subject, content)
    M-->>E: 抛出异常（发送失败）
    E-->>D: 捕获异常，写入错误记录
    D->>R: 写入 EmailRecord(status=failed)
    Note over RS: 报名状态已提交，不因邮件失败回滚
```

---

##
