# 弗吉尼亚大学工程本科样表与选课条件

2026-12-26 复核 16 项校方公开材料。原目录工程单元有 11 个 ID，本批覆盖其中 10 个，化学工程另列。10 项中 9 项有专业课号，6 项有样表，2 项的同一样表中一年级至四年级各有明确课号。未把全院共同要求直接记为每个专业的年级样表。资料属于培养和选课指导，未观察实际班别、报名组合、教师、匿名学生或教室。

| 专业及来源 | 适用范围 | 结构与限制 |
|---|---|---|
| [航空航天](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/mae/curricula_policies/AE%20UG%20Curriculum%202029%202.pdf) 与 [机械](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/mae/ME_UG_Curriculum_2029.pdf) | 2029 毕业班 | 各 8 个顺序学期，逐项学分合计均为 131。[院系答疑](https://engineering.virginia.edu/department/mechanical-and-aerospace-engineering/academics/aerospace-engineering-undergraduate-program/bs-aerospace-engineering) 给出超过 19 学分与轻微时间冲突的审批要求。 |
| [系统](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/sys/SE%20Plan%20of%20Study%20-%20Class%20of%202030_rev092226.pdf) | 2030 毕业班起，2026-09-22 修订，从微积分一开始 | 8 个顺序学期 129 学分。第三学期 19 学分。CS 2100 可替 SYS 2201，替代课本表未独立给出学分。另有 [2029 毕业班起方向提示](https://engineering.virginia.edu/department/systems-and-information-engineering/academics/undergraduate-programs/current-undergrads/curriculum-class-2029-and)，两个起点分别保留。 |
| [电气旧图](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/ece/EE_BS_Flowchart_with_course_names.pdf) | 图未标年，存在旧课号 | 四年秋春各列学期总学分，合计 128，不向各课分摊。[系页](https://engineering.virginia.edu/department/electrical-and-computer-engineering/academics/undergraduate-programs/bs-electrical-engineering) 分列 2026–27 等版本变化、8 门先修条件与 4 门典型课堂活动。保留 CSO 2130 与 CS 2130 字面差异及图中 ECE 4991 与当前 ECE 4440 差异。 |
| [生物医学](https://engineering.virginia.edu/sites/default/files/users/user2031/B.S.%20BME%20Curriculum%20Map%20%28Fall%202025%20and%20beyond%29.pdf) | 2025 秋起 | 图按年级分左右栏，二三年级另有跨栏必修组，39 格数值合计 126。CS 1010/11/12 字面保留，不能擅改为 CS 111X。未明示的实验分量不补入。 |
| [材料 2023 年 8 月指南](https://engineering.virginia.edu/sites/default/files/MSE%20Curriculum%20Guide%20%28for%20web%29.pdf) | 历史版本 | 第 3–5 页按 MSE 2090 先修背景及转入列出 3 份秋春与序号表。前两份均为 127 学分，转入后 4 学期表头合计 57。跨学期重复的两个选修位有条件，不可按位置重复计入。第 7 页有 21 项季节与先修记录。另有[系页](https://engineering.virginia.edu/department/materials-science-and-engineering/academics/undergraduate-programs/bs-materials-science-and-engineering) 标明四年级设计课，未回填旧表。 |
| [计算机科学 BS](https://engineering.virginia.edu/department/computer-science/academics/undergraduate-programs/bs-computer-science) | 工学院，无 BA 推断 | 导论四种选择、基础与高阶、选修及 GPA，2025 秋起自由选修从 15 变 12。Capstone 两处说明的路径与可用课级有差异，保留两套证据等待审核。 |
| [计算机工程](https://engineering.virginia.edu/offices-programs/computer-engineering-program/academics/undergraduate-program/bs-computer-engineering)、[土木](https://engineering.virginia.edu/department/civil-and-environmental-engineering/academics/undergraduate-programs/bs-civil-engineering)、[工程科学](https://engineering.virginia.edu/undergraduate-study/future-undergrads/special-academic-programs/engineering-science) | 未标年 | 计算机工程分 ECE、CS、数学及设计课。土木有 4 方向、7 学分项目序列及高阶选课限制。工程科学目前不接受新人，已列目录 ID 保留完成要求与两组辅修规则，不产生新生需求。 |

## 结构与使用

`records.load_paths()` 提供 8 份模板，共 62 列、312 个位置，其中 195 个有具体课程号，171 个有位置学分。列包含跨学期的共享组。`basis` 区分顺序学期、顺序加季节、年级加季节、年级加左右栏。`unit_scope` 分逐格与分学期均已知、仅学期总量、仅逐格。未取课程号的开放选修保留类别，CS 111X 为家族记号。`choices` 外层任选其一、内层同时满足。

- `branches.course_options(plan)` 保持 PHYS 2415 与 2419 同选，或替为 ECE 2200。机械毕业设计按页尾可选两条成对序列，脚注编号不一致已标明。航空、机械、系统与电气分别有 2、4、4、2 个具名组合。其余选修及身份条件保留待查。
- `branches.bscs_math(records.rules())` 在 APMA 3100 外选两门，排除 3120 和 3150 同选计入，得到 5 个组合。无课程等价推断。
- `branches.mse_transfer_options(plan)` 处理两处延期，产生 4 个组合，原表头与重排学分分开。`branches.mse_screen(terms, records.rules())` 仅按旧指南筛查已列入学期的 MSE 课程。转入情形的 APMA 2120 和 PHYS 2415 等前学期记录缺失，3 处需另核。结果不代表新学年开班或选课资格。
- `branches.split_core_options(plan, records.rules())` 为生医建模实验。暂将左栏对应秋季，右栏对应春季，按跨栏组两季门数差至多一门分配，并在二年级秋季保留 APMA 2120、春季放入 BME 2220 和 2315。在此假设下 24 套分配，`delay_probability=True` 另试概率移至三年级秋。该模型不替代校方核准或真实开班。

## 可复核性

~~~powershell
python -B -m university.catalogs.pathways.uva_engineering.records
python -B -m unittest university.catalogs.pathways.uva_engineering.test_engineering
~~~

`data/sources.json` 的链接指向校方。有公开索引正文与部分 PDF 页面图可审，未获得来源原字节，故原文 SHA 留空。定位行为当次公开索引编号，PDF 页码从 1 开始。索引未覆盖的 Box 分届表和需账户模板不填值。`data/coverage.json` 仅对发布事实与本地专业映射作散列和结构核验。

若另有同版已获准的公开材料片段，将 16 个来源分别按每行 `[key,{"url":url,"rows":[[行号,页号或null,文本],...]}]` 写入本地 UTF-8 JSONL。保留涉及的原始行号，不保留联系信息。运行 records 时另加 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD`。部分图表按页面列位置人工转录，代码检查课号与学期数值。材料表、部分学分与先修条件自动提取，其余由人工审核编码。版本变化须重核图文，离线复核不需下载原文。
