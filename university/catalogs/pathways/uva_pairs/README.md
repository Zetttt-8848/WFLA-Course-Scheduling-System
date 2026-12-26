# UVA 工程新生与化工毕业课程，两季班别能否接上

2026-12-26。课堂之间的最短间隔从 10 分钟提高到 11 分钟，化工四年级指定课组的两季条件容量从 45 降至 15。变动集中在秋季三个实验班，两个班恰好只有 10 分钟的衔接时间。这里的结论限于选择的课程、公开时间和标示容量。没有学校规定所有课堂都要间隔 11 分钟的证据。

## 模型范围

用 [UVA 注册课表](../uva_register/README.md) 的 2026 秋和 2027 春两季数据。11 个独立课组方案涉及 324 个不同的学期与班号组合。每个年级各作同期比较，不把四个年级串成某个人的经历。以下容量指每班标示容量全部供同一种课组使用时，两季都可容纳的最大合成份数。没有扣除已选人数、特定群体保留名额或其他专业占用，也没有声称有相应需求。各行共享实际班别，不能相加。

|课组|10 分钟|11 分钟|15 分钟|
|---|---:|---:|---:|
|一年级，CS 1110|175|175|175|
|一年级，CS 1112，须无编程经历|174|174|174|
|一年级，CS 1113|72|70|70|
|二年级核心子集|75|75|75|
|二年级加入 ECE 2200、CHEM 2410 和 2420|75|43|43|
|三年级核心子集|48|0|0|
|三年级再加 CHEM 3410 和 2411|20|0|0|
|四年级指定课组|45|15|15|

这里对 CHEM 1410、2410、2420 和 3410 的讲课与配套班要求教学班号百位相同。此关联是研究假设。若只要求两项俱全、允许不同百位，二年级扩展组在 11 分钟情景下回到 75，秋季可用组合从 3 个变成 42 个。校方未公开逐班关联表时，两种结果都保留。其他多组件选法为每类取一班，暂不限制班号。每行只涵盖列入的班别，不提供完整课表或毕业资格判断。

## 证据与连接边界

