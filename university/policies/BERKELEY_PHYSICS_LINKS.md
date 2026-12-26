# Berkeley 表 44 · 物理联选可辨识范围与四课考试

2026-12-26 核对 2026 秋季 PHYSICS 7B、COMPSCI 61B、MATH 53 和 MATH 54。沿用[物理班级登记边际](../census/faculty_detail/extension/berkeley_physics.md)和[数学与考试表](BERKELEY_DISCUSSIONS.md)。[新增投影](berkeley-linked-finals.json)保留 3 个主班、2 个反向面板的校方链接、检索时刻、响应 SHA-256、考试字段或关联 CCN。没有个体数据。

## 先查官方规则

[7B 001](https://classes.berkeley.edu/content/2026-fall-physics-7b-001-lec-001) 与 [002](https://classes.berkeley.edu/content/2026-fall-physics-7b-002-lec-002) 当期说明要求从 LAB 登记，自动附对应的 DIS、LEC，禁止错搭、换班。前两周不到讨论、实验有退课风险。校方举例 104A → 104B → 001。通用[物理系 FAQ](https://physics.berkeley.edu/academics/enrollment)的操作次序不同，故按当期班次保留两个口径。该 FAQ 也要求满足先修，并明确主次班均不得冲突。课程同时修读 MATH 53 的许可见[校方课程目录](https://undergraduate.catalog.berkeley.edu/courses/1184921)。

再核 [104A 的反向面板](https://classes.berkeley.edu/sections/associated/523019)和 [201A 的反向面板](https://classes.berkeley.edu/sections/associated/523022)。二者分别返回整个讲授组除本班的其余 8、22 个班号，含全部 4、11 个讨论。`reverse_checks()` 因而不能从面板单独确认某个实验的唯一讨论。

## 哪些配对有额外证据

`matchings()` 作一项有条件的核对。假定每个 LAB 固定附一个 DIS，所有人都按这个规则登记，边际同一口径、没有特殊拆组。两组内 LAB 与 DIS 数相等、每班呈非零，且每类登记总数都等于主班。在假设下，每个讨论至少有一个实验对应，故为双射。任何可行边都需登记数相等，属于相同讲授且时段不重叠。未用班号末位筛边。校方明例单独固定。不能排除人工例外或数据不同步。

| 主班 | LAB 数 | 只检时刻与明例的完整匹配数 | 加入边际相等后 | 尚有支持的边 | 所有匹配都有的边 |
|---|---:|---:|---:|---:|---:|
| 22957 | 4 | 6 | 2 | 6 | 2 |
| 22958 | 11 | 19,104,774 | 159 | 31 | 3 |

两个主班独立时有 318 种条件匹配。`_supports` 以已用讨论集合为状态，前缀和后缀补全数之积按边累加，避免显式生成千万种排列。小规模测试对三乘三二分图全部 512 种邻接关系逐个与排列穷举比对。支持数不等同于概率，若干各自有支持的边也未必共同可行。

- `physics_options()` 默认只给明例 `22957 / 22909 / 22908`。键次序为 LEC、LAB、DIS，一组只计 4 学分。每个 LAB 和 DIS 限额 47，15 个实验的公开房间均缺。
- `physics_options("conditional")` 给明例和其余 4 个条件必现组，分别涉及 103A、209A、210A、211A。结果未作个体连接或学校确认。
- `physics_options("same_digits")` 另给同数字外推组，共 15 个。每个组均在某个条件匹配中有支持。`basis` 与 `actual_pairing_confirmed` 标出依据。此处没有席位许可、同一学生选修其他三课的证据或获配率。

## 期末与期中

`finals()` 合并七个主班的 Final Exam 面板。数学四项来自 P69。7B 001 于 12 月 14 日 11:30–14:30 在 Physics Building 1 与 Birge 50，002 于 12 月 15 日 15–18 时在 Wheeler 150 与 [North Gate 105](https://odac.berkeley.edu/navigating-berkeley/classrooms/105-north-gate)。[61B](https://classes.berkeley.edu/content/2026-fall-compsci-61b-001-lec-001)于 12 月 17 日 15–18 时，和[课程考试页](https://fa26.datastructur.es/policies/exams/)一致。八个地点在 `rooms` 中列出。每个考场分别附来源，保留 [Wheeler 204 容量冲突](BERKELEY_SPACE.md)。考试座位数、场地分流或可否调换均未确定。不得用日常教室容量之和充当考试容量。

`fixed_exams()` 按主班去重，共 13 个考试或随堂考试窗口。`include_tentative=True` 另加 7B 四场暂定期中，保留当期 Class Notes 原样的房间缩写标签，不用猜测的楼名自动占用教室。MATH 53 期中仍未确认。54 的讨论测验见[子班日期](BERKELEY_MATH_DATES.md)。

```powershell
python -B -m university.policies.berkeley_physics_links
python -B -m pytest -q university/policies/test_berkeley_physics_links.py
```

来源可复核。对三份课程链接读取 Final Exam 与 Class Notes，按公布星期校验月日、保留多考场顺序。按前述两班的 `associated_url` 提取面板 CCN，比较同一讲授的全体兄弟班。离线计算仅使用本地投影和已冻结的公开登记边际。共同时刻或相等人数都不构成个体层面证明。
