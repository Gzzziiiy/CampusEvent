实验二 关键设计任务说明书（对应指导书 3.3 节）

项目代号：CampusEvent
项目成员：郭子雨（学号 242806010125）
对应版本：baseline-v1
说明：本文档中的设计材料由 AI 生成初稿，经学生逐项核对与修改后形成；文中标注“【学生填写】”的部分必须由学生本人完成，标注“【评审填写】”的部分必须由评审同学完成，不得由 AI 代填。



一、设计任务 A：识别职责与绘制类图

（一）任务要求

从需求中识别领域对象、业务服务、关联关系与依赖方向。指导书建议至少考虑 Activity、Student、Registration、RegistrationService、RegistrationPolicy、NotificationService 等概念，上述名称为启发性参考，不是唯一标准答案。

（二）职责划分结果

本设计采用六类核心概念，并增加一个轻量级事件分发器承担通知解耦职责。各概念职责如下：

Student（学生）：表示参与报名的学生，保存学号与姓名，不处理业务逻辑。
Activity（活动）：表示校园活动，保存名称、类别、开始时间、地点、容量与报名方式，不负责判断报名是否合法。
Registration（报名记录）：表示一次报名的事实，保存报名编号、活动编号、学生编号、状态与两个时间戳，状态仅取待审核、已通过、已拒绝、已取消四种枚举值。
Message（站内消息）：表示通知结果，保存接收学生、关联活动、内容、已读标记与事件键。
RegistrationService（报名业务服务）：集中处理报名、批准、拒绝、取消等业务规则；负责公共规则检查，并依赖报名策略抽象决定初始状态。
RegistrationPolicy（报名策略抽象）：定义报名规则的稳定接口，仅提供 decide_status() 方法。
DirectPolicy 与 ReviewPolicy：分别为直接报名与审核报名的具体实现，只决定状态，不处理公共规则。
EventDispatcher（事件分发器）与 MessageNotifier（通知观察者）：接收报名业务发布的事件，将站内消息写入职责交给 MessageNotifier，替代 NotificationService 的具体实现。
ActivityService（活动服务）：负责活动创建、编辑、删除与统计。

（三）UML 类图（文字版，可直接粘贴至 Word）

类图节点与关系说明如下：

1. Student 与 Registration：一对多关联。一个学生可有多条报名记录，一条报名记录只属于一个学生。
2. Activity 与 Registration：一对多关联。一个活动可有多条报名记录，一条报名记录只属于一个活动。
3. RegistrationService 与 RegistrationPolicy：依赖关系，箭头由 RegistrationService 指向 RegistrationPolicy 抽象。RegistrationService 不依赖 DirectPolicy 或 ReviewPolicy 具体类。
4. DirectPolicy、ReviewPolicy 与 RegistrationPolicy：泛化关系，两种具体策略继承同一抽象。
5. RegistrationService 与 EventDispatcher：依赖关系。报名业务只调用 publish() 发布事件，不直接写消息。
6. EventDispatcher 与 MessageNotifier：订阅关系。通知观察者注册到分发器，由分发器在事件发生时回调。
7. MessageNotifier 与 Message：创建关系。观察者负责写入 Message，且写入时以事件键作为唯一约束。
8. ActivityService 与 Activity：创建、修改、软删除关系。
9. Repository 与 Activity、Registration、Message：持久化访问关系，三个领域对象均通过 Repository 存取。

类图的 Mermaid 源码保存在 docs/DESIGN.md 第 2 节，答辩时可使用渲染后的图片；上述文字版可直接作为 Word 报告中的类图说明。

【学生填写】我对类图做出的修改及理由（至少一条）：
修改内容：
修改理由：



二、设计任务 B：使用策略模式表达变化的报名规则

（一）任务要求

为报名规则定义稳定抽象，让直接报名和审核报名作为不同实现；RegistrationService 应尽量依赖抽象，不得在主流程中硬编码大量活动类型判断；学生需说明名额检查属于公共规则还是策略责任，并给出理由。

（二）设计实现

报名策略抽象为 RegistrationPolicy，包含类型标识 type_code、是否需要立即占用名额的标志 requires_capacity，以及唯一行为方法 decide_status()。DirectPolicy 返回已通过状态并将 requires_capacity 设为真；ReviewPolicy 返回待审核状态并将 requires_capacity 设为假。两种策略在模块初始化时注册到策略字典 POLICIES，RegistrationService 通过活动上的 policy_type 取得策略实例，主流程中不存在按活动类型展开的条件分支。

（三）名额检查的归属与理由

本设计将名额检查判定为公共规则，放在 RegistrationService 中执行，不放入策略内部。理由有三点：

