# Berkeley MATH 53、54 的实际联选、班额与期末

2026-12-26 读取[数学系秋季表](https://math.berkeley.edu/courses/course-offerings/fall-2026)给出的四个 Class Search 公开课程链接，核对当日公开的 Associated Sections 和 Final Exam。时间为 Berkeley 当地时间。保留[最小课程投影](berkeley-discussions.json)、主班和联选面板各自的 UTC 检索时间、响应 SHA-256、链接与字段。没有存储人名、评语、名单、HTML 或个体选课记录。期末原始时钟标签来自同次响应中的 Final Exam 面板。此批是学期结束后查询的排课与限额记录，不能据此推算选课期间实际可用席位。

| 主班 | 关联面板 | 主班上限 | 子班数 | 子班上限和 | 讲授室名义席位 | 公布的期末时间与地点 |
|---|---|---:|---:|---:|---:|---|
| [MATH 53 001](https://classes.berkeley.edu/content/2026-fall-math-53-001-lec-001) | [22301](https://classes.berkeley.edu/sections/associated/521119) | 440 | 11 | 440 | 481 | 12-16 15–18 Dwinelle 155 |
| [MATH 53 002](https://classes.berkeley.edu/content/2026-fall-math-53-002-lec-002) | [26344](https://classes.berkeley.edu/sections/associated/521143) | 668 | 17 | 680 | 744 | 12-18 19–22 Wheeler 150 |
| [MATH 54 001](https://classes.berkeley.edu/content/2026-fall-math-54-001-lec-001) | [22384](https://classes.berkeley.edu/sections/associated/521159) | 835 | 20 | 836 | 744 | 12-14 19–22 Wheeler 150 及 Pimentel 1 |
| [MATH 54 002](https://classes.berkeley.edu/content/2026-fall-math-54-002-lec-002) | [22385](https://classes.berkeley.edu/sections/associated/521160) | 479 | 12 | 480 | 481 | 12-14 08–11 Dwinelle 155 及 Birge 50 |

## 约束与边界

- [数学系规则](https://math.berkeley.edu/courses/enrollment)要求选一个讲授和一个对应讨论。二者均须有位，考试也参加冲突核查。候补每天四次处理，切换至满员讨论可能使整门课变成候补。`options()` 的 60 对按校方关联面板逐个生成。[SIS 说明](https://sis.berkeley.edu/sites/default/files/113_understanding_class_types_and_associated_class_numbers_ja.pdf)允许多个主班共享小班，也允许分组限制。没有用班别首位推断联选，53 的 107、214、215 等未见于对应面板，保留缺号。
- 每人占用主班和其所选讨论各一席，只计一次 4 学分。主班、讨论、候补各自保留上限。`balances()` 的 `registration_bound` 是主子班同时约束下的单课登记上界。`if_all_in_person_bound` 增加全员同时到教室的假设。[54 大纲](https://math.berkeley.edu/~kwohm/Syllabus54-FA26.html)鼓励出勤，兼有录像，未强制每堂到场。22384 的登记上限比 [Wheeler 150](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-150-auditorium) 多 91，不能直接断言实际超员、许可扩容或有 91 人改上网课。
- `meetings()` 返回 4 个有日期的主班和 60 个有星期、时间、地点但面板没有日期的讨论。`section_limit` 是本批公开上限，`historical_limit` 保留较早的索引。约 5 至 6 个月前索引的 12 个讨论与本批 CCN、时段、地点逐项一致，其中 23485、25447 的限额由 40 变为 45。54 两讲授早期限额为 640、480。索引年龄来自搜索结果的相对标签，未推断确切变动日。`room_end` 按[登记时钟规则](BERKELEY_BOOKING.md)对 :59 / :29 作场地边界还原。
- `enhanced()` 在 [P67](BERKELEY_GATEWAY.md) 的 1,180 行基础上为 4 条既有记录增加校方核验，加入 60 个新班次，共 1,240 行、1,226 个不同 CCN。原讲授教师匿名键仅保留在原 CCN。原材料没有给出讨论负责人实际可用时段、可调用替补或场地审批。讲授与讨论涉及 23 间教室，每个名义上限均有 `room_source` 链接。
- `fixed_exams()` 只含这两门课，返回 4 场期末及原[54 的 4 条随堂期中窗口](BERKELEY_WINDOWS.md)。与旧层合并时按课号、讲授 CCN、日期和角色去重。54 两场期末时间与大纲一致。本批补两个考场清单，含校方另列的 [Birge 50](https://odac.berkeley.edu/navigating-berkeley/classrooms/birge-50)。考场各自分流人数、考试座距和 53 期中尚未确认。不得给每人同时占用两个考场。

## 复核

```powershell
python -B -m university.policies.berkeley_discussions
python -B -m pytest -q university/policies/test_berkeley_discussions.py
# 仅在校方继续允许公开读取时另取新版本，需 Beautiful Soup 4
python -B -m university.policies.berkeley_discussions_source --fetch-dir tmp/math-new
# 可选，按主面板明列的子班链接逐个查日期
python -B -m university.policies.berkeley_discussions_source --fetch-dir tmp/math-new --child-dates
```

读取器复用[现有公开页面解析器](../census/faculty_detail/extension/berkeley_sections.py)。未访问站内搜索、受限页面或登录系统。以响应摘要核验相同来源，再对照投影字段。课程页更新后应保留新版本的检索日期，不能把新值倒填为旧时状态。
