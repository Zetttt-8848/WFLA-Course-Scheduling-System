# P94 · 仅在 UT Austin 秋季课程文件索引出现的 UGS 号

2026-12-26 将 [2026 秋季班号索引](AUSTIN_HB.md) 与[初版印刷表](AUSTIN_PRINT.md) 按学期和注册号比较。UGS 302、303 分别有 3 和 19 个号只见于索引，有 12 和 30 个号只见于印刷本。后者没有据此判为停开。22 个仅见于索引的号中，19 个连向 8 份校方当季文件，3 个外部链接内容未核。14 个号找到主课时刻，其中 13 个也有主课地点。

| 注册号和来源 | 可核的时地 | 待复核 |
|---|---|---|
| [67851、67852、67853](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17370043/)第 1 页 | 周一三 11:00–11:50 BUR 134。周五 BUR 228 三个讨论依班号分别为 12:00、11:00、13:00，各 50 分钟 | 班号并非按时刻顺序，无教室释放边界、席位和报名资格证明 |
| [68572、68573、68574](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17375408/)第 1 页 | 周一三 14–15 时 SZB 3.814，周五 MEZ 2.122 有 14、15、16 时三个起点 | 未将起点按班号强行对应，结束时刻未核 |
| [69181 至 69187 中六号](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17363629/)第 1 页 | 周二四 09:30–11:00 CAL 100，每周五另有分节 | 不含索引未列的 69185。周五缺时地 |
| [68034](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364071/)第 1 页 | 周二四 09:30–11:00 BUR 108 | 未确认其他组件 |
| [67849](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17401158/)第 1 页 | 周一三 13:00–14:30 | 可能因外出活动延长或减少周课次，保留日期投影和警示 |
| [68542、68543、68544](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364696/)第 2 页 | 周一三和周五讨论 | 未核完整起止 |
| [67474](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17371174/)第 8 页、[67504](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17361863/) | 67474 的期末为 12 月 10 日 08–10 时，与 [CS 312](AUSTIN_CS312.md) 发生 09–10 时重叠 | 两个常规班次未核完整时地，67474 的期末单独返回，不计入 [P92](AUSTIN_FINALS.md) 旧口径 |

`austin_signature.records()` 提供逐班来源和日期投影，不自动注入原有可选班。`crosswalk(rows,docs)` 输入完整 P82 及 P87 本地投影，返回 64 条不对称记录。`final()` 为单独核验的 67474 期末。设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 后运行 `python -m pytest -q university/policies/test_austin_signature.py` 可复核分母、时间映射、缺失处理与考试重叠。