第一，名额上限是所有报名方式都必须满足的约束，直接报名和审核报名均不得突破容量，属于跨策略的共同规则；若放入各策略内部，两种策略都要重复实现同一判断，容易产生不一致。
第二，不同策略占用名额的时机不同。直接报名在创建报名时立即占用名额；审核报名在提交时不占名额，仅在管理员批准时再次检查名额。若把名额判断放进策略，审批阶段仍需由业务服务再检查一次，造成职责分散。
第三，开闭原则要求新增报名方式时不修改已有代码。若名额检查写在策略里，新增第三种报名方式（例如抽签报名）时容易遗漏该检查；放在公共流程中，新策略只需声明 requires_capacity，公共检查自动生效。

（四）扩展方式

若新增抽签报名策略，只需新建 LotteryPolicy 继承 RegistrationPolicy，实现 decide_status()，并在 POLICIES 字典中注册。RegistrationService 的代码无需修改，体现对扩展开放、对修改关闭。

【学生填写】我对策略划分做出的修改及理由：
修改内容：
修改理由：



三、设计任务 C：解耦报名业务与通知机制

（一）任务要求

将报名事件与站内通知写入解耦，可采用观察者模式或清晰的事件分发结构，无须引入消息队列；需解释通知失败是否影响报名事务，以及如何避免重复通知。

（二）设计实现

报名业务在状态变更后发布 DomainEvent，事件包含类型、报名编号、活动编号、学生编号、状态与活动标题。EventDispatcher 维护事件类型到处理函数的映射，负责调用订阅者。MessageNotifier 作为观察者订阅四类事件：报名创建、批准、拒绝、取消，只负责按模板生成通知内容并写入 Message。报名业务代码不出现任何数据库消息写入语句。

（三）通知失败的事务边界

通知失败不影响已经合法提交的报名事务。EventDispatcher 在调用观察者时捕获异常，并将失败原因写入 notification_failures 表留痕；报名记录的状态变更在此之前已经提交，不会因通知失败而回滚。该设计依据附录 B 规则 6：通知失败应留痕，但不得导致已经合法提交的报名记录无声消失。代价是可能出现“报名成功但通知缺失”的情况，可通过查询失败痕迹表人工补发，本设计如实记录该局限。

（四）重复通知的避免

消息表为 event_key 字段设置唯一约束，event_key 由事件类型与报名编号拼接而成。同一报名事件的重复发布会因唯一键冲突被拒绝，从而在数据库层面保证不产生重复通知。通知观察者不自行判断重复，避免业务与通知两侧同时维护去重逻辑。

【学生填写】我对通知机制做出的修改及理由：
修改内容：
修改理由：



四、设计任务 D：审查设计材料

（一）任务要求

AI 生成代码前，学生必须使用 AI 生成需求用例图或用例说明、UML 类图、关键交互时序图（至少报名与审批各一张）、设计原则说明；由其他学生评审这些设计材料通过后，评审学生必须签名确认，才能进入 AI 实现阶段。

（二）材料完成情况对照

需求用例说明：见 docs/DESIGN.md 第 1 节，共列出七个用例，覆盖浏览、报名、审批、取消、管理与通知查看。
UML 类图：见 docs/DESIGN.md 第 2 节及本说明书第一节文字版。
报名时序图：见 docs/DESIGN.md 第 3.1 节，描述直接报名的公共规则检查、状态确定、事件发布与通知写入。
审批时序图：见 docs/DESIGN.md 第 3.2 节，描述批准时的名额复检分支与通知写入。
设计原则说明：见 docs/DESIGN.md 第 4 节，逐项列出单一职责、开闭、依赖倒置、接口隔离与里氏替换原则的对应实现。
设计取舍说明：见 docs/DESIGN.md 第 5 节。

（三）评审与签名流程

第一步，AI 生成上述材料初稿；第二步，学生逐项核对需求覆盖情况，并在 docs/DESIGN_REVIEW.md 第二节记录本人对初稿的修改及理由；第三步，将材料提交给另一位同学评审；第四步，评审同学逐项填写 docs/DESIGN_REVIEW.md 第三节的检查表并签名；第五步，评审通过后，学生才进入 AI 编码阶段。

（四）Git 证据

提交 ccaf329 只包含 SRS、设计说明书与评审表，不包含任何源代码文件；提交 6de8b84 才包含 app.py、service.py 等实现文件。通过 git log 与 git show 可核验“先设计、后实现”的顺序。该顺序由学生在第二阶段的需求变更中延续，即先提交影响分析，再提交变更代码。

【评审填写】评审人姓名：
【评审填写】评审人学号：
【评审填写】评审结论（通过／需修改后复审）：
【评审填写】评审人签名：
【评审填写】评审日期：
