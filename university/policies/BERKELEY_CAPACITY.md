# Berkeley · 表 44 的 27 个容量缺口

2026-12-26 从[表 44 原始课号和时段](BERKELEY_TABLE44.md)出发，按 CCN 逐项核对。`sections()` 的 161 行中，130 行的登记上限在已知名义座位数内，4 行超过该数，15 行缺地点，另 12 行有地点但无一致的名义值。`gaps()` 保留后两组的 27 行和逐班来源。任何一组都没有转为获准用房或可直接加开的资源。

## 约束究竟作用于哪一个数

[Registrar 课程容量规定](https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)及 [SIS 开班指引第 8 页](https://sis.berkeley.edu/sites/default/files/101_how_to_schedule_a_new_course_offering_ja_0.pdf#page=8)分别给出要求。常规情况下，登记上限 ≤ 所申请教室的容量 ≤ 所分配教室的座位数。申请要求也适用于部门用房。门口标示的最大人数可能高于实际座位数。

采用课程录播的高需求关键课，系主任可以向院长书面提出例外。另需防止过度拥挤的方案，例如以过往出勤数据说明风险，或另订有教学安排的分流教室。录播、人数边际、设备记录均不能单独证明已获批。即使获准超额登记，到场人数仍不得超过实际座位。复习考试期间也不保证有分流室。`controls()` 和 `check(limit,seats=…,requested=…,occupants=…,approved_exception=…)` 分列申请、登记和到场检查，未知值不自动通过。

| CCN | 登记上限 | 上次可核名义值 | 差额 | 复核重点 |
|---|---:|---:|---:|---|
| [MATH 54 001](https://classes.berkeley.edu/content/2026-fall-math-54-001-lec-001) 22384 | 835 | 744 | 91 | Wheeler 150，课程有录播 |
| [COMPSCI 61B 001](https://classes.berkeley.edu/content/2026-fall-compsci-61b-001-lec-001) 29179 | 800 | 744 | 56 | Wheeler 150，课程有录播 |
| [61B 118](https://classes.berkeley.edu/content/2026-fall-compsci-61b-118-dis-118) 29410 | 20 | 15 | 5 | [Social Sciences 180](https://odac.berkeley.edu/navigating-cal/classrooms/180-social-sciences) |
| [61B 120L](https://classes.berkeley.edu/content/2026-fall-compsci-61b-120l-lab-120l) 29404 | 20 | 15 | 5 | 同室不同日 |

差额反映材料之间的核查需求。61B 的定时讨论和实验登记人数都为零，真实分组另行安排，不能由这些上限推定实际超额到场或分流许可。

## 有地点的 12 条

`room_checks()` 回查 1,240 行合并表，列出相同房间的其他课号、登记上限及来源。没有将重复使用的登记上限当作室容。

- Physics Building 215 的表内 4 个 7B 讨论与另 12 个 7A 讨论、Physics Building 351 的 6 个 7B 讨论与另 9 个 8B 讨论均列上限 47。未核实房间本身的固定座位、审批或设备条件。
- [Campbell Hall 131](https://classrooms.berkeley.edu/campbell-131)是天文系支持、可录课的部门教室。7B 201B 的登记上限 47，部门页未给座位数。
- 61B 111L 在 Wheeler 120，登记上限 1。[ODAC](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-120)最大 40、标准 45，[RTL](https://classrooms.berkeley.edu/classroom-database/wheeler-0120)列座位 40。三项分别保留，待核实际布置。未用 40 或 45 覆盖旧版缺口。

## 未发布地点的 15 个实验

`unlocated()` 给 15 个 7B 实验逐班时刻与登记上限，每个限额 47。两小时场地段合计每周 1,800 分钟，星期与钟点均不重叠。另有 9 个同季 8B 实验也无地点。不能把讨论教室或 7A、8A 的实验场地按课程相似度借给它们。

仅作敏感性计算。假设固定按典型教学周开课，每班独占一个相同能力的实验室，无其他占用，另计每场结束后的准备时间。`lab_bound(0)` 给 7B 最少 1 个抽象资源，`lab_bound(5)` 为 2 个。若显式 `include_8b=True` 则两种口径为 2 个和 4 个。五分钟是分析参数，未向校方确认。时段按 [SIS 钟点复原规则](BERKELEY_BOOKING.md)处理，周一 16 时四项压力由 22857、22867、22904、22943 的教学与准备时段形成。

`overlap_proof` 给重叠的下界见证，`hypothetical_lane_by_ccn` 用结束在先即可复用的时间区间分组给出同数上界。仅在上述假设下二者一致。资源编号没有绑定真实教室或新增席位，不代表任何实际教室已满足设备、安全、人数或日期条件。

```powershell
python -B -m university.policies.berkeley_capacity
python -B -m pytest -q university/policies/test_berkeley_capacity.py
```
