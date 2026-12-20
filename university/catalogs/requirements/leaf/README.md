# 本科培养表、进度节点与选课条件

这里将 [目录清单](../../README.md) 中的 program_id 对接到各学校公开的 2026–27 课程目录。校方页面可能同时讨论多个方向、学位、荣誉项目、不同入学届别和辅修。页面与项目的关联不表示全页每条要求都适用于该项目。适用学期与学生入学届别无法确认时保留空值。

## 使用与核查

在仓库根目录运行，读取与校验只需 Python 3.11+ 标准库。

```sh
python -m university.catalogs.requirements.leaf.records
python -m university.catalogs.requirements.leaf.grids
python -m university.catalogs.requirements.leaf.course_records
python -m unittest university.catalogs.requirements.leaf.test_leaf
python -m university.catalogs.requirements.leaf.records --program brown.edu/p/8a8ef4205cc496c8be04
python -m university.catalogs.requirements.leaf.course_records --subject ufl.edu "ABE 4008"
```

最后两条查询示范如何查找 [Brown Computer Science](https://bulletin.brown.edu/the-college/concentrations/comp/) 的培养表，以及 [UF 农业与生物工程](https://catalog.ufl.edu/UGRD/courses/agricultural_and_biological_engineering/)的一个先共修例子。ABE 4008 列出的先修为 MAP 2302 与 PHY 2048，共修为 EGM 3400。若多页刊载，查询会逐页返回，不能据此扩大班次或席位数。

## 专业页面

`programs/coverage.json` 记录每校分母、按网址和按目录条目分别计算的状态及分片指纹。2,157 条目录记录对应 2,103 个网址，其中 1,714 页已检查，1,426 页有带链接的代码行。官网表中的同一代码可能出现在多个学位或方向。108,572 次出现不能换算成去重课程数、学生数或选课需求。

| 学校 | 已查页 / 独立网址 | 有代码行的页 | 代码出现次数 | 简单 or 行组 | 简单定量组 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Brown | 89 / 89 | 80 | 5,092 | 238 | 15 |
| Columbia | 147 / 147 | 104 | 11,851 | 402 | 39 |
| Illinois | 1 / 186 | 1 | 198 | 2 | 0 |
| Johns Hopkins | 89 / 89 | 71 | 2,616 | 234 | 5 |
| Notre Dame | 67 / 67 | 41 | 812 | 22 | 6 |
| Northwestern | 82 / 82 | 76 | 5,557 | 335 | 0 |
| NYU | 175 / 175 | 174 | 7,254 | 167 | 135 |
| Rice | 116 / 116 | 116 | 9,436 | 377 | 151 |
| UC Davis | 125 / 125 | 118 | 14,227 | 1,061 | 188 |
| UC Irvine | 85 / 86 | 83 | 4,127 | 68 | 30 |
| Florida | 160 / 160 | 91 | 4,232 | 67 | 30 |
| UNC Chapel Hill | 96 / 96 | 94 | 9,202 | 218 | 39 |
| Penn | 1 / 204 | 1 | 34 | 4 | 0 |
| Wake Forest | 62 / 62 | 60 | 2,600 | 118 | 19 |
| UW–Madison | 223 / 223 | 217 | 27,493 | 298 | 76 |
| WashU | 118 / 118 | 99 | 3,841 | 133 | 0 |
| Yale | 78 / 78 | 0 | 0 | 0 | 0 |

Illinois 与 Penn 沿用可读的单个计算机科学样页，其余没有观察值。UC Irvine 的 Global Middle East Studies 目录链接返回 404。Yale 的 78 页均有结构化段落线索，未发现指定课程表格。表中零只表示指定结构的观测次数，其余正文与院系外链仍须人工核查。分母仅覆盖已登记的本科专业主链接，不代表全校项目或规则已经穷尽。

### 行与选择组

每页保存 `url`、HTML 的 `sha256`、`accessed`、`program_ids`、`status` 和 `issues`。相同网址只解析一次。未取得页面为 `not_observed`，缺少版本标记为 `different_edition`，另分 `tables`、`context_only` 和 `no_matching_structure`。课程表使用 `table.sc_courselist` 在页内的序号，含选修名单、先修、专业门槛、推荐课、扩展方向及少量示例等不同语境。保留所在 `tab`，标题中的学年数字或 tab 名不自动决定适用届别。

- `rows` 元组依次为 HTML 行号、行类型、连接方式、课程号列表、印刷学分、提示标签和定量提示。所有页内序号从 1 起算。表头单位留在表的 `unit`，不同校之间不直接相加。空学分表示没有对应数值，`variable` 与 `unparsed` 分别表示可变和未解析。
- `single` 表示一条具名代码，`all` 表示同一格内有明确的 & 或 and，`any` 为 or，`sequence` 为名称栏配合连字符的序列，`slash` 仅保留并列符号。正文中的课程号标为 `mentions`。缺链接、占位符或复杂连接保留 `review` 或问题计数。未把单行自动归为必修。
- `groups` 依次为组类型、起始行、候选行号和局部结构是否简单。`or` 表示紧跟前一行的 orclass 序列，`menu` 表示有数量提示且后接连续缩进课程的条目。4,145 组 or 中有 3,744 组由清楚的单课或合取行组成。1,855 组定量线索中有 733 组同时符合明确的选择句式和简单选项结构。限定语、额外文字选项、嵌套或已停开标识可使简单标志为假。简单标志只判定本行连接结构，仍须复查脚注与适用范围。
- 定量提示依次记录原计量词或 options、两个数值、类型 `min/max/range/number`、是否出现 additional。只有范围类型表示双端区间，单个数字重复存放。带条件的定量提示不自动授权从任意可见课程中替换。
- `context` 保留专业正文、要求、申报、进度等页签中有链接或数量的段落事实，不存原文。行依次为节点位置、明确的进度标题、提到的课程、关键词标签、定量提示、原文最低成绩线索、GPA 及范围线索、出现的年级或学期词。定位路径见 [tables.py](tables.py) 的 context_rows。标签可能处于否定或例外语境，仅用于定位复查。
- [UF 本科目录](https://catalog.ufl.edu/UGRD/) 有 1,916 条可关联原学期标题的 Critical Tracking 线索。同一学期中同时存在必修、选项、进度要求和 GPA 条件。未把学期号换算成年级，未把段落提到的每一门课同时设为必修。

## 补充的逐期示例

`grids/` 另查本次新增的 10 校共 973 页。89 页出现 119 张 `sc_plangrid` 表，共 2,613 个课程号出现位置。Johns Hopkins 92 张，Notre Dame 23 张，Rice 和 UC Davis 各 2 张。928 个阶段同时有校方年级和学期，另 8 个只给出学期。Rice 的部分项目明确列到第六学年，未截断为四年。网页版本和来源直接关联本层专业快照，字段沿用 [原始培养示例](../../plans/README.md) 的 periods、cells 和学分小计核对方式。额外保留 Johns Hopkins 的点分课程号。缺少数字的学分小计不作推算。两批合计 840 张表、16,149 个课程号出现位置，仅代表公开示例。

## 课程条件

共读取 605 个学科索引链接。33,205 个课程块中解析了 33,204 个，UNC 的 PSYC .026A 编号格式异常，未擅自修正。24,022 个条件字段中 1,307 个明确无要求，4,708 个可解析成具名链接条件，18,007 个保留人工核查状态。重复刊载的字段按出现位置计数。课程号按学校内完整标签去重，不能用作本科独立开课总数。

| 学校 | 读取页 / 索引链接 | 已解析课程块 | 不同课程标签 | 培养表代码命中 / 不同代码 | 可直接解析的条件字段 |
| --- | ---: | ---: | ---: | ---: | ---: |
| UC Irvine | 123 / 123 | 5,933 | 5,933 | 1,819 / 1,842 | 999 |
| Florida | 138 / 138 | 6,184 | 5,076 | 1,449 / 1,507 | 1,181 |
| UNC Chapel Hill | 156 / 156 | 10,673 | 10,673 | 3,390 / 3,856 | 1,403 |
| UW–Madison | 188 / 188 | 10,414 | 10,414 | 4,708 / 4,752 | 1,125 |

读到网页不保证含课程块。UC Irvine 有 5 页、Florida 和 UW 各有 1 页未出现指定结构。11,957 个培养表不同代码中 11,366 个与同校课程页直接匹配，未匹配项仍需核实。

`courses/` 对接 [UC Irvine](https://catalogue.uci.edu/allcourses/)、[Florida](https://catalog.ufl.edu/UGRD/courses/)、[UNC](https://catalog.unc.edu/courses/) 与 [UW–Madison](https://guide.wisc.edu/courses/) 的课程索引。各校 `coverage.json` 项保留索引网址与指纹。每个学科页保留日期、指纹和可用性。课程以页内 div.courseblock 的 `block` 定位。除 Florida 明确为本科目录，其他索引可含研究生课程。跨页同名不合并。与培养表的连接采用同校完整代码逐字匹配，`program_matches` 为至少一次命中，`unique_program_matches` 为只命中一个课程块。大小写、交叉列名、旧课号和缺少链接都可能造成未匹配。

- `id` 保留来源课程号，`credits` 保存数值或区间文本。课程条件逐条列在 `conditions`，`prereq`、`coreq`、`pre_or_co`、`restriction` 与未细分的 `requisite` 不可互换。空字段表示未观察到对应的显式元数据，只有 `@none` 表示明确无要求。
- `expr` 仅接受具名课程链接与完整连接符、括号，逗号序列必须有明确的最终连接符。条件树首项为 `all` 或 `any`。含成绩、专业、教师许可、考试、排除条件或未标清逻辑的表达式转入 `@review`，另保留可定位的 `mentions`、标签、最低成绩或 GPA 线索。仅在句式完全一致时另存最低 standing 或排除已获学分课程。不得只凭课程链接忽略这些限制。
- `same` 与 `overlap` 保留显式链接指向，未把重合课程当成同课。`repeat` 仅在校方明确给出 yes/no 时按该值记录。UW 的 `designation_level` 是课程分级，`last_taught` 是目录的 Last Taught 标注。两者都不能证明某个年级或未来学期一定开课。
- 这里仅提取标记字段，正文、通识、跨学院审批、成绩换算、个别课程免修等可能还有附加条件。这些证据不能独立判定个人注册、毕业资格或选课成功率。

## 复现

可选依赖为 lxml 5.3 或兼容版本。原文只进入本地缓存，历史快照不发布 HTML。联网采集按主机串行且有间隔，尊重公开访问限制。遇到临时网络断开，可在网络正常后再次执行未完成学校的同一命令。校方网页变化、临时响应和访问限制可能使历史原件无法重新取得。

```sh
python -m university.catalogs.requirements.leaf.collect
python -m university.catalogs.requirements.leaf.collect --course
python -m university.catalogs.requirements.leaf.records --replay --out tmp/catalogs/review-programs
python -m university.catalogs.requirements.leaf.grids --replay --out tmp/catalogs/review-grids
python -m university.catalogs.requirements.leaf.course_records --replay --out tmp/catalogs/review-courses
```

默认缓存位于 tmp/catalogs。原有七校页面沿用 plan-cache，新增专业页位于 req-cache，学科页位于 course-cache。三次复核均需不同的空输出目录。复核比较原始 HTML 字节指纹和规范化产物，忽略发布文本在 Windows 上的 CRLF 差异。培养示例及课程号对照依赖已发布的专业层，重建新版本应先单独核对专业分母及页面，再刷新下游对应关系。
