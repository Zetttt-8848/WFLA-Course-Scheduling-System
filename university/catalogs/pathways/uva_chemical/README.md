# 弗吉尼亚大学化学工程本科路径与先修版本

2026-12-26 复核。与上一批工程共用原专业目录键。化工只计 1 个正式项目 ID。4 份模板覆盖校内 30 个学期位置、163 个课程或选修格，其中 132 格有具体课号，60 格给出整格学分。单列的前置 9 格不计入这些数。未取得真实排课、在读年级人数、共选率或个人记录。

## 时间边界

- [工学院化工本科页](https://engineering.virginia.edu/department/chemical-engineering/academics/undergraduate-programs/bs-chemical-engineering) 列出 2025 秋以前和以后两组链接，各有普通、数据分析、生物技术、宽口径及医学预备五项。本次没有读取 Box 文件，不能把其他公开样图绑定到某个入学届别。
- 同页加速三年方案本身未标年份。AP 或既往大学学分 29 先行，校内按顺序为 18、17、17、17、15、15 学分。29 + 99 = 128。标题未注明秋春或具体年级，字段留空。CHE 4474 与 4475 共占一个 3 学分位置。ENGR 1624 与 STS 1500 等按表保留，不能直接用当前共同要求替换。
- [普通](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_general.pdf)、[生物技术方向](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_biotech.pdf)、[医学预备建议](https://engineering.virginia.edu/sites/default/files/_common/departments-programs/che/UVAEng_CHECurriculum_premed.pdf) 均为 2023-11-17 的完整四年秋春图，每图 43 个位置。仅据脚注及第二页填入能明确对上的化学课和物理课程组学分。医学预备图将有机化学实验分为两格，未按另两图的一门实验套值。医学预备只记指导路径，年级覆盖依据来自普通方案。

## 版本复核与排课输入

`records.load_paths()` 按同一专业、不同 route 与文档日期返回。`screen.variants(plan)` 每次固定整组选择。物理二有一门或两门成组两种选法，物理化学有 3 个标签，其中 CHEM 3410 与 3610 被图列为交叉开课。三图各 6 个标签组合，加速表 1 个，19 个组合不等于 19 种独立需求或班别。`screen.chemistry_routes(records.rules())` 枚举整套替换的 6 个具名选择，每套 17 学分。不能混选两个序列凑总数。AP 化学学分不自动免去 CHEM 1411 和 1421 实验。

校方网页和旧图分别给出 22 行 CHE 先共修条件。层间取全部，层内任选。3 行有差异。

| 课程 | 2023-11-17 图第二页 | 未标年的院系页 |
|---|---|---|
| CHE 3347 | 首组选项含 CHE 2246 | 对应位置为 CHE 2216 |
| CHE 4445 | 两组均在先修栏，含 BME 3240 选项 | 第二组为共修，两组均不列 BME 3240 |
| CHE 4448 | 可见 BME 3240 与 MAE 3140 选项 | 仅列 CHE 3322 或许可 |

`screen.screen(variant, records.rules())` 只考察模板明确列出的 CHE 约束。先修要求在前，共修默认允许已修。改用 `co_mode="same_only"` 将出现两处复核项，CHE 2202 与 CHE 2216 所需数学课在图中排得更早。两种解读并存，学校是否接受前置学分未另证。保留专门主题、授课许可和修读身份的不确定性。`screen.progression` 只用计数验证网页列示的 10 门进度条件与 12 门核心课的关系，不输入个人成绩。上述检查均不构成录取、毕业或注册资格判断。

## 复现

~~~powershell
python -B -m university.catalogs.pathways.uva_chemical.records
python -B -m unittest university.catalogs.pathways.uva_chemical.test_chemical
~~~

`data/sources.json` 保存校方网址、日期与索引定位。公开索引可读，未取得原始字节，来源 SHA 保留空值。`data/coverage.json` 记录发布文件与目录映射指纹、各方案首个具名组合的四种文档与共修口径检查。

如另有合法取得的同版片段，按 UTF-8 JSONL 每行 `[key,{"url":url,"rows":[[索引行号,页号或null,文本],...]}]` 准备四个来源，以 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD` 运行 records。索引行号依赖当次视图。图的列顺序与第二页先共修栏边界由人工核对，各来源分别抽取课号、学分及规则，3 份 PDF 共用字段逐行比对。版本变化需重新核对。离线验证无需原文件。
