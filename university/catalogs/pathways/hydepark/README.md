# 芝加哥大学本科专业、首季选课和目录差异

核验于 2026-12-26，范围为 College 的本科指导与院系规定。只保留公开聚合指标、学位目录、课程标签、数字及位置。
所有示例来自校方建议，未使用个人选课记录或复原学生轨迹。[清单](coverage.json)记录分类、期次和来源。
未接入实际人数、预留、教学运行、师资或需求数据。

## 先区分三种分母

[Programs of Study](https://college.uchicago.edu/academics/programs-study) 同一页可见说明报 69 个主修与 68 个辅修，
其公开选择器直接引用的[数据源](https://college.uchicago.edu/api/v1/programs)有 82 行。
其中 56 行带 Major、53 行带 Minor、16 行带 Joint Degree、4 行带 Interdisciplinary，多标签可以重叠。
这些数字与原专业目录的 58 个主 ID 都不同。可能包括不同学位变体或更新错位，无法据此确认具体原因。
不把缺口补成虚构的 13 个专业，也不将研究生联读标签计为独立本科专业。

| 逐名比对的处理 | 原 ID 数 | 边界 |
|---|---:|---|
| 选择器与原目录同名 | 53 | 保留原目录 ID 和组织键 |
| 名称别名 | 2 | Astronomy and Astrophysics 对 Astrophysics，Public Policy Studies 对 Public Policy |
| 选择器正文明确列出的从属选项 | 2 | 数学下的应用数学 BS，哲学下的 Philosophy and Allied Fields |
| 选择器未列出的考古学 | 1 | 由[学院 2025 年公告](https://college.uchicago.edu/news/college-launches-two-new-majors-four-new-minors-fall)核实 |

Geographic Information Science 为菜单多出的未匹配名称，未加入原分母。
Applied Mathematics 和 Cognitive Science 在本批仅有选择器证据。院系和专业段落有 46 窗口，另有两处入学指导，
共取 47 个公开网页的 48 个范围。20 个原专业有入学指导关联，20 个专业另附人工复核条件片段，两者可能重合。
仅在已复核的要求清单范围出现至少两个完整课号才计具名清单，本批为 21 个 ID，累计时与旧有 CS 层另做并集。
[全部 URL、行号与版本范围](sources.json)配合 [1,077 个投影行](fields.jsonl)使用。
出现标签、区间、可能的门数、学分及年级均是复查提示，不自动转成先修、学位条件或课程学期。

## 19 份示例各计一次

- [首季指导](https://college.uchicago.edu/new-student-advising/first-quarter-schedules)给出 16 张组合，55 个位置，
  32 个不同标签。9 张指向潜在专业，共 13 个指向、11 个不同专业。例 Economics 和 Public Policy 指向同一张，
  数学与物理共用另一张。CS 两种选择分开保留。另有 3 张 pre_health、2 张探索人文社科、2 张探索 STEM；
  这 7 张的 program_ids 均为空，不能据此给任何专业增加样表计数。非特定学生示例，
  页内提及 Autumn 2026 的入学限制另存，示例未逐张标年，不自动套用日历年。
- [South Asian Languages and Civilizations](https://salc.uchicago.edu/undergraduate/major-program-requirements)
  给出两种完整课号组合，每种含 11 个课号，校方按行合计 1,100 units。语言课的级别不能当学生年级。
  校方未把课分配到学年或学季，年级和学季都留空。双学季与三学季课串不拆分单课学分。
- [Human Rights](https://humanrights.uchicago.edu/students/undergraduate-opportunities/human-rights-major)
  的建议表列二、三、四年级的课程类别，包括三年级暑期实践。原文同时给出 12 门课和 1,100 credits，工作坊另有两学季说明。
  保留示意表分类，未按格数重算课程数。三类示例共覆盖原目录 13 个专业，11 个有年级和课号，无一张四年都有课号。
- [CS 课表](../chicago/README.md)与首季样例按课程号相交一次。`supply()` 输出 Autumn 2026 的 CMSC 14100
  五班和班内列示的 25 个实验时段条目。匹配到两张选课样例不会复制出十班。未证实实验组合权、剩余座位或其他学科冲突。
  首季指导明确数学分级或已完成数学课的条件，系表有同意标记，仍需复核例外。预习和负荷建议不当硬规则。

## 规则片段

[Climate and Sustainable Growth](https://climate.uchicago.edu/major-in-climate-and-sustainable-growth/)
的三个具名方向用 `rules.climate_choices(track)` 枚举。science 十个行组选四为 210 组，policy 三簇共 21 项自由选四为
5,985 组，finance 两项择一、三项择一、七项择二为 126 组。斜线代码或同一项中的备选保持同组，跨列不算两门。
Science Communication 仅列标题，不强加代码。9 月实践与秋季单列。MENG 等前置条件、研究生层级课程的实际资格仍待审核。
[分届规则](https://gendersexuality.uchicago.edu/academic-programs/undergraduate-study)
2023–24 入学者对应 13 门，2025、2026 分别为 11 门，2023 至 2025 入学者还可能选择较新版。
[公共政策](https://harris.uchicago.edu/academics/undergraduate/overview)的 PBPL 21000 按计划从 Spring 2027 起可作统计选项，
不回填到 Autumn 2026。以上均为片段，不能用于全套毕业审核。

## 复核

```powershell
python -B -m university.catalogs.pathways.hydepark.records
python -B -m unittest university.catalogs.pathways.hydepark.test_records
python -B -m university.catalogs.pathways.hydepark.records --name "Global Studies"
python -B -m university.catalogs.pathways.hydepark.records --out tmp/catalogs/hydepark-check.json
python -B -m university.catalogs.pathways.hydepark.menu --out tmp/catalogs/hydepark-live.json
```

前四条在仓库根运行，只需标准库。最后一条读取校方页面及页面中明确引用的展示数据，可见内容如变化须另立复核版本。
`menu.json` 记录当时响应 SHA-256。其他网页从公开索引读取，无法取得完整响应字节，因此 source_bytes_sha256 为 null。
已发布字段按 LF 规范化校验。若合法持有同版带行号的公开索引文本，可按 sources.json 顺序编号 01.txt 至 48.txt，
首行含来源 URL，后续每行以 L 行号开头。用 `records --from-index <目录> --out <新目录>` 本地重算。
人工条件、名称别名及样表边界按本版已核行号复用。未联网时可完全复核已发布投影的关联、集合、组合和汇总。

`records.programs()` 读取专业与单位、入学指导和已核要求。`records.load_paths()` 读去重示例。
`records.term_options(1, "Autumn", guidance="pre_health")` 查不固定专业的指导样表，
或改用 `program_id` 取某一专业的相对学季。全局汇总用 `records.support()` 和 `records.progress_rows()`。
