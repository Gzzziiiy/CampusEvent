# DESIGN.md · 实验二答辩 PPT 视觉约定

## 全局视觉约定

### ① 画布与安全区
- 画布 1280×720；左右 padding 60，上下 padding 56
- 页眉 y 0–72（深蓝顶条 + 章节名）；内容区 y 84–648；页脚 y 668–700
- 封面 / 感谢页可省略页眉页脚，允许全出血

### ② 配色方案（学术风，主蓝克制）
- 主色（顶条/编号/强调）：#1E4FA8
- 藏蓝（深底/章节/重点）：#0E3F8C
- 辅色（卡片底/分隔线）：#E8EFF8 / #F0F5FC
- 中蓝（描边/图表第二色）：#3D7BD9
- 强调色（关键数字/金句）：#D9534F（≤3%）/ #FFC107（≤3%）
- 底色：#FFFFFF / #F7F9FC
- 正文色：主 #1A2230，副 #4A5568，辅助 #8B97A8
- 线框：#D6DCE5

### ③ 字体系统
- 中文：思源黑体（Source Han Sans / Microsoft YaHei 兜底）
- 西文：Arial / Times（封面英文长标题）
- 字号阶梯：封面中文主标 60 / 英文长标题 26 / 章节大字 96 / 页面主标 34 / 卡内小标 26 / 正文 22 / 表格 18 / 页脚 14

### ④ 视觉母题
- 页眉左侧 32×32 圆角蓝色编号方块 + 页面主标；主标下 1px 贯通细线（全篇统一，仅落主标题一处）
- 页脚左"软件工程 · 实验二 · CampusEvent"，右页码

### ⑤ 配图清单（全部为真实实验截图，material 来源，统一 L1 视觉类型：真实系统界面）
| 文件 | 用途 | 生成方式 | 真实内容 | 使用页 |
|---|---|---|---|---|
| live_home.png | 系统主视觉证据 | material | 在线活动列表页 | P11 |
| test_output.png | 测试证据 | material | 12条测试全通过输出 | P9 |
| case_c1.png | 验收证据 | material | 创建活动 | P10 |
| case_c2.png | 验收证据 | material | 报名成功 | P10 |
| case_c4.png | 验收证据 | material | 名额已满 | P10 |
| case_c5.png | 验收证据 | material | 待审核状态 | P10 |
| case_c6.png | 验收证据 | material | 管理员批准 | P10 |
| admin_pending.png | 部署证据 | material | 管理后台待审核 | P11 |
| messages.png | 通知证据 | material | 站内消息 | P8 |

## 逐页规划

### P1 封面 cover / hero / peak
- 中英标题 + 副标 + 汇报人信息 + 时间；深蓝顶条 + 底部信息条
- 字数约 60；禁止烟花/印章/大字报

### P2 目录 catalog / supporting / valley
- 5 个章节条目，编号 + 标题 + 摘要；左深蓝竖栏 + 右侧条目
- 禁止圆球编号、书法数字

### P3 实验目标与范围 content / supporting / valley
- 前言式长文（≥220字）+ 底部蓝色强调句；讲目标、需求范围、验收依据
- 禁止多卡分栏

### P4 系统架构与分层 content / supporting / valley
- 四层架构：路由层/服务层/领域层/持久层，纵向流程 + 每层职责
- 用 Box 卡片纵向串联 + 箭头；至少 3 类组件

### P5 设计任务A：职责与类图 content / supporting / valley
- 四类领域对象 + 两类服务 + 策略抽象 + 通知者；UML 类图用结构化卡片呈现
- 强调职责分离：实体只存数据，服务才处理规则

### P6 设计任务B：策略模式 content / supporting / peak
- RegistrationPolicy 抽象 + DirectPolicy / ReviewPolicy 两实现，双栏对照
- 核心论证：名额检查属公共规则（3点理由）；底部结论条

### P7 设计任务C：观察者模式 content / supporting / valley
- 事件发布→分发→通知写入 的流程图；说明失败处理与去重
- 流程节点串联 + 底部结论

### P8 先设计后编码的证据链 content / supporting / valley
- 左：Git 提交时间线（ccaf329 design → 6de8b84 feat + baseline-v1）
- 右：评审签名要点 + 站内消息截图（messages.png，通知证据）
- 强调"设计在前、实现在后"可核验

### P9 测试结果 KPI content / hero / peak
- KPI 巨型数字：12 条测试全通过 / 100% 通过率 / C1–C10 全覆盖
- 底部嵌 test_output.png 测试输出截图
- 禁止等宽卡片横排；数字独占行

### P10 学生实操验收截图 content / supporting / valley
- 大图配文：case_c1/c2/c4/c5/c6 五张截图拼贴 + 说明
- 强调学生本人真实操作，与测试记录互相印证

### P11 云端部署 content / supporting / valley
- 大图配文：live_home.png + admin_pending.png；右侧部署要点
- 阿里云 ECS / 8001端口 / gunicorn + systemd / 在线地址

### P12 结果分析与反思 content / supporting / valley
- 三栏：设计收益 / 局限 / 反思；每卡有结论句
- 强调开闭原则体现、AI输出需验证、验收条件先量化

### P13 感谢页 ending / hero / peak
- 延续封面顶条体系；"感谢各位老师批评指正" + 汇报人
- 禁止烟花金装饰
