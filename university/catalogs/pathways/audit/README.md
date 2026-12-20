# 校方数字和培养方案的逐项核对

按 2026 年 12 月 19 至 20 日的目录快照复核 41 校共 4,332 个主记录。24 校的 2,291 个记录已关联本批教育项目证据。关联可弱至“同一院系的课程介绍”，不能据此判断某学生是否适合选课或能够毕业。[逐校结果](coverage.json) 标出本批输入、抽取范围、查阅日期索引和未知项。后续补充批次需要独立复核。

## 校方数字的分母

| 校方原页 | 公布口径 | 公布数 | 主记录 | 核对 |
|---|---|---:|---:|---|
| [mit.edu](https://facts.mit.edu/degrees-majors/) | 本科主修 | 56 | 55 | 口径不同，未直接核算覆盖率 |
| [princeton.edu](https://admission.princeton.edu/academics) | 学校公布的不同主修名称 | 37 | 38 | 不同名称 37，分学位多一条 |
| [harvard.edu](https://college.harvard.edu/academics/liberal-arts-sciences/concentrations) | 未筛选的 Concentrations 卡片 | 50 | 50 | 同口径一致 |
| [caltech.edu](https://thisis.caltech.edu/academics) | 学校公布的本科 options | 26 | 26 | 同口径一致 |
| [duke.edu](https://admissions.duke.edu/academic-possibilities/) | 招生页声明的 majors | 69 | 56 | 口径不同，未直接核算覆盖率 |
| [uchicago.edu](https://college.uchicago.edu/academics/programs-study) | The College 概览中的 majors | 69 | 58 | 口径不同，未直接核算覆盖率 |
| [cmu.edu](https://www.cmu.edu/admission/majors-programs/undergraduate-program-finder) | Program Finder 显示的全部项目，含辅修与方向 | 156 | 75 | 另加 81 个方向及辅修等相关条目后一致 |
| [ucla.edu](https://registrar.ucla.edu/faculty-staff/courses-and-programs/major-and-minor-codes/undergraduate-majors-and-premajors) | 学校说明中的 majors，非代码行数 | 141 | 143 | 口径不同，未直接核算覆盖率 |

其他 33 校在该批次未录得独立公布的精确总量。MIT 的主记录加上 STS 第二专业刚好为 56，统计口径仍无法证实一致。各校来源的准确定位与网址可通过 published.source_id 联结 [来源清单](../../sources.json)。不同项目、同名学位和同一网址上的多个方向分别保留原标识。即便上面的数字相等，课程要求、开课情况和可行性验证也要另行考察。

## 同一目录标识只计一次

| 项目依据 | 统计量 |
|---|---:|
| 有单位或学科标签的主记录 | 4,104 |
| 加入 Caltech 25 条分区和 Dartmouth 49 条较明确院系线索 | 4,178 |
| 出现具名课程行，包括 MIT 学位表 | 1,745 |
| 关联培养表，包括只给学期或只给年级的表 | 848 |
| 关联的培养表有课号 | 838 |
| 至少一个课号对应明示年级 | 547 |
| 同一网址同时有具名课程行和明示年级课号 | 516 |
| 同一张表的一至四年中每年都至少出现一个课号 | 298 |
| 放宽到同一网址多张表的一至四年合并 | 308 |

单位线索未计入 Dartmouth 的 4 个待核对项。项目目录或院系页面可能关联多个专业。同一张计划表内也可能列候选分支和贯通项目。“四年”不要求所有课目已编号、连续开设或可同时修读。按网址放宽后可能合并不兼容的路径，故单独报告。NYU 和 UF 的序号学期不换算为年级。没有按课程号、学分大小或院系惯例猜测年级。

## 逐校记录数

“已阅”表示目录标识已关联到本批观察网页。横线表示该指标未纳入该校抽取，0 表示完成对应结构的抽取后本批找不到匹配。MIT 的学位图可核对课程要求，未在本层寻找年级表。Illinois 和 Penn 各限一个可读的计算机样页。UCSD 和 Dartmouth 只核对课程主题或院系页。

| 目录 | 主记录 | 含单位线索 | 已阅 | 课程行 | 培养表 | 明示年级课号 | 单表四年 |
|---|---:|---:|---:|---:|---:|---:|---:|
| [mit.edu](../../programs/mit.edu.jsonl) | 55 | 49 | 55 | 55 | — | — | — |
| [princeton.edu](../../programs/princeton.edu.jsonl) | 38 | 6 | — | — | — | — | — |
| [harvard.edu](../../programs/harvard.edu.jsonl) | 50 | 50 | — | — | — | — | — |
| [yale.edu](../../programs/yale.edu.jsonl) | 81 | 81 | 81 | 0 | 0 | 0 | 0 |
| [caltech.edu](../../programs/caltech.edu.jsonl) | 26 | 25 | 26 | — | 21 | 21 | 3 |
| [stanford.edu](../../programs/stanford.edu.jsonl) | 67 | 67 | — | — | — | — | — |
| [upenn.edu](../../programs/upenn.edu.jsonl) | 212 | 197 | 1 | 1 | 1 | 1 | 0 |
| [duke.edu](../../programs/duke.edu.jsonl) | 56 | 42 | — | — | — | — | — |
| [jhu.edu](../../programs/jhu.edu.jsonl) | 89 | 89 | 89 | 71 | 68 | 66 | 32 |
| [northwestern.edu](../../programs/northwestern.edu.jsonl) | 82 | 82 | 82 | 76 | 0 | 0 | 0 |
| [uchicago.edu](../../programs/uchicago.edu.jsonl) | 58 | 58 | — | — | — | — | — |
| [columbia.edu](../../programs/columbia.edu.jsonl) | 182 | 182 | 182 | 131 | 0 | 0 | 0 |
| [dartmouth.edu](../../programs/dartmouth.edu.jsonl) | 53 | 49 | 53 | — | — | — | — |
| [cmu.edu](../../programs/cmu.edu.jsonl) | 75 | 75 | 58 | 54 | 17 | 15 | 0 |
| [cornell.edu](../../programs/cornell.edu.jsonl) | 91 | 91 | — | — | — | — | — |
| [brown.edu](../../programs/brown.edu.jsonl) | 89 | 80 | 89 | 80 | 0 | 0 | 0 |
| [rice.edu](../../programs/rice.edu.jsonl) | 116 | 116 | 116 | 116 | 2 | 1 | 1 |
| [vanderbilt.edu](../../programs/vanderbilt.edu.jsonl) | 69 | 46 | — | — | — | — | — |
| [wustl.edu](../../programs/wustl.edu.jsonl) | 118 | 118 | 118 | 99 | 0 | 0 | 0 |
| [berkeley.edu](../../programs/berkeley.edu.jsonl) | 109 | 109 | — | — | — | — | — |
| [ucla.edu](../../programs/ucla.edu.jsonl) | 143 | 143 | — | — | — | — | — |
| [nd.edu](../../programs/nd.edu.jsonl) | 67 | 67 | 67 | 41 | 18 | 16 | 8 |
| [emory.edu](../../programs/emory.edu.jsonl) | 104 | 104 | — | — | — | — | — |
| [georgetown.edu](../../programs/georgetown.edu.jsonl) | 67 | 67 | — | — | — | — | — |
| [umich.edu](../../programs/umich.edu.jsonl) | 128 | 128 | — | — | — | — | — |
| [virginia.edu](../../programs/virginia.edu.jsonl) | 87 | 72 | — | — | — | — | — |
| [unc.edu](../../programs/unc.edu.jsonl) | 96 | 83 | 96 | 94 | 42 | 42 | 22 |
| [usc.edu](../../programs/usc.edu.jsonl) | 207 | 207 | — | — | — | — | — |
| [gatech.edu](../../programs/gatech.edu.jsonl) | 43 | 43 | 42 | 42 | 0 | 0 | 0 |
| [ucsd.edu](../../programs/ucsd.edu.jsonl) | 165 | 165 | 164 | — | — | — | — |
| [bc.edu](../../programs/bc.edu.jsonl) | 55 | 55 | — | — | — | — | — |
| [nyu.edu](../../programs/nyu.edu.jsonl) | 175 | 175 | 175 | 174 | 175 | 0 | 0 |
| [tufts.edu](../../programs/tufts.edu.jsonl) | 83 | 83 | — | — | — | — | — |
| [bu.edu](../../programs/bu.edu.jsonl) | 202 | 199 | — | — | — | — | — |
| [utexas.edu](../../programs/utexas.edu.jsonl) | 144 | 127 | 141 | 141 | 140 | 140 | 103 |
| [ucdavis.edu](../../programs/ucdavis.edu.jsonl) | 125 | 125 | 125 | 118 | 1 | 1 | 0 |
| [uci.edu](../../programs/uci.edu.jsonl) | 86 | 86 | 85 | 83 | 45 | 42 | 29 |
| [ufl.edu](../../programs/ufl.edu.jsonl) | 160 | 159 | 160 | 91 | 112 | 0 | 0 |
| [illinois.edu](../../programs/illinois.edu.jsonl) | 194 | 193 | 1 | 1 | 1 | 1 | 0 |
| [wisc.edu](../../programs/wisc.edu.jsonl) | 223 | 223 | 223 | 217 | 205 | 201 | 100 |
| [wfu.edu](../../programs/wfu.edu.jsonl) | 62 | 62 | 62 | 60 | 0 | 0 | 0 |

## 记录数与表格数的区别

本批使用 [基础培养表](../../plans/README.md)、[规则与补充表](../../requirements/leaf/README.md)、[MIT 学位表](../../requirements/mit-data/coverage.json)、[选项及院系](../README.md) 和 [方向页](../branches/README.md)。同一 URL 在多个输入中出现时要求正文摘要一致。同一课程在多表重复出现仍按位置计数。

- 前两批 CourseLeaf 表和三校方向页在课程行内合计 139,919 次课号。三校表内非课程行另有 123 次文字提及，未纳入该数。MIT 学位表的 2,354 次课号另算。
- 培养表示例为 721 + 119 + 331 + 31，共 1,202 张，22,279 次课号。包括 CMU 没有对应招生目录记录的表。Caltech 两张通用第一年表未分发到所有项目。Caltech 课号按所在课程行计，横跨多个学季时不复制。
- 目录记录、修课示例、课程要求和真实学期排课的统计对象不同。modeled_programs 与 tested_programs 均保留未知。关联网页的项目数无法替代通过毕业、注册和排课检查的项目数。

## 离线复核与定位

```sh
python -B -m university.catalogs.pathways.audit.reach --deep
python -B -m unittest university.catalogs.pathways.audit.test_reach
python -B -m university.catalogs.pathways.audit.reach --school utexas.edu --metric all_four_grid
```

查询先输出该校摘要，再按网址与项目标识给出证据行。查询行可能重复同一项目，汇总时按 program_id 去重。years_with_code 是网址层面的年级集合。--deep 先独立重算各层指纹、项目与网址映射、表格位置和已登记算术检验，再复核本批。
