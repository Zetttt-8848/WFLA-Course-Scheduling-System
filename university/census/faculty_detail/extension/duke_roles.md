# Duke 计算机助教班次与招聘要求

## 2026 秋季已列班次

[COMPSCI 101 课程大纲](https://courses.cs.duke.edu/fall26/compsci101/info.php)给出每周五实验的注册标签、时段、地点与当班助教。学生须参加已注册的一个实验。下表保留每个物理班次列出的本科助教岗位人次，不保留姓名。全按校方美国东部时间。

| 原标签 | 时刻 | 场地 | UTA 人次 |
|---|---|---|---:|
| 01L 与 02L 同列 | 10:05–11:20 | French Sci 2237 | 2 |
| 03L | 11:45–13:00 | Bio Sci 155 | 2 |
| 04L | 11:45–13:00 | Bio Sci 154 | 2 |
| 05L | 13:25–14:40 | LSRC A156 | 2 |
| 06L | 15:05–16:20 | LSRC A156 | 2 |

六个注册标签共五个授课安排。每个 75 分钟，按公布时段全程计共 375 教室分钟，10 岗次、750 助教人分钟，11:45–13:00 同时需 4 个助教岗位。没有按周数扩为学期总量，也没有从人次推断去重人数、合同工时、实际出勤或剩余容量。01L 与 02L 不能重复使用房间和助教。两个连续使用 LSRC A156 的实验相隔 25 分钟。

[Trinity 2026 秋助教政策](https://trinity.duke.edu/undergraduate/academic-policies/undergrad-teaching-assistants)另规定培训、每学期至少一次评估、实验带班需实验室负责人或课程教师监督，讨论班不得借此讲授新内容。监督人是否在场、哪些实验满足条件未核，不能从两人班表推断可以自行开实验。

## 2027 春季需求

[CS 系本科助教招聘表](https://cs.duke.edu/undergraduate/uta)给出下学期 27 条。按[注册处课号说明](https://registrar.duke.edu/registration/course-catalog-schedule-classes/)，仅纳入 100–499 段的 22 条。另 5 条属于 500–699 段，对高阶本科开放的研究生课程，本表不纳入。19 条有职责描述，320D、350L、376 仍待定。`selected_mentions` 表示职责原文出现该活动，空集不代表无需带班。另列以下核对项。

- 173 的周三 18:30 放映与答疑是备选任务，未公布结束时刻。另有希望能偶尔参加的周一、周三 16:40–17:55 课堂。二者都不能固定为全学期必到。
- 230 监考对本人同期有课者有例外。270 答疑注明每周 2，未换算为分钟。
- 290 周四 10:05–11:20 支持项目组，未明述午别，原值单列且不自动接入日历。
- 390 专题招聘条目要求能带讨论班，新助教须面试，估计每周 6–8 小时。没有用此区间填补其他职位。专题号在其他学期或不同班次的职责未核实。

这些春季信息不构成秋季岗位分配、到岗证明或当期工时上限。没有把前一学期培训政策自动转为下一学期的资格结论。

## 复核

秋季课程页直读遇到 TLS 连接中断，只取校方公开索引所示内容。可用 `site:courses.cs.duke.edu/fall26/compsci101/info.php "French Sci" "section" "Lab"` 定位表格。人工去掉最后一列身份，仅保留数目。按表头顺序以竖线分隔的四列可交给 `index_rows`。该部分原始网络摘要为空。离线按两个录入形式交叉检查星期、午别换算、同列班号、重叠房间、助教峰值。`replay` 在线部分只重读 Trinity 与 CS 招聘两张 HTML 表，需 BeautifulSoup。秋季课表保留索引层，以便在线页变更时仍能重放计算。`lab_rows()`、`recruitment_rows()`、`progress_rows()` 分别提供 5、22、2 条记录。

```powershell
python -B -m university.census.faculty_detail.extension.duke_roles check
python -B -m university.census.faculty_detail.extension.duke_roles replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_duke_roles.py
```
