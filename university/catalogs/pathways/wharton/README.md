# Penn Wharton 本科培养与分班对照

[本科咨询方向清单](https://undergrad-inside.wharton.upenn.edu/concentrations/)说明本科共同授予 BS in Economics。单学位学生至少选择一个方向，最多两个。下列数字按不同单位统计，均为 2026-12-20 查阅的资料。

| 单位 | 数量 | 解释 |
|---|---:|---|
| Penn 本科目录主 ID | 212 | 全校本地目录版本 |
| Wharton 对应 BS ID | 26 | 单独筛选学院和学位，排除协调双学位 |
| 本科方向入口 | 21 | 含一项已关闭新申报的历史方向 |
| 能关联的方向 | 20 | Management 与 OID 分别对应 4 个目录项 |
| 关联的目录 ID | 26 | 含一般方向及下属方向 |
| 有课程清单的 ID | 23 | 不计仅见个别先备课的 LGST、个性化方向和未见单独清单的 OID General |
| 共同培养样表 | 1 | 前两个学年标到学期，第三、四年仅标年级 |

[主目录](../../programs/upenn.edu.jsonl)采用院校目录原标签，不能将每个后缀 BS 的集中方向都视作不同学位。[课程规则](data/core.json)取自[单学位 curriculum](https://undergrad-inside.wharton.upenn.edu/curriculum/)及其分项链接。2017 秋以前入学另有规定，特殊项目和协调双学位需独立核对。多数页面未给统一发布日期。[ESGB](https://undergrad-inside.wharton.upenn.edu/concentrations/)在 Spring 2026 后不再接受新申报，[IVSB](https://impact.wharton.upenn.edu/students/undergraduate-concentration-impact-value-and-sustainable-business/)明示 2026–27 学年开始，未假设旧生自动转换。[共同样表](https://undergrad-inside.wharton.upenn.edu/sample-curriculum/)只存一次，第四年按 senior capstone 归类，不把选项目录回填为某个既定学期。

## 证据和字段

- [43 个来源](data/sources.json)含 URL、查阅日期及原始字节 SHA-256。index 是院系目录，curriculum 是单学位要求，sample 是共同序列。c01 至 c21 按 index 主体的列表项从 1 计数。部分入口需再转至系所详情或方向页面，principal 标明主来源。
- [方向记录](data/concentrations.jsonl)中 blocks 是相应页面复核区间，cited_codes 为来源键对应的正文块序号和抽取的课号。正文块按 main 内非空 p、无内嵌 p 的 li 和 tr、h2–h4 的文档顺序计，排除 aside 和脚本，序号从 1 开始。嵌套或重复的课号按各块保留。主体所见 739 组块内课号引用对应 337 个不同标签，包括交叉列名、先备课、旧号、例外和排除项。不能将出现过的课号当成可选课。
- rules 提取定量片段。one_of 表示择一，额外学分用 CU 表示，credit 和课程门数分开处理。[Business Analytics](https://statistics.wharton.upenn.edu/programs/undergraduate/business-analytics-joint-concentration/)保留 66 行选项与 c 数据收集、a 高级分析、o 优化三个技能标记，单课可以跨多个技能。[Real Estate](https://real-estate.wharton.upenn.edu/programs/undergraduate/undergraduate-concentration/)表中 11 行记录交叉前缀、学分与列出的先备课。斜线分隔的标签共用一行，未判断具体班号是否共用容量。先备栏空标不代表无先备条件。
- [Business Fundamentals](https://undergrad-inside.wharton.upenn.edu/business-fundamentals/)保留 11 门构成、统计课组合、不可双计、年级门槛与秋季席位紧张提示。[MGMT 1010 登记说明](https://mgmt.wharton.upenn.edu/management-101-enrollment-policy/)区分高年级学生申请建议和放开限制的时间。GeBS 和 TIA 两类按校方列出的 12 与 26 行保存，包括已经停开、重复及重新编号的条目。MGMT 2150 对应脚注说明的 2027 春以前旧号 MGMT 2090。
- [Senior Capstone](https://undergrad-inside.wharton.upenn.edu/senior-capstone/)分别列 7 行秋季与 5 行春季选项，含跨两学期的论文路径。additional_pre_all_of_any 内层择一，外层同时满足。LGST 4010 明示 Fall 2026 不开，MGMT 3880 自 2026 秋起不能满足此项。2027 秋起增加 Business Fundamentals 完成条件。已标注的课程安排仍须与当期供给、辅修、方向及批准条件共同验证。

## 与课表对接

[本科九系班表](../wharton_sections/README.md)提供实际公布的班号。按精确课号联结三层信息，逐层去重后再取并集。department_mentions 为已关联方向详情的引用，shared_options 为共同要求部分课号与相应季节选项，sample_mentions 为明确标到相应季节的样表课号。共同要求会按 2027 春改号脚注选用 MGMT 号，不对其他同名课做模糊归并。

| 对照 | 被引用的不同课号 | 在九系表出现 | 不同班号 | 两来源确认 AM/PM |
|---|---:|---:|---:|---:|
| Fall 2026 并集 | 352 | 98 | 228 | 48 |
| Spring 2027 并集 | 350 | 115 | 232 | 0 |

这些数字只能说明能否检索到同号班次。引用含不适用的旧号和例外。不同季节不能相加为学生总量。原文未完整给出核心课联选、换算、审批、所有先修和名额，没有学生记录或选课意愿。筛选后仍需逐项验证。

~~~python
from university.catalogs.pathways.wharton.records import load_paths, term_options, course_matches

profile = load_paths()
first_spring = term_options(1, "spring")
third_year_only = term_options(3)
fall = {r["course"]: r for r in course_matches("202630")}
print([s["section_id"] for s in fall["BEPP 1000"]["sections"]])
~~~

## 复现

~~~console
python -B -m university.catalogs.pathways.wharton.records
python -B -m unittest university.catalogs.pathways.wharton.test_wharton
python -B -m university.catalogs.pathways.wharton.records --fetch --cache tmp/catalogs/wa-core --out tmp/catalogs/wa-core-out
~~~

前两项用标准库离线验收。在线复取另需 lxml 及新的输出目录。已有本地缓存可省略 --fetch。原文不随代码提交，原始字节变化会触发复核。班表独立冻结，复验时核对其版本与文件。