- [新生指导](https://engineering.virginia.edu/undergraduate-study/current-undergrads/new-students/summer-advising-and-enrollment) 和 [2026 暑期说明](https://engineering.virginia.edu/sites/default/files/_common/offices/UndergradPrograms/Summer%202026%20New%20Student%20Orientation%20%28Updated%20Compressed%29.pdf) 第 11、12、16、20 页对应一年级。秋季样例有三种数学起点，这里只测 APMA 1090，连上春季 APMA 1110。春季其余具名课为达到春末进度所作的选择。没有把未读到的春季图表格子补成原样。未选具体人文社科、数理选修，未模拟先修学分或荣誉项目。按[转学核心表](https://engineering.virginia.edu/undergraduate-study/future-undergrads/transferring-uva-engineering)将 APMA 1110 视为 PHYS 1425 所需 Calculus II 的一种等价选法。此处属于假设，校方登记系统的资格判定另查。
- [化学问答](https://chemistry.as.virginia.edu/first-and-second-years)、[退出与成绩要求](https://chemistry.as.virginia.edu/policies)及 [目录](https://hooslist.virginia.edu/CourseCatalog/Group/Chemistry)均区分 1410 和 1411。按入学说明，无转入或双注册实验学分时，已排秋季实验需保留，未排者在 11 月选择春季。两种情景不能互相替换。公开检索可见 [讲课班 19887](https://sisuva.admin.virginia.edu/psc/ihprd/UVSS/SA/s/WEBLIB_HCX_CM.H_CLASS_DETAILS.FieldFormula.IScript_Main?class_nbr=19887&institution=UVA01&term=1268) 和 [Workshop 13519](https://sisuva.admin.virginia.edu/psc/ihprd/UVSS/SA/s/WEBLIB_HCX_CM.H_CLASS_DETAILS.FieldFormula.IScript_Main?class_nbr=13519&institution=UVA01&term=1268) 的两类组件均必需。这两条记录并不能证明这两个班可以互相配对。选 CS 1110 时，秋季已有实验的两季分班组合分别为 23,320 和 13,294。实验春季补修的组合分别为 867 和 73,157。以上均取 10 分钟及百位关联。组合数的大幅变化没有改变两季条件容量 175。
- [计算机目录](https://hooslist.virginia.edu/CourseCatalog/Group/EngCompSci) 给出入门课互斥、先前课程和经验条件。CS 1110 两季都有 2 个讲课班和 4 个实验班，讲课每周三次各 50 分钟，必需实验 75 分钟。CS 1112 实验内置。CS 1113 只见春季，CS 1111 在本批两季均未见具名分班。学分互斥含 CS 1120，不据此将其加进工程新生的四门选项。
- 化工二至四年级按 [2023-11-17 的普通路线](../uva_chemical/README.md) 同季具名格与工学院的核心清单交叉。只测试所选季节、课号、课程组件。不是 2026 入学新培养图。二年级扩展组选择 ECE 2200，未使用一个无时段的班。三年级扩展组选择 CHEM 3410。未具名选修和其他未纳入项见 [paths.jsonl](data/paths.jsonl) 的 `omitted`。两季以外的先修、成绩、学籍与许可必须另核。CHE 2216 共修数学课在秋季已有的口径仍标 `previous_check_coreq_policy`，未当成同季满足。
- [化工目录](https://hooslist.virginia.edu/CourseCatalog/Group/CHE) 中 CHE 4474、4475 互为共修，次季 4476 同时依赖二者。门户 4476 仅看到一个周五 09:30–12:00 讲课班，课程说明提到的设计实验等没有独立时间，未擅自另加。CHE 4491 课描提到讨论与实验，门户将实验外的组件标为零学分讲课。与 [工程与社会系](https://engineering.virginia.edu/department/engineering-and-society/academics/e-s-curriculum)、[STS 目录](https://hooslist.virginia.edu/CourseCatalog/Group/STS) 配合，要求高年级两学期依次完成 STS 4500 和 4600，须在校、不能同修。第四年排在秋春各一门的依据是普通化工图。
- [规则表](data/rules.json) 有 45 门课程的先共修或其他限制。每个 before 或 co 外层数组同时满足，各子数组内任选。对化工系网页同名 22 行逐项比对，有 9 行的分组文本不同，含抽象标签、选项细分与许可条件差异。记录层级有别，不能解释为 9 项实际冲突。只对课程层面的时间关系作分类。`outside_rule_sample` 不代表没有要求。

## 紧约束与验证

三年级春 CHE 3398 周一 10:00–10:50，CHE 3322 周一 11:00 开始。要求不同班之间多于 10 分钟会挡住这两门的唯一讲课组合。第四年秋 CHE 4475 周二 13:50 下课，CHE 4491 讲课周三 13:50 下课。分别与 14:00 开始的实验班 16114、16115 只隔 10 分钟。剩下的周四 16495 仅 15 个标示位置。10 分钟情况下，3 个实验班共 45 个，撤去任一班降至 30。11 分钟情况下，单独撤去 16495 后已经没有方案。撤班为假设性压力测试。

每季按课程与组件取笛卡尔积。先按包含首末日的日期区间、星期和时钟约束建立兼容表，再通过位集合计数。相同班的单日和重复时段一并保留。未扣节假日，最短间隔是不同班之间的阈值，未用楼宇距离。对能进入完整组合的每一组件求容量总和，取最小值作上界。独立构造整数份数并按真实日期逐日展开复核无碰撞、不超容。只有下界等于上界才标 `closed_bound`。跨季仅在两季资源独立、无个体绑定且所有外部资格已满足的前提下取较小值。名额计算没有连结学生或模拟个人轨迹。

94 个不同的单季试验和 76 个有条件的两季比较均闭合上下界，包括 6 个单季实验班停开测试。每个学期内只使用该季班号。核查含四年级 78 个原始组合的独立枚举。复跑命令如下。

~~~powershell
python -B -m university.catalogs.pathways.uva_pairs.records
python -B -m unittest university.catalogs.pathways.uva_pairs.test_pairs
~~~

`records.paths()` 提供条件性课组，`records.comparisons()["conditional_pairs"]` 的 fall 与 spring 通过试验 ID 连接 `records.trials()`。每条试验的 `allocation` 项仅含合成份数与按 roles 排列的班号。`packing.replay` 可单独校验。多次出现的公共分班不能在不同情景间重复计入供应。

[来源](data/sources.json) 列出网址、定位行和摘取字段指纹。公开索引不提供原始字节，原始 SHA 留空。两条 SIS 记录仅使用公开检索摘要，行号仅对应当次摘录。规则采用人工辨读分组与脚本核对课号、先共修标记、关键条件结合。若持有同版合法片段，可按 UTF-8 JSONL 每行 `[key,{"url":url,"rows":[[索引行号,页码或null,字段],...]}]` 提供 15 项记录，用 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD` 重建。字段、资格或索引版次变化须重新审核。离线核验使用已发布的结构化规则和已冻结课表。
