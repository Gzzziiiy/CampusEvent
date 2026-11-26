# 验收测试记录（change-v2）

## 运行命令

```powershell
.\env_flask\Scripts\python.exe -m unittest discover -s tests -v
```

实际输出摘要：`Ran 22 tests ... OK`（原有 baseline-v1 的 C1~C10 共 12 条 + change-v2 的 CR1/CR2 共 10 条，全部通过）。

## 一、CR-01 年级限定报名测试

| 用例 | 操作步骤 | 预期结果 | 实际结果 | 是否通过 |
|---|---|---|---|---|
| CR1-01 | 大二学生（S001，grade=2）报名年级限定活动 | 报名通过 | 状态 approved | 通过 |
| CR1-02 | 大三学生（S002，grade=3）报名年级限定活动 | 报名通过 | 状态 approved | 通过 |
| CR1-03 | 大一学生（S003，grade=1）报名年级限定活动 | 拒绝并显示原因 | 提示"仅限大二、大三学生报名" | 通过 |
| CR1-04 | 大四学生（grade=4）报名年级限定活动 | 拒绝并显示原因 | 提示"仅限大二、大三学生报名" | 通过 |
| CR1-05 | 变更后重新运行 C1~C10 | 全部原有用例保持通过 | 12 条原有测试全部 OK | 通过 |

## 二、CR-02 邮件通知测试

| 用例 | 操作步骤 | 预期结果 | 实际结果 | 是否通过 |
|---|---|---|---|---|
| CR2-01 | 直接报名通过 | 站内消息和模拟邮件均有记录 | Message + EmailRecord 均生成 | 通过 |
| CR2-02 | 审核批准或拒绝 | 两种渠道记录对应结果 | 站内消息 + 邮件主题对应"通过/未通过" | 通过 |
| CR2-03 | 模拟邮件发送失败 | 报名状态正确、错误有日志 | 报名保持 approved，EmailRecord status=failed | 通过 |
| CR2-04 | 重复提交同一业务动作 | 不应重复生成多份相同通知 | event_key 唯一，邮件记录不重复 | 通过 |
| CR2-05 | 变更后重新运行 C1~C10 | 原有功能保持通过 | 站内消息逻辑不受邮件观察者影响 | 通过 |

## 三、自动化测试输出（关键片段）

```
test_c1_create_direct_activity ... ok
test_c2_direct_registration_auto_approved_and_notified ... ok
test_c3_duplicate_active_registration_rejected ... ok
test_c4_capacity_limit ... ok
test_c5_review_registration_pending ... ok
test_c6_approve_generates_notification ... ok
test_c7_reject_generates_notification ... ok
test_c8_approval_rechecks_capacity ... ok
test_c9_cancel_updates_status_and_stats ... ok
test_c10_data_persists_after_new_connection ... ok
test_activity_edit_and_guard ... ok
test_web_index_and_messages ... ok
test_cr1_01_grade2_can_register ... ok
test_cr1_02_grade3_can_register ... ok
test_cr1_03_grade1_rejected ... ok
test_cr1_04_grade4_rejected ... ok
test_cr1_05_original_cases_still_pass ... ok
test_cr2_01_direct_registration_email_recorded ... ok
test_cr2_02_review_approve_and_reject_email ... ok
test_cr2_03_email_failure_keeps_registration ... ok
test_cr2_04_no_duplicate_email ... ok
test_cr2_05_original_cases_still_pass ... ok

----------------------------------------------------------------------
Ran 22 tests in 1.452s

OK
```

## 四、验收截图清单

change-v2 的 10 张现场验收截图统一存放于 `docs/screenshots/v2/` 目录：

| 截图文件 | 对应测试 | 内容 |
|---|---|---|
| CR1-01_大二张三报名通过.png | CR1-01 | 大二张三报名年级限定活动，状态"已通过" |
| CR1-02_大三李四报名通过.png | CR1-02 | 大三李四报名年级限定活动，状态"已通过" |
| CR1-03_大一王五报名被拒.png | CR1-03 | 大一王五被拒，提示"仅限大二、大三学生报名" |
| CR2-01_报名通过邮件记录.png | CR2-01 | 学生视角邮件记录，报名结果通知"已发送" |
| CR2-02a_管理员邮件汇总.png | CR2-02 | 管理员视角，多封邮件汇总 |
| CR2-02b_审核通过邮件_管理员.png | CR2-02 | 审核通过邮件（管理员视角） |
| CR2-02c_审核通过邮件_学生.png | CR2-02 | 学生视角，报名审核通过邮件 |
| CR2-03a_邮件失败_报名未回滚.png | CR2-03 | 邮件失败但报名状态"待审核"（未回滚） |
| CR2-03b_邮件发送失败留痕.png | CR2-03 | 邮件记录显示"发送失败" |
| CR2-04_重复报名被拒.png | CR2-04 | 重复报名提示"已存在有效报名，不能重复提交" |
