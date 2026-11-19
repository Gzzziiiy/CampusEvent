# CampusEvent 设计文档（baseline-v1）

## 1. 用例说明

| 用例 | 参与者 | 目标 | 主要流程 |
|---|---|---|---|
| UC-01 浏览活动 | 学生 | 找到可报名活动 | 打开列表 → 按名称筛选 → 查看详情与剩余名额 |
| UC-02 直接报名 | 学生 | 立即获得报名结果 | 选择直接报名活动 → 提交 → 系统检查公共规则 → 状态置“已通过” → 生成通知 |
| UC-03 审核报名 | 学生 | 申请参加审核型活动 | 提交 → 状态置“待审核” → 生成通知 |
| UC-04 审批报名 | 管理员 | 决定报名是否通过 | 打开待审核列表 → 批准/拒绝 → 再次检查名额（批准时）→ 更新状态 → 生成通知 |
| UC-05 取消报名 | 学生 | 放弃报名 | 对有效报名点取消 → 状态置“已取消” → 统计同步变化 → 生成通知 |
| UC-06 管理活动 | 管理员 | 发布/删除活动 | 填写表单创建；存在有效报名时拒绝删除，否则软删除 |
| UC-07 查看通知 | 学生 | 了解报名结果 | 打开站内消息列表 → 标记已读 |

## 2. UML 类图

```mermaid
classDiagram
    class Student {
        +student_id: str
        +name: str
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
    class EventDispatcher {
        -handlers: dict
        +subscribe(kind, handler)
        +publish(event)
    }
    class MessageNotifier {
        +__call__(event)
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
    }

    RegistrationPolicy <|-- DirectPolicy
    RegistrationPolicy <|-- ReviewPolicy
    RegistrationService --> RegistrationPolicy : 依赖抽象
    RegistrationService --> EventDispatcher : 发布事件
    EventDispatcher --> MessageNotifier : 通知观察者
    MessageNotifier ..> Message : 写入
    RegistrationService ..> Registration : 创建/改状态
    ActivityService ..> Activity : 创建/删除
    Repository ..> Activity
    Repository ..> Registration
    Repository ..> Message
    Student "1" -- "*" Registration
    Activity "1" -- "*" Registration
```

## 3. 关键交互时序图

### 3.1 直接报名（对应 C2、C4）

```mermaid
sequenceDiagram
    participant S as 学生
    participant V as Flask路由
    participant RS as RegistrationService
    participant P as DirectPolicy
    participant D as EventDispatcher
    participant N as MessageNotifier
    participant R as Repository

    S->>V: POST /activity/<id>/register
    V->>RS: register(activity_id, student_id)
    RS->>R: 查活动、查重复有效报名、查已通过数
    R-->>RS: 无重复且名额充足
    RS->>P: decide_status()
    P-->>RS: approved
    RS->>R: 创建 Registration(approved)
    RS->>D: publish(registration.created)
    D->>N: 通知观察者
    N->>R: 写入 Message(event_key 去重)
    RS-->>V: 报名成功
    V-->>S: 页面显示“已通过”
```

### 3.2 审核批准（对应 C6、C8）

```mermaid
sequenceDiagram
    participant A as 管理员
    participant V as Flask路由
    participant RS as RegistrationService
    participant R as Repository
    participant D as EventDispatcher
    participant N as MessageNotifier
    participant S as 学生

    A->>V: POST /admin/registration/<id>/approve
    V->>RS: approve(registration_id)
    RS->>R: 读取报名，确认状态为 pending
    RS->>R: 再次统计已通过数并与 capacity 比较
    alt 名额已满
        R-->>RS: 已满
        RS-->>V: 批准失败，不修改状态
    else 名额充足
        RS->>R: 状态改为 approved
        RS->>D: publish(registration.approved)
        D->>N: 通知观察者
        N->>R: 写入 Message
        RS-->>V: 已批准
    end
    V-->>A: 显示结果
    S->>V: 查看站内消息
```

## 4. 设计模式应用与设计原则说明

### 4.1 策略模式（报名规则）

`RegistrationPolicy` 是稳定抽象，`DirectPolicy` 与 `ReviewPolicy` 是两种实现。`RegistrationService` 只通过 `get_policy(policy_type)` 取得策略并调用 `decide_status()`，主流程没有按活动类型硬编码的分支。

**名额检查的位置及理由**：名额、时间、重复报名属于所有策略都必须满足的公共规则，放在 `RegistrationService.register()` 中统一执行；策略只决定“通过还是待审核”。这样新增第三种报名规则（例如抽签报名）时，只需新增策略类并注册到 `POLICIES`，公共规则不会重复实现。策略通过 `requires_capacity` 声明是否需要立即占名额：直接报名为 `True`，审核报名为 `False`（待审核不占名额，批准时再检查）。

### 4.2 观察者模式（通知解耦）

报名业务只发布 `DomainEvent`，不直接写站内消息。`EventDispatcher` 负责分发，`MessageNotifier` 负责写 `Message`。通知失败时由 dispatcher 捕获异常并写入 `notification_failures` 表留痕，但不回滚已提交的报名记录，符合“通知失败不得导致报名无声消失”的规则。`event_key = 事件类型:报名ID` 在数据库层设置唯一约束，防止重复通知。

### 4.3 SOLID 原则对应

| 原则 | 体现 |
|---|---|
| 单一职责 SRP | `ActivityService` 管活动，`RegistrationService` 管报名流程，`MessageNotifier` 只管通知写入 |
| 开闭原则 OCP | 新增报名方式只需增加策略实现并注册，不改 `RegistrationService` 主流程 |
| 依赖倒置 DIP | 业务服务依赖 `RegistrationPolicy` 抽象而非具体类 |
| 接口隔离 ISP | 策略接口只包含 `decide_status()` 一个行为 |
| 里氏替换 LSP | 两种策略均可替换抽象且满足相同契约 |

## 5. 设计取舍与成本

- **收益**：需求变更（如新增报名方式、把站内消息换成邮件）时，主要改动集中在新增类或替换观察者，核心报名流程保持稳定。
- **成本**：类数量比“写一个大函数”多，初学者理解成本上升；事件分发是进程内的，若将来拆成多进程服务需要换成真正的消息队列。
- **一致性选择**：活动删除采用“存在有效报名则拒绝删除 + 其余软删除”，优先保证历史报名可追溯，代价是不能物理清除活动记录。
