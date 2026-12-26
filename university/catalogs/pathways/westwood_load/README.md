# UCLA 样表中的每周课程负荷

[计算机科学与工程转学表](https://www.seasoasa.ucla.edu/wp-content/uploads/seasoasa/Sample_CSE_5_2024.xlsx)第 1 条普通路径的第一年春季列出三门课。将其与 2026–27 课程目录按代码逐一核对，下表以每周分钟计。转学表本身没有逐格学分，学分取自课程目录。

|课号及课页|Units|讲课|讨论|实验|课外学习|总量|
|---|---:|---:|---:|---:|---:|---:|
|[COM SCI 111](https://catalog.registrar.ucla.edu/course/2026/COMSCI111)|5|240|—|120|540|900|
|[COM SCI 180](https://catalog.registrar.ucla.edu/course/2026/COMSCI180)|4|240|120|—|360|720|
|[EC ENGR 102](https://catalog.registrar.ucla.edu/course/2026/ECENGR102)|4|240|60|—|420|720|
|已列项目合计|13|720|180|120|1,320|2,340|

[计算机系](https://www.seasoasa.ucla.edu/cs-tentative-offerings/)和[电气与计算机工程系](https://www.seasoasa.ucla.edu/ee-course-term-offerings/)均在 2027 春拟开栏列出对应课号。表中横线表示课程页未列该种活动。该组合可用于同一组课的 39 小时每周负荷代理研究。它没有学生人数、日内时段、实际课外学习日志、作业日期或注册资格证明。

## 分母及覆盖

2026-12-26 检查 [2026–27 目录站点图](https://catalog.registrar.ucla.edu/sitemap.xml) 第 8、9、10 部分的 2026 年课程链接。按以下四个相互重叠的来源选取 344 个目标课号。

* [Samueli](../samueli/) 的 14 张工程新生样表中没有并列或未决标记的单课号，共 113 个。额外 6 条转学生路径参与比对，未改变目标集合。
* [Tassels](../tassels/) 63 张 Fall 2024 样表中的单课号经 44 种前缀对应得到 178 个。缩写对照[官方科目代码表](https://registrar.ucla.edu/faculty-staff/courses-and-programs/department-and-subject-area-codes) 29 个目标值。原前缀到代码的对应由研究者判读，登记同名以外的情况见 `mapping=alias`。
* [2026–27 目录结构](../westwood/) 中 Computer Science、Computer Science and Engineering、Economics、Business Economics 四个专业直接引用 81 个课号。另有 76 个课号被至少 10 个本科目录页直接引用。

339 页同时满足链接、代码、本科、Active、Published 和版本条件。5 个目标未在指定部分找到，详见 [selection.json](data/selection.json)。未找到的课可能有名称或版本差异。目录树全部专业中有 2,073 个引用与这批 URL 和具体版本都匹配，分布在 86 个目录页，另有 522 个引用仅课号相符。量词为出现位置，不能直接当作课程数量。

|样表来源|栏数|可比位置|同栏至少两门可比|可比各课均有课内外时数|且该子集均在对应拟开季列出|
|---|---:|---:|---:|---:|---:|
|工程新生|168|354|117|46|37|
|转学|52|84|30|19|14|
|Tassels|888|562|153|0|0|
|合计|1,108|1,000|300|65|51|

83 条路径对应 46 个目录 ID。1,108 栏含空白暑季。3,416 个位置中有 2,155 个开放类别或无课号位置、150 个多选或待判读位置、62 个落在有问题的整表、28 个学分不符、14 个未取得该课页、3 个前缀待核、2 个模板数字待核和 2 个目录学分为区间。剩余 1,000 个可比位置涉及 260 个课号。916 个与样表学分相符，84 个是没有逐格学分的转学示例。在 300 栏中仅 69 栏全部位置可比，4 栏另有完整课内外时数，其中 3 栏也满足拟开季明确列名。对 300 栏内部两两组合，得到 666 次出现、329 个不同无序课号对。96 次两课均见同季拟开栏，93 次同时有课内外时数。样本来自校方编写的选课建议，不提供真实共选频率。

## 时数和限制

339 个本科课页共 742 条教学或学习活动，724 条直接给数值，3 条为范围，5 条在时数字段同时出现分钟和小时，须逐条以正文同名活动及同一数值复核并采用分钟。10 条缺少可用时数，保留空值。19 条仅在排入时发生的活动给出零至明示时长的区间。329 门可求出已列非课外学习活动的总时长，106 门明确列出课外学习，105 门可把两者相加。

* `contact_minutes` 累计所有已列非 Outside study 活动。它可能包含在线异步教学、实地教学和辅导。模式不明时 `mode=null`。不得将其全部塞进教室或假设按天平均发生。`component_minutes_when_present` 只累计列出的同类活动，缺少某课的课外学习时数时，整组 `outside_minutes` 和 `reported_total_minutes` 仍为空。
* `normative_minutes` 按[校方对 Senate Regulation 760 的说明](https://web.registrar.ucla.edu/cims/courses/glossaryhelp.asp?i=0)以每学分每周 180 分钟估算总量。单独保留该值，不用它推算未列的作业时长。[CH ENGR 104B](https://catalog.registrar.ucla.edu/course/2026/CHENGR104B) 的明列活动合计 960 分钟，学分折算 1,080。[EC ENGR 131A](https://catalog.registrar.ucla.edu/course/2026/ECENGR131A) 两值为 900 和 720。[C&EE 110](https://catalog.registrar.ucla.edu/course/2026/CEE110) 的讨论按是否排入使明列合计在 660 至 720 之间。
* 50 个课程页带有结构化条件，共 50 个先修块、7 个同修块、1 个可同时修读块。保留 AND/OR 层级、原顺序、版本和路径。`course.bundles` 只展开一个块的课号组合。[ECON 103](https://catalog.registrar.ucla.edu/course/2026/ECON103) 示范先修的三种组合和另列的同修课。其他课程的条件可能仅在正文出现，`text_flags` 是关键词提示，未生成注册许可。
* 每栏的 `year` 是样表相对年级。转学后的第一年不与新生第一年合并。工程表按第 1 至 3 季对应秋冬春，Tassels 保留原标及对齐来源。所有 `calendar_year` 为空，`listed_subset_term` 仅在可比子集每门都有唯一明确拟开行时给出。原模板可能早于本目录，含撤课标记的位置也可保留历史课页核对，撤课、横线、空格、带限制、多行与未知分开。拟开不证明有可用班次、可用座位或课间移动可行。

## 调用和复现

```python
from university.catalogs.pathways.westwood_load import records

lookup = records.courses()
for q in records.quarters():
    if q["listed_subset_term"] and q["weekly"]["reported_total_minutes"] and len(q["eligible_codes"]) >= 2:
        print(q["template_id"], q["year"], q["season"], q["listed_subset_term"], q["weekly"])
        print([lookup[code]["url"] for code in q["eligible_codes"]])
```

[groups.jsonl](data/groups.jsonl) 每行保留一个可比课号数至少为二的样表栏。`records.quarters()` 还可查看每个位置、剔除原因、拟开页和行号，`records.pairs()` 按栏给出两两组合，`records.course_links()` 提供具体目录引用位置。每门课页记录原响应 SHA-256、访问日、URL 和版本，[coverage.json](data/coverage.json) 保存字段、来源和校验信息。两条政策链接按公开索引人工复核，只有索引行号，没有原响应摘要。上游三个冻结模块保留样表来源和复算入口。本层没有增加新的专业或培养表分母。

```sh
python -B -m university.catalogs.pathways.westwood_load.records
python -B -m unittest university.catalogs.pathways.westwood_load.test_load
python -B -m university.catalogs.pathways.westwood_load.records --template samueli-106-1-regular
python -B -m university.catalogs.pathways.westwood_load.records --code "COM SCI 111"
```

离线只需 Python 3.10 及以上版本的标准库。新采集仅从公开站点图选取课程页，逐一读取页面内的静态目录数据，遇限制停止。目录版本、来源文档和散列可能改变，需另行复核。已有原始缓存时可将 `--fetch` 替换为 `--from-local tmp/catalogs/ucla-26`。本地原件不随仓库发布。

```sh
python -B -m university.catalogs.pathways.westwood_load.proof --fetch --out tmp/catalogs/load-next
python -B -m university.catalogs.pathways.westwood_load.records --from-directory tmp/catalogs/load-next --publish
```
