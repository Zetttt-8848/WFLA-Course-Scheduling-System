# Vanderbilt 本科培养路径与课程复核

**仅作课程依据** · `real_partial` · `reference_only` · 校级 N、K、95% 判定均未计算

## 研究约定

截至 2026-12-27，保留 2026-12-26 采样版本。逐条区分三个问题。

1. **Q1** 哪些本科项目有专业课程菜单、分学期样表或明确的年级课号？
2. **Q2** 每张表能支持哪些学分、顺序及时间约束？原文矛盾在哪里？
3. **Q3** 是否能用同版来源重建记录？公开目录中可以保留哪些必要事实？

分析单位为招生目录中的稳定项目 ID、表格单元、课程条目和具名规则。样表并不对应真实学生。旧目录与新手册并列保留。不能拼接为同一届学生的排课实例。

## 来源层级

1. 学年明确的教务目录、音乐学院手册、院系培养表。先按适用学年和对象核对，遇到矛盾同时保留。
2. 院系说明、历史选课通知、异地项目说明。可核对机制，不能覆盖另一学年或校区的规则。
3. 仓库提取、独立重算、合并目录。用来核验出处、计数和可重建性，不能证明实际开课、容量或选课结果。

## 证据台账

页码采用从 1 开始的 PDF 文件页序，行号来自 PyMuPDF 文本层。手册表格另保留纵坐标。登记的五项文件摘要与入口见 [sources.json](data/sources.json)。其余链接是复核时查阅的资料，未包含在这五项摘要中。

