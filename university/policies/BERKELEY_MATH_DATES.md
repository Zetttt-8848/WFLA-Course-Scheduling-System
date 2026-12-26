# Berkeley MATH 53、54 逐个子班核日

2026-12-26 在 [P69 的四个公开面板](BERKELEY_DISCUSSIONS.md)找到 60 个子班链接，经逐班读取 Class Search 课程页，实际比对主站子班 CCN、课程、班别、组件、授课模式、星期、钟点、地点、课程链接、限额和候补上限。60/60 相符，每页都写 4 个课程学分、2026-08-26 至 12-11。学分按课程只算一次。这里的日期均有子班本身依据，无需从主班外推。

[子班投影](berkeley-math-dates.json)按 CCN 保存每页 UTC 读取时间、SHA-256、两端日期及供交叉检查的最小字段。`meetings()` 返回 4 主班及 60 子班。`enhanced()` 把这 64 项放回 P69 的合并结果。二者给相关班次提供 `date_source`、`date_retrieved`、`first`、`last`、`regular_dates` 和 `candidate_dates`。

- `regular_dates` 以 [Berkeley 校历](https://www.registrar.berkeley.edu/wp-content/uploads/UCB_AcademicCalendar_2026-27_a11y.pdf#page=1)的教学日为界，排除假日和复习周。MWF 有 40 个候选日，TR 有 28 个，64 个班次共 2,536 个候选班日。
- `candidate_dates` 再按 [54 课程日历](https://math.berkeley.edu/~kwohm/Calendar54-FA26.html)和[大纲](https://math.berkeley.edu/~kwohm/Syllabus54-FA26.html)扣除 8 月 26 日、9 月 30 日、11 月 4 日的讨论，保留当天讲授计划，合计 2,440 个候选班日。53 的两讲授、28 讨论尚缺逐日停课信息，沿用校历候选值。没有据此断言实际到课或场地一定开放。
- `quizzes()` 按 54 名下的 32 个讨论班映射 10 次随堂测验，给出 320 个班日内的可能窗口，每次标示约 15 分钟。保留原有测验日及课程来源，具体开始时刻未知。没有增加新的预约、用房冲突或重复课时。主考期末和讲授期中见 `berkeley_discussions.fixed_exams()`。

```powershell
python -B -m university.policies.berkeley_math_dates
python -B -m pytest -q university/policies/test_berkeley_math_dates.py
```

若需获取新版本，按 [P69 的两步公开链接复核](BERKELEY_DISCUSSIONS.md)生成新的本地投影。日期检查不调用登录系统。
