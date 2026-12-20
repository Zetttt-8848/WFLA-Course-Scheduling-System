# 工程专业的入学届别、学位表与联选条件

[核对记录](data/coverage.json) 关联 [项目主目录](../../programs/) 的 38 个标识。按来源分别核对入学时间、预计毕业年份、校方目录版次及实际注册要求。三校样本不包括个人申请、选课结果和可用席位。2026 年 12 月 20 日查阅。

| 学校 | 既有主记录 | 本批关联 | 证据范围 |
|---|---:|---:|---|
| Cornell | 91 | 14 | 工学院 2026 年流程图，14 份、112 学期。图中未标年级 |
| Vanderbilt | 69 | 8 | 工学院 2026–27 版建议计划，8 份、64 学期。每份示例一至四年均有课号 |
| Tufts | 83 | 16 | 工学院毕业届别清单和院级规则，仅核对公开入口，未读取外部网盘中的学位表 |

三校在[前批累计核对](../combined/README.md)中只有主目录。新关联包括第二专业和清单入口，按这种较宽的口径，32 校共 2,770 个标识有相关证据。新增 22 个培养示例关联，其中 8 个有明示年级课号。没有据此判定这些专业已经可排课。

## Cornell

[工程学院手册](https://www.duffield.cornell.edu/engineering-undergraduate-handbook/) 依入学学期选版。[选专业说明](https://www.duffield.cornell.edu/advising/choose-your-academic-pathway/) 指明，初入学新生先不定专业，满足相应条件后须在第五学期开始前申请。外部转学生入学时已有专业。没有将首年课程按确定专业摊到个人。

[2026 流程图入口](https://www.duffield.cornell.edu/advising/choose-your-academic-pathway/engineering-major-flowcharts/) 的介绍列出 Independent Major 例外，但当年列表提供了可读的独立专业示例，故单独标明并保留。14 个图名在已有目录的 Duffield College of Engineering 范围内各对应一个标识。跨学院同名项目只使用工程学院路径。

[逐图记录](data/cornell.edu.jsonl) 中 semesters 逐学期按图中从上到下的顺序记录 575 个位置。283 个位置包含具体课号或通配形式，具名标签出现 307 次，通配标签 40 次。空值同时涵盖未指定选修、写作、体育等未编号位置。options 从外到内依次是备选、组合、同格斜线标签，斜线不产生额外席位。review 提醒核对跨期或选择条件，其他位置也须另查脚注。BEE/ENGRD 的共用前缀按图中简写展开并标为待核。没有展开 CS 111x 一类通配符。

selected_arrows 人工核对了 184 条连线。端点 34 表示第 3 学期第 4 个位置。154 条 requires 从前置位置指向后续位置，13 条 prior_or_concurrent 允许先修或同修，17 条 usually_together 只表示常一起学习的建议。其余连线、成绩要求和专业准入条件没有全部编码。原图更新后须重做人工复核。[转录与图像摘要](cornell.py) 与实际取到的图逐一配对，原图不随资料发布。

## Vanderbilt

[注册指导](https://engineering.vanderbilt.edu/academics/undergraduate/academic-services/first-year-information/) 提供 Fall 2026 新生的实际联选规则。ES 1401、1402、1403 必须一次注册，分别上前、中、后五周。整学期试点 ES 1404 可满足同一要求。前两次课后不能在两条路径间切换。候补不能满足组件席位条件。有配套讨论的讲座还需选对应讨论。化学样例的讨论标 0 学分，也要占席位。AP Chemistry 5 分的替代安排另需咨询。

[规则卡](data/rules.json) 与 [检查函数](policies.py) 将校方要求和假设输入分开。introduction 只检查同一次拟提交的入门模块、席位状态及路径切换。省略键表示未选，seat 是输入声明的有座状态。首次提交时枚举四个代码各自未选、有座、候补或未知，共 256 个逻辑状态。2 个满足包内条件，226 个不构成一个完整路径，20 个有组件候补，8 个须确认。此处没有学生人数或成功率。

```python
from university.catalogs.pathways.engineering.policies import introduction
print(introduction({"ES 1401": "seat", "ES 1402": "seat", "ES 1403": "waitlist"}))
print(introduction({"ES 1404": "seat"}, previous="modules", after_two_classes=True))
```

[学术服务入口](https://engineering.vanderbilt.edu/academics/undergraduate/academic-services/) 关联同名项目，新增 School of Engineering 语境，不以早期招生页所在学院推定授予权。[17 份文件提取结果](data/vanderbilt.edu.jsonl) 保留每份文件的校方 CDN 链接和逐页年版。按原页定位 79 个分组标题、185 行先共修提示和 4 个 ECE 方向的 57 行条件。正式要求仍以校方 Undergraduate Catalog 为准。

- roadmap 的 periods 按 Year 和 Semester 标题核对。slots 为 [纵坐标, 学时, 课程组, 未编号类别或重叠类别, 星号]。纵坐标单位为 PDF 点，从页顶向下取文本框上缘的整数，适用于全部文件。课程组的外层为备选，内层为同一组。CS/ECE 不拆成两个席位。除 ES 模块外，共同出现的编号仍须核对实际联选手续。
- requisites 第 1 页的 group_headings 为 [纵坐标, 组号, 类别, 下界, 上界或空, 最低值字样]。第 2 页的 rules 为 [纵坐标, 对象, 条件, 附注]。对象保留多选项。or_next 指向下一行备用对象。条件按标点保留 [类型, 组或标记, 可选分隔符]，有先修、共修、先修或共修、资格、明示无要求及待复核。未出现的条件保持未知。标点不足以推导任意组合的逻辑优先级。
- concentrations 第 1 至 2 页 listed 为 [页, 方向, 层次, 纵坐标, 课程组, 附注符号, 学时]，第 3 至 4 页 conditions 在 rules 行前加 [页, 方向, 层次]。同一门课限记一个方向，有实验的课程需同时完成。每个方向的候选并不自动兼容。星号、†、§ 分别标记设计课程、与计算机方向交叉列名、不得同时作为核心和选修。
- 8 张计划表的印刷学期小计之和都与对应学位总数相同。逐格检查 [Biomedical Engineering](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/282/2026/07/24090659/2026-2027-Biomedical-Engineering-Roadmap.pdf) 时，第 4 和第 8 学期分别为 16 对 17、14 对 15。PHYS 1601 及其实验重复出现在第 2 和第 3 学期。[先共修表](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/282/2026/07/24090837/26-27-Biomedical-Engineering-Prerequisite-Sheets.pdf) 第 2 页写 2025–26，不能直接按当年规则使用。
- Computer Science 各标题的下界之和 124 高于 120，但有 6 学时可以重叠。假设两项都按重叠计，数学及开放选修取 17+20、18+19、19+18 都可达到 120。这是整数算术核对，不证明课程选项能凑齐。Environmental Engineering 的 Global Perspectives 6 学时可包含在 Liberal Arts Core 或 Open Electives 中，126 扣除 6 后与 120 一致。
- [ECE 方向](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/282/2026/07/24152943/26-27-Electrical-and-Computer-Engineering-Areas-of-Concentration-Sheets.pdf) 有 58 个候选位置，第 3 方向的 ECE 4285 在第 2 页出现，第 4 页未找到对应条件，保留未知。BME 3302 的先修文字存在分组歧义。[学期表](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/282/2026/07/24152944/2026-2027-Electrical-and-Computer-Engineering-Roadmap.pdf) 脚注同时出现 ECE 4951 和 ECE 4961，需核实。

## Tufts

[工程学院学位表入口](https://students.tufts.edu/academic-advising-and-undergraduate-studies/undergraduate-advising/engineering-advising/engineering-degree-sheets) 公布 16 个本科项目。主路径标题按预计毕业年份合并后也为 16 个，包含 No Major 与通用 BSE，这两项未强行匹配招生主记录。另有 4 种第二专业语境。两条 Biotechnology 链接各供两届共同使用，因此 80 个链接支持 82 个链接与届别组合。[位置清单](data/tufts.edu.jsonl) 保留 main 元素下 a[href] 的一基序号 at、院系标题、表内简称和毕业年份。BSE-EH 与 BSE-PHE 沿用校方列明的更名关系。

[学院政策](https://students.tufts.edu/academic-advising-and-undergraduate-studies/guidance-academic-policies-engineering) 采用入学时预计毕业年份对应的学位表，另选新表需要走手续。2028 届及之前的常规入门计算选项为 ES2 或 CS11，2029 届起为 ES2 或 CS10，使用 CS11 有单独的分级与申请条件。EN3 则对 2026 年秋及以后入学的一年级学生生效。转入者及适用例外者须申请。没有从毕业年份反推实际入学年。

## 复核

```sh
python -B -m university.catalogs.pathways.engineering.records
python -B -m unittest university.catalogs.pathways.engineering.test_records
```

默认离线核对目录标识、源摘要、图位置、学时与已登记的例外，只需标准库。progress_rows() 提供三条 real_partial 资料记录。原文件不进入仓库，只有本地缓存齐备时能重放提取。联网读取遵循站点访问约定，每个域名单线程限速。重新提取另需 lxml 和 PyMuPDF，本批后者为 1.28.2。PDF 内的几何坐标可能随解析器版本变化，人工规则的来源修订时程序会要求重新核对。

```sh
python -B -m university.catalogs.pathways.engineering.records --replay --out tmp/catalogs/check-engineering
python -B -m university.catalogs.pathways.engineering.records --fetch --cache tmp/catalogs/new-engineering-cache --out tmp/catalogs/new-engineering
```
