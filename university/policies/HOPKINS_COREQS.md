# Johns Hopkins · 2026 秋共修与选课上限

2026-12-26 从[本科课程检索快照](HOPKINS.md)的 2,529 个登记键出发，保留此前报告取消的条目作分母核对。69 个登记键、37 个课程号在详情中有 Corequisite 或 Co-requisite 栏。逐门对照 2026–27 学年目录正文与[注册处用语说明](https://studentaffairs.jhu.edu/registrar/wp-content/uploads/sites/23/2023/08/Requisite-Definitions.pdf#page=1)。须同修的课在注册时一起申报，允许已修或同修的先修条件另算。**不能按标题自动生成正向联选。** 当前有 19 个键的条款含义是禁止一起修读。`annotations()` 在课号层面逐项给出来源、版本、采集日与语义。未检查全部未标记课程或学生例外。

## 读法

- [化学系](https://e-catalogue.jhu.edu/course-descriptions/chemistry/) AS.030.225 与 227 禁兼修，[化学与生物分子工程系](https://e-catalogue.jhu.edu/course-descriptions/chemical___biomolecular_engineering/) EN.540.311 与 313 也禁兼修。[应用数学与统计系](https://e-catalogue.jhu.edu/course-descriptions/applied_mathematics___statistics/) EN.553.171 对 471、472、671、672 既禁同修也限制先修顺序。学分排斥与同时注册冲突分开。
- [材料系](https://e-catalogue.jhu.edu/course-descriptions/materials_science___engineering/) EN.510.428 同时要求 315 和 313，两课不可互代。EN.510.311 另要求 AS.171.102。其他先修、实验室培训和必修方向仍需另核。此处只记一部分正向条件。
- [电气与计算机工程系](https://e-catalogue.jhu.edu/course-descriptions/electrical___computer_engineering/) EN.520.230 与 231 互为共修，且有相同的数学、物理和物理实验三组选一先修。[生物医学工程系](https://e-catalogue.jhu.edu/course-descriptions/biomedical_engineering/) EN.580.231 与 233 互为共修，已修 EN.580.221 另有学分排斥。[机械工程系](https://e-catalogue.jhu.edu/course-descriptions/mechanical_engineering/) EN.530.111 要求 115，231 和 232 同学期，329 要求 327。未将单向声明自动反转。
- [地球与行星科学](https://e-catalogue.jhu.edu/course-descriptions/earth___planetary_sciences/) AS.271.497 要求 496。[AS.374 目录](https://e-catalogue.jhu.edu/course-descriptions/military_science/)另有四个课号，保留目录明列的替代组，不推断实际人员资格。[Peabody 演奏会目录](https://e-catalogue.jhu.edu/course-descriptions/recitals/)与[学院目录的 PY.425.309](https://e-catalogue.jhu.edu/peabody/)包含 15 个课号、17 个登记键的主课共修选择。没有确认乐器、指导资格和个别课时间，不能把所有主课班别视作可任意互换。
- [生物目录](https://e-catalogue.jhu.edu/course-descriptions/biology/)把 AS.020.316 条件列在先修栏。AS.020.306 可先修或同时修，另一条已修组合提及 EN.540.202 与 EN.540.307，但原文有前缀混排。[当期第 1 页](https://courses.jhu.edu/?levels=Upper+Level+Undergraduate&terms=Fall+2026)与[第 2 页](https://courses.jhu.edu/?page=2&levels=Upper+Level+Undergraduate&terms=Fall+2026)又在共修栏目提到 EN.540.307 的先后条件。5 个登记键均作为待核，不强制转换。合计 30 个课号、45 键要求共修，6 个课号、19 键禁兼修，剩余 1 个课号、5 键待核。
- [注册处相关说明](https://studentaffairs.jhu.edu/registrar/wp-content/uploads/sites/23/2023/08/Requisite-Definitions.pdf#page=1)区分同修、允许同时满足的先修、已修排除和正在修读。`review(courses)` 仅查当期要求与当期禁修组合。`required_all_of_any` 外层各组都要，内层至少选一个。列表外的课号和未决条目单列。先修、已修、成绩、专业、许可和席位均没有完成审查。

## 七组有限班表检查

[汇总数据](hopkins-coreqs.json)携带检索页出处。`bundles(rows, root)` 按完整班别组合求笛卡尔积，只对七组明确单一共修目标的课号运行。用各个登记键的全部组件和候选教学日逐对查交集，同日的时间采用前闭后开区间。只要仍有未决组合，`bounds` 不给整组人数上限。时间相容只表示已知课内时刻未相撞，没有核实教室、跨楼、注册优先、共享池和校方班号指定。每门课只计时间相容组合中各登记键的名义限额一次，取各课总数的最小值作为必要上界。它不保证存在同样人数的完整分配。

| 起始课 | 另需课程 | 可比组合 | 未决 | 名义上界 |
|---|---|---:|---:|---:|
| EN.510.311 | AS.171.102 | 3 / 5 相容 | 0 | 38 |
| EN.510.428 | EN.510.315 与 313 | 2 / 2 相容 | 0 | 18 |
| EN.520.230 | EN.520.231 | 4 / 4 相容 | 0 | 95 |
| EN.530.111 | EN.530.115 | 5 / 5 相容 | 0 | 90 |
| EN.530.231 | EN.530.232 | — | 1 | 未知 |
| EN.530.329 | EN.530.327 | — | 1 | 未知 |
| EN.580.231 | EN.580.233 | 4 / 4 相容 | 0 | 120 |

[低阶第 29 页](https://courses.jhu.edu/?page=29&levels=Lower+Level+Undergraduate&terms=Fall+2026)的 EN.530.111 有 105 席，115 的 5 个班各 18 席。**若**固定情景为 105 个合资格者当期均需此组合，就算时段都能匹配，也至多有 90 组。达到 95% 要 100 组，至少还差 10 个可构成完整组合的实验席位。这里用起始课的名义上限设定压力，实际需求、真实不足和能否扩班均未知。EN.530.232 另有四次待定实验，不能用唯一已知周二时刻替代。

## 本地重算

```python
from university.policies import hopkins, hopkins_coreqs as c
rows = list(hopkins.sections("tmp/policies/jhu-review", include_canceled=True))
assert c.audit(rows) == c.summary()
pairs = list(c.bundles(rows, "EN.530.111"))
assert c.bounds(rows,"EN.530.111")["simultaneous_packages_at_most"] == 90
```

运行 `python -m university.policies.hopkins_coreqs` 可查看冻结汇总。按[本地提取步骤](HOPKINS.md)设置 `WFLA_JHU_OBSERVATIONS` 后运行 `python -m pytest university/policies/test_hopkins_coreqs.py -q`，将额外比对原 86 页。
