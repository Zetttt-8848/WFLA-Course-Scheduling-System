# Emory College 2026–27 本科专业要求

[校方本科目录](https://college.catalog.emory.edu/)的[院系列表](https://college.catalog.emory.edu/dept/dept/dept)在 2026-12-20 列 46 项，43 个页面含目标专业链接。[院系到页面对照表](data/departments.jsonl)按链接所在位置保留跨院系多次引用。此次只处理 Emory College of Arts and Sciences，学校其他学院或合作路径仍需另外核实。

| 计数单位 | 数量 | 范围 |
|---|---:|---|
| 院系正文中指向本目录 pages 的链接 | 178 | 排除 73 次辅修、3 次跳至另一个部门 |
| 学位与主修路径链接 | 102 | BA、BS、Co-Major、Second Major |
| 去重后的正式专业页 | 90 | 学位栏 BA 72、BS 17、BBA 1 |
| 可关联的专业页 | 85 | 名称规范化 82、显式别名 3 |
| 已关联母表 ID | 77 / 104 | 其中 8 个 ID 对应多个版本或学位 |
| 至少两个带科目标记课号的清单 | 79 页 | 关联 67 个目录 ID |
| 逐条复核规则 | 7 页 | 涉及 5 个专业 ID |

专业页均有校方列出的学分和课程门数。主目录分母包括招生页所列多类合作学位，不能据此推算 Emory College 的专业缺失率。未把历史版本、双学位路线或方向拆作新 ID。

## 识别与例外

- [页级事实](data/pages.jsonl)的 fields 来源为正文首表前三行。hours 与 courses 用二元区间表示，若只给下界，上界留空。校方原表中数字按字面保留，不能以课程门数换算学分。正文题名及摘要表学位另行核对，任何个人、联系方式以及说明原文均不入库。
- [来源](data/sources.jsonl)包括四份基础目录及政策、政治学系额外佐证、46 个院系和 90 个专业页面。以 URL 反查 SHA-256 和采集日。[政治学系](https://polisci.emory.edu/undergraduate/degree-options/qtm-ppa.html)将 Public Policy Analysis 写为 Public Policy and Analysis。另两条别名是 BBA + Quantitative Science/Sciences 与 Neuroscience and Behavior/Behavioral Biology，均检查目录学位。Data Science、Media Studies、East Asian Languages and Cultures、Russian and East European Studies、Global Portuguese Studies 保留原专业名，未与近名招生项合并。
- blocks 为五元组，依次为正文非表格非空段落号、显式科目课号、关键词提示、量词提示、紧跟已有科目的省略前缀数字。段落号及 table_labels 的表、行、列序号均从 1 开始。Oxford 后缀及大小写按原资料保留。922 个不同标签含全称、缩写、旧号等书写变体。258 个省略前缀的数字单独保留，不计入显式标签。先修、共修、学分、替代要求等关键词和引用不能直接用作布尔约束。
- [生物 BA](https://college.catalog.emory.edu/pages/l02v0vAdKKroGnOIgVH3)和[生物 BS](https://college.catalog.emory.edu/pages/omt4q7cJ6FC9dM8K73cS)表头分别列 42、62 小时，正文最低分别为 38、57 小时，未自行认定哪一个覆盖另一个。
- [经济学](https://college.catalog.emory.edu/pages/q5OfgL0VpZ5GI63RXSZi)包括 9 种可选方向，逐方向保留应修门数和选择组。Public Policy 方向例外写 ECON 494，而分级说明指 ECON 394，两处独立保留，不能自动视为同一门课。[CS BS](https://college.catalog.emory.edu/pages/itcHXRrMDWIbMaaMvyet)区分普通路径与 AI，[工程科学](https://college.catalog.emory.edu/pages/fC3EBE71VJWrtFJL0BFZ)按共同核心及三个方向保存，包括地球科学方向实验、配套课和研究类上限。[化学 BA](https://college.catalog.emory.edu/pages/wDjt7Dvw5vWOBaovu9oR)和[化学 BS](https://college.catalog.emory.edu/pages/ij9fkEagXu8ixR2MAeH3)的一年级两种条件入口仅适用于已通过 AP 或 IB 获 CHEM 150 学分者，不扩充为普通学生四年样表。

## 学校政策及读取

[rules.json](data/rules.json)提取[学位与申报要求](https://college.catalog.emory.edu/ecaspolicies/degreereqs)第 1 至 14 段、[负荷要求](https://college.catalog.emory.edu/ecaspolicies/courseload)第 1 至 7 段。包括招生年份与通识版本、专业申报时点、专业和辅修数量上限、常规与获准学分界限、暑期组合。Gold/Blue 仅沿用明确给出的届别边界。专业要求通常以申报时版本为准，跨版需另行确认。

~~~python
from university.catalogs.pathways.emory.records import load_paths, program_pages

pages = load_paths()
econ = next(p for p in pages if p["label"] == "Economics (BA)")
print(econ["structured"]["optional_areas"])
print(program_pages(econ["program_id"]))
~~~

~~~console
python -B -m university.catalogs.pathways.emory.records
python -B -m unittest university.catalogs.pathways.emory.test_emory
python -B -m university.catalogs.pathways.emory.records --fetch --cache tmp/catalogs/emory --out tmp/catalogs/emory-release
~~~

默认使用标准库离线验收。在线复取需 lxml、新的输出目录与临时缓存。已有缓存可省略 --fetch。来源变化须复核。目录提供培养约束与选项的证据，没有学生、班次容量或实时注册数据。
