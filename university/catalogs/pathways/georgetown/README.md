# Georgetown | 2026–27 学位页、专业与年级路径

从[本科及研究生总目录](https://bulletin.georgetown.edu/programs/)表体的 343 行筛出标题以 AB、BS、BSBA、BSFS、BSN 结尾且具备学位字段的 76 个公开页面，全部读取。排除了 255 行其他后缀、6 行未列学位字段、6 行标题明确为 Qatar 或 Post Bachelors 的记录。范围不含 BLA、BALS、辅修、证书等，不能据此宣称覆盖所有本科资格。

|指标|结果|计量单位|
|---|---:|---|
|学位页|76|43 AB、17 BS、7 BSBA、8 BSFS、1 BSN|
|连到既有本科专业目录|69|对应招生目录 67 个主记录中的 65 个|
|至少有一个无上述校区或学位标注矛盾的页面|61|招生目录 ID，含其他已标注页面与之并存的情形|
|课程表|161|72 页引用 91 张结构互异的表，共 1,495 行、686 个不同课号标签|
|表内候选组|73|原表的 or 或缩进菜单，未确定规则优先级|
|提及方向的标题|21|含概括标题、重复及可选方向，不代表方向总数|
|官方样表|6|4 个目录 ID，24 个学年或学期块，64 个单元格中 31 个有可识别课号|

## 两类冲突及对照

* 外交学院的 Culture & Politics、International Economics、International History、International Politics 四个 BSFS 页面在总目录里都带 Qatar 学院标签。另有标题中直接带 Qatar 的不同页面。逐一复核了[学院八专业目录](https://sfs.georgetown.edu/academics/undergraduate/majors/)和这四个专业页的课程要求链接，均直接指向本批四页。保留 campus_conflict 与 sfs_link 双重证据，未推断对两个校区一律适用。
* [Computer Science, BS](https://bulletin.georgetown.edu/programs/computer-science-bs/)标题明确指向 BS，总表学位字段混有 Bachelor of Arts。保留 degree_conflict，独立 AB 页仍单列。
* 专业名去学位后缀、大小写和标点，统一 & 与 and。Nursing、East Asian Languages & Cultures 采用复核别名。未强配的七页为 Biology of Global Health、Environmental Biology、Neurobiology、Interdisciplinary Studies 的 AB 与 BS、Studio Art、International Business Regional Studies。最后一项与招生目录的 International Business、Regional Studies 两个 ID 暂无可靠的一一关系。school_label 与原目录 unit_ids 各自保留，名称差异及跨学院合办不强行合并。

## 文件和复现

[数据摘要](data/coverage.json)和[源页表](data/sources.jsonl)给出分母、响应 SHA-256 和访问日期。按 [pages.jsonl](data/pages.jsonl) 的 url 连接来源，index_row 按总表体从 1 起。tables 依次引用 [tables.jsonl](data/tables.jsonl)，ID 为规范化表结构散列的前 20 位，合并相同结构不合并项目。共同核心课程表可能在 52 页重复出现，不能把所有表解释成各专业独有要求。四页没有结构化课程表但有 context 引用。

* 课程行和候选组复用[通用解析器](../../requirements/leaf/tables.py)。课程行依次为原表 tr 序号、类型、组合方式、课号、学分、信号及数量。13 个课程格未识别课号。group 的末位是局部结构简单标记。context 是不含原文的段落链接与规则信号，重复的校级通识段落也计入。方向标题按要求区 h2 至 h5 的联合序号定位。均从 1 起。
* 样表复用[年级解析器](../../plans/parse.py)，periods 内 cells 依次为 tr 序、列号、学分、关系、课号、标记。[Physics](https://bulletin.georgetown.edu/programs/physics-bs/) 和 Biological Physics 的 AB、BS 均只给出前两年。[Computer Science, Ethics & Society](https://bulletin.georgetown.edu/programs/computer-science-ethics-society-ab/)只到第三年有明确课号。护理只列课名，原表总计零无学分含义。没有任何一个样表在四年均列出可识别课号。
* 状态为 reference_only，无实际选课、班次、资格或排课结果。第一、二条为标准库离线验证，重取需 lxml 和 certifi，批量访问低速串行并检查公开访问规则。原始缓存仅本机使用。输出目录必须为新目录。源文件变动后需另行复核。

```sh
python -B -m university.catalogs.pathways.georgetown.records
python -B -m unittest university.catalogs.pathways.georgetown.test_georgetown
python -B -m university.catalogs.pathways.georgetown.records --fetch --out tmp/catalogs/georgetown-review
```