|记录|支持的事实及出处|层级|问题|
|---|---|---:|---|
|F1|[封存摘要](data/coverage.json) 中分开记录 Peabody、Blair 和未来项目|3|Q1|
|F2|[教务归档](https://registrar.vanderbilt.edu/catalogs/pdf-catalogs-2025-2026/) 提供 [2025–26 本科目录][catalog]，与[当前目录入口](https://registrar.vanderbilt.edu/catalogs/) 的 2026–27 版本分开|1|Q1|
|F3|[Blair 资源页](https://blair.vanderbilt.edu/student-resources/) 链接 [2026–27 手册][book]，第 1 页提示以目录为准，第 3 页标题年份与封面不同，暂不由该页推断日历|1|Q1|
|F4|[AI Design and Practice](https://computing.vanderbilt.edu/b-a-in-ai-design-and-practice/) 最早 2027 秋入学，网页分项合计 39 学分|1|Q1|
|F5|[Blair 手册][book] 第 8、9、17、20、30 页为样表，第 39 页解释教师教育路径，第 42 页列出一年级的音乐史与写作顺序|1|Q1、Q2|
|F6|[本科目录][catalog] 第 229–230、233、767–768 页给出 HOD 实践、设计、并修和学分规则|1|Q2|
|F7|[Peabody 项目介绍](https://peabody.vanderbilt.edu/academics/undergraduate-programs/human-organizational-development/)、[2024 选课通知](https://my.vanderbilt.edu/hod-advising/2024/04/89/) 和[纽约项目](https://www.vanderbilt.edu/nyc/academics-experiential-learning/peabody-hod/) 仅作交叉参照|2|Q2|
|F8|[旧轮转表](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/279/2023/06/07083837/MPED-and-MREP-Rotation.pdf)、[2021 医预科指导](https://cdn.vanderbilt.edu/vu-wpfsx/wp-content/uploads/sites/36/2024/06/10022144/Threading-a-path-through-premedical-expectations-2021-11-08.pdf)、手册第 38 页跨学位样表均独立保留。轮转表只复核了本地原件，未确认链接今日仍可用|1、3|Q1、Q3|
|F9|[美国版权局关于事实和表达的说明](https://www.copyright.gov/help/faq/faq-protect.html) 与本目录逐项文件检查|1、3|Q3|
|F10|[上版项目台账](../reach12/coverage.py) 与 [support](records.py) 按 ID、证据类型对照|3|Q1|
|F11|[本科目录][catalog] 第 218、229–230、234–235 页区分学院学位规则、实践周投入、荣誉项目和特殊替代专业|1|Q2|
|F12|[独立复核](review.py)、[测试](test_nashville.py) 和 [逐项差异](data/checks.json) 记录同版重建与不同方向的标题定位|3|Q2、Q3|

[catalog]: https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/299/2026/09/05100540/Undergraduate-Catalog-2025-26.pdf
[book]: https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/279/2026/07/29094720/Blair_Student_Handbook_2026-27.pdf

## 范围筛选

|适用范围|保留内容|不得外推|
|---|---|---|
|Peabody 2025–26|8 个项目，37 组菜单，280 行，190 个具名课号|不能视作某学生全部必修，不能直接套用至 2026–27|
|Blair 2026–27|6 个项目的 7 张样表，36 个项目学期，46 个具名课号|2025–26 较早目录中找到同号课程也无法证明新学年仍开设|
|未来与参照|未来 AI 只计有证据，2021 医预科指导、22 行历史轮转及 Owen 跨学位样表另存|均不计入本模块当前本科分年样表|

## 对象筛选

- Blair 的演奏、作曲、综合研究、爵士和音乐艺术各覆盖前四学期。教师教育分器乐、声乐两条本科四年路线，共用一个项目 ID。第五年 M.Ed. 需另行申请，排除在本科统计之外。五年综合路径的实习周数未分摊到本科个人或指定周次。见 F3、F5。
- Peabody 保留 HOD、儿童发展、儿童研究、认知研究、语言科学、特殊教育、小学教育和中学教育。第 235 页的 HOS 属于特殊批准路径，第 252–253 页 Educational Studies 有入学后转入等限制，均不擅自新增招生 ID。见 F2、F6、F11。
- 以已核对的项目 ID 为分母。新模块与既有文理学院、工程学院的目录记录没有 ID 重叠。加入后，Vanderbilt 的「有来源、具名课程、样表、有年级课号、四年有课号」分别由 54、52、9、9、9 变为 69、66、15、15、10。首项含 1 个未来项目。其余来源跨版本，无法据此确定同年在读人口。见 F1、F4、F10。

## 结论

**Blair 样表的学分与顺序**。按 336 个主格重算，24 个方向补充格单列，不重复累加。主格与补充格合计保留 49 个零学分格。33 个学期的计算区间与标注相等，1 个相交，2 个分离。音乐史在 10 个一年级学期的样表中与第 42 页顺序相反，另 4 个学期内代码和标题配对不清。见 F5、F12。

|样表|学期|主格合计|表内标注|原件页|
|---|---|---:|---:|---:|
|综合研究|一年级春|17|16–17|9|
|器乐教师教育|三年级春|14|15|17|
|声乐教师教育|一年级春|15|16|20|

**HOD 实践学期**。三、四年级还须满足专业身份、课程记录与项目批准。春季实践对应此前秋季设计，夏、秋季实践对应此前春季设计。实践学期同时修读 HOD 4950、4951、4952、4953。四门课合计夏季 12 学分，秋春各 15。设计课 HOD 4949 在第 233 页列 3 学分，第 767 页列 0 学分。按两种读法，设计和实践两学期中这些课程的总数分别为夏季路径 15 或 12 学分，秋春路径 18 或 15 学分。早期通知支持 0，但仅对所述届别有效。HOD 2400 的入学时间条件与课程条目中的路径条件分别保留。见 F6、F7。

**学位及时间要求**。学院 B.S. 总则列 120 学分与毕业 GPA 2.0。HOD 段落出现 12 学分，低于该专业本身的 45–48 学分，原字段保留为空。实践文字列每周 28 小时、至少 30% 线下以及每周 3 小时研讨课。两项时间有无重叠未明，不直接加总或指定工作日。荣誉方向每周研究最多 10 小时，只对获准学生适用。见 F11。

**课程核对**。两组课号共用 EDUC 1220 与 SPED 1210。去重后 234 项中有 215 项在 2025–26 目录定位到同号标题，19 项未匹配，另有 4 行菜单标签待定。108 个标题有 212 条结构化规则。课号命中仅说明给定集合含该引用，不能判定成绩、许可、实习名额或真实选课。见 F6、F12。

## 复核与查询

在仓库根目录执行。默认离线，仅使用随仓库发布的目录与派生数据。

```console
python -m university.catalogs.pathways.nashville.records
python -m university.catalogs.pathways.nashville.review
python -m university.catalogs.pathways.nashville.review --blair instrumental_teacher
python -m university.catalogs.pathways.nashville.review --peabody hod
python -m university.catalogs.pathways.nashville.review --hod 3 summer
python -m university.catalogs.pathways.nashville.review --courses "HOD 4950" "HOD 4951" --earlier "HOD 4949" --season spring
python -m unittest -q university.catalogs.pathways.nashville.test_nashville
```

持有对应版本的合法本地原件时，安装 [研究依赖](../../../../requirements-research.txt)，用下列可选命令在临时目录重建。四份 PDF 文件名依次为 `book.pdf`、`catalog25.pdf`、`premed.pdf`、`schedule.pdf`。AI 页面按 [本地缓存约定](../fetch.py) 保存。核对摘要后才读取文本，版本变化即中止，不覆盖原文件。命令不访问网络。

```console
python -m university.catalogs.pathways.nashville.review --raw tmp/catalogs/vanderbilt-2026
```

本次五份来源重建九份文件，换行规范化后均与原封存值相同。另从课程描述标记反向检索所有页面，215 个标题页行一致，跨两行的名称亦保留。该核查与原提取使用同一 PDF 文本层，不构成第二套独立 OCR。手工抽查了第 9、17、20 页音乐样表及第 233、767 页 HOD 学分，并非所有单元都经第二人复录。见 F12。

## 后续与风险

- 需按真实入学届别取得受控课程目录、经校方核定的设计课学分与音乐史顺序、可选实际班次、师生记录、容量和资源。以上资料不足时，不能以样表计作全校可行率。
- 来源页面公开可读，未查到涵盖原件的再分发许可。仓库只保留必要的课号、短名称、页行坐标、数值、派生分类和校验值。原件、原文描述、页面截图和学生身份资料不发布。F9 仅用于说明筛选原则，并不构成校方授权。
