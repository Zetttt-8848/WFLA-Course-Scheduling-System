# USC Price 的专业、方向和选课条件

2026-12-26 核对 9 个学校公开页面。3 个现有目录 ID 增加要求与具名课单。5 条公共政策方向、3 条城市研究方向和城市研究前后两个版本均不另增专业。来源只列部分里程碑或开课季节，未作为分年培养样例计数。学分、季节、先修只取逐行有依据的值。

|按范围核对|结果|
|---|---:|
|不含单列毕业项目的课程格|222|
|去重课号，保留字面后缀|117|
|明示学分的行|187|
|标明开课季节的行|110|
|其中提到隔年秋季|7|
|另标不定期开设|19|
|先修条件行|16|

## 影响选课的差异

- [公共政策总页](https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/)的方向分配为 20 学分指定课及 8 学分选修。[数据分析方向](https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-public-policy/bs-in-public-policy-curriculum/public-policy-and-data-analytics-track/)明示选修 12 学分，PPD 427L 与 DSCI 250 二选一，余下一门可转入选修。按该例外采取选修三门的局部情景，保留 12 学分条件。该行合并写法不能确认春季及 4 学分是否同时作用于 PPD 427L。PPD 404 的隔年秋季提示含 2026，PPD 344 的提示含 2027。此处均为学院预期。
- 公共政策还要求横向主题课，建议大三完成。不能和方向课重复计算。若每个课号最多一次，法律方向两组各二选一、16 门选修任取 2 门，有 480 种课组，再加独立横向课有 3,420 种。若在申报方向前需满足其他条件，该数不会自动转化为可注册组合。PPD 499 各主题分别保留，但同一课号按最多一次检验。非营利方向关于主题行是必选还是可选的两种读法分别计算。`all_track_units_explicit=true` 只保留完全可核对到 28 学分的方向组合，未核实的学分不会补成 4。
- [城市研究与规划旧版](https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-urban-studies-and-planning/bs-in-urban-studies-and-planning-curriculum/)标题为 2024 秋及以前。[新版](https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-urban-studies-and-planning/bsusp-curriculum-2025-and-later/)写 2025 起，页面标题写 Policy，目录与该页核心区写 Planning。新版本的 10 门核心课合计 36 学分。前置课要求单门字母成绩至少 C，明确可先申报。交通与住房专门化写 16 学分，但各列 1 门必修与 2 门增选时，按所列学分只有 12，缺口单列，未强制补入第 4 门。两个版本的实习说明都明确写 Public Policy majors，故不将其中 140 小时自动赋给城市研究。PPD 245g 与 245、427L 与 427 不自动视为同一标签。
- [房地产开发](https://priceschool.usc.edu/academics/undergraduate/bachelor-of-science-in-real-estate-development/bs-in-real-estate-development-curriculum/)有 39 项选修候选，按每门至多一次、3 或 4 门合计 11 或 12 学分，共有 15,655 个菜单内组合。动态规划计数再用独立穷举核对。批准的菜单外选修、旅行可用性、校级先修和学期重叠未纳入。
- 毕业项目具有单独的任选和串联条件。公共政策需要 96 学分才能开始，论文路线为秋 PPD 497a 与春 497b，各 2 学分。房地产页面写为 PPD 497ab，代码保留原样，分学期学分另存。论文的校内平均绩点与专业成绩门槛分别按文档中 Price 与 PPD 口径记录，未处理任何实际成绩。

## 机器读取

~~~python
from university.catalogs.pathways.usc_price import records, options

rules = records.rules()
law = next(options.track_options(rules["law"], confirmed_units=True))
rows = [r for r in records.courses() if r["explicit_fall"] == 2026]
~~~

`courses()` 每行是一格，多个 `codes` 代表备选。`prerequisites_of_first` 和 `season_scope` 用来界定括号中的约束作用于哪一项。先修外层同时取，内层任选。某学年列出的可选季节没有班号或时钟，不能据此推定当天开班。方向枚举的空结果只表明现有证据下相应口径没有候选。

[来源表](data/sources.json)逐项记录校方 URL、版本、索引范围和已摘取字段的校验值，未取得原始字节，原件 SHA 留空。公开检索摘取时剔除人员信息，未保存原网页。离线复核如下。

~~~powershell
python -B -m university.catalogs.pathways.usc_price.records
python -B -m unittest university.catalogs.pathways.usc_price.test_price
~~~

另有获准使用的同版字段时，按 UTF-8 JSONL 每行 `[key,{"url":url,"rows":[[索引行号,null,课程行或条件行],...]}]` 输入 9 条记录。使用 `--raw 文件 --out 新目录 --reviewed YYYY-MM-DD` 重建。索引行与每个方向的选项边界经人工辨读，若原页重排需重审。
