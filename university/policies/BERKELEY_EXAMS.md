# Berkeley 2026 秋季跨课考试与同课异号

2026-12-26 UTC 核对，时刻均采用伯克利当地钟表。来源是学校网页与课程团队当季教学说明。部分课程网站独立托管。`SOURCES` 与每行 `source` 提供出处，滚动首页的后续内容可能换学期。CS 168、CS 189/289A 的具体时段和 CS 186 的提前申请规则按当期公开索引核对。未访问班内平台、选课后台、试卷或学生记录。

## 哪些结论可进入模型

```python
from university.policies import berkeley_exams as exams

events = {item["event_id"]: item for item in exams.fixed_exams()}
for pair in exams.conflicts():
    if not pair["recurring_lecture_overlap"]:
        print(pair["date"], pair["left"], pair["right"], pair["minutes"])
```

`fixed_exams()` 以课程网站为基础，依课号连接当期唯一讲授班。新增 11 个计算机课号的 23 场有明确日期和钟点的主考试。[CS 189/289A](https://eecs189.org/fa26/faq/) 同一场的两种注册代码保留在同一个 `keys` 列表。另接 [P60](BERKELEY_WINDOWS.md) 数学和统计学 16 项。STAT 两门主讲授无 CCN，沿用 [P62](BERKELEY_STAFF.md) 的独立课程标签。共 39 项，包含上课时段内的考试窗口。16 项期末都落在[校方列出的 12 月 14–18 日每日四个时段](https://ue.berkeley.edu/node/699)内。没有根据通用分组表替其他课推算日期。

`conflicts()` 按正时长交集找到 9 对不同课程的主考试重叠，其中 3 对来自平时讲授不冲突的课。

| 日期 | 课程 | 重叠时间 | 分钟 |
|---|---|---|---:|
| 10 月 1 日 | [CS 170](https://cs170.org/policies/) 与 [CS 186](https://cs186berkeley.net/) | 20:00–22:00 | 120 |
| 10 月 15 日 | [CS 70](https://www.eecs70.org/) 与 [STAT 135](https://stat135.berkeley.edu/fall-2026/syllabus.html) | 20:00–21:00 | 60 |
| 11 月 5 日 | CS 170 与 CS 186 | 20:00–21:00 | 60 |

这是场次对，表中仅两组不同的课程对。对照项只检查周讲授，未检查全套讨论、实验、资格与余位。没有共同在读学生人数，也未判断某位学生确有冲突。

[CS 61A](https://cs61a.org/fa26/syllabus/) 与 [CS 161](https://fa26.cs161.org/policies/) 的 12 月 18 日主期末同为 11:30–14:30。任一方换到各自明确公布的备用时段，单看钟点都能避开对方主考试。代码保留主场次，另输出备选时长重叠。没有把备用场次视作获批。CS 161 的一项备选与主时段在 14:30 相接，转场仍需复核。[CS 61C](https://cs61c.org/fa26/exam/) 公布了备选开始时刻，结束未知。[CS 61B](https://fa26.datastructur.es/policies/exams/) 和 [CS 188](https://inst.eecs.berkeley.edu/~cs188/fa26/policies/) 有申请指引，未填造钟点。[CS 168](https://fa26.cs168.io/resources/faqs/) 有两场完整的备选时段。[CS 186](https://cs186berkeley.net/syllabus/) 要求提前两周提出申请。`None` 表示本批缺少可比资料，含 P60 未并入的专门例外。

## 预约和资源

`appointments()` 合并 13 个主预约窗口和 6 个重考窗口。保留公布的日期范围、表单开放日期与时刻。CS 61C 三场主测试各 50 分钟，地点 Moffitt 175。[CS 61A](https://cs61a.org/fa26/) 期中 2 的预约单位为 60 分钟，没有据此填卷面时长。三个重考窗口共用同一候选组，只可重考一次。11 月 5–6 日的早期记录已去重。没有把重考地点不明者算作同一考场。

`window_pairs()` 筛出 6 对同考场服务、不同课程的主窗口交叠，计入明确同中心的重考后为 7 对。窗口跨过 11 月 11 日时保留校历提醒。不能从日期范围、场地标称座位或开表时间推断每一天都开放、可预约时刻或实际超额。

## 可恢复的同课异号

[课程团队说明](https://cs61a.org/cs194-fa26/syllabus/) 明确 CS 194-061A 与 CS 47A 共用讲授和考试。`linked_teaching()` 连接说明明示的 34649 和本期唯一 CS 47A 班号 29112。后一班在原表为 SLF 且无时刻。共同讲授为周五 10:00–11:00，9 月 4 日首次上课，8 月 28 日不上课。34649 院系表结束标签 10:59，差异保留。若做教学事件去重，可将这一课映射到既有的 34649，不能再增一间教室，不能合并名额。两种代码的专业学分归属不同。该课不另设讨论与实验，一小时期末在 P/NP 情形下可免，未提供确切考试时段，未计入上面的 39 项。

`dated_notes()` 另存本期 CS 61A 没有正式编程背景门槛的说明。它不修改 [P64 的目录背景说明](BERKELEY_REQUIREMENTS.md)，也不影响其他先修字段。复核可运行 `python -B -m university.policies.berkeley_exams` 与 `python -B -m pytest -q university/policies/test_berkeley_exams.py`。
