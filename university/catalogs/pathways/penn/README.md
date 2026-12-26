# Penn 本科培养表与学分负荷

截至 2026-12-26，对照 [校方本科专业索引](https://catalog.upenn.edu/undergraduate/programs/)在项目中冻结的 212 个主 ID。[核对结果](data/coverage.json)保留未匹配项、规则、补充材料及来源网址。**211 个 ID 有补充证据，184 个有至少两个课号的独立课程清单。43 个 ID 有含明确年级和课号的样例，其中 14 个有同一份样例第一至四年各出现课号。** 有样例的 ID 包含 1 个仅有回顾性汇总的项目。各列重叠，不宜相加。录取届别、目录版次、实际开学学期和学生的选课史是四种不同信息。

|证据层|结果|限制|
|---|---:|---|
|校级项目页题名及链接一致|196|179 页说明适用 2026 秋及以后入学者，2 页仅有 2026–27 标志，15 页未取到年份。项目内的其他时间限制另存|
|协调双学位及衔接|10|按原页面段落顺序核对，衔接不保证录取|
|Communication 方向|4|[方向规则](https://www.asc.upenn.edu/undergraduate-program/communication-major-requirements/concentrations)和四份官方清单共 80 条方向与课号关系，涉及 52 个课号|
|MELC 补充|1|Arabic 的 2026 秋起语言规定保留原始号段。Hebrew & Judaica Studies 2025–26 与现有主索引题名有别，留作历史参照，不连新 ID|
|学校编排样例|42 份|41 份八学期表和 1 份十学期表，共 338 学期。13 份同表四个年级均有课号|
|仅有工作量|160 份|152 个 ID，1,195 学期，不进入样例分子|
|回顾性样例|1 个 ID|仅存 [VIPER 页面](https://www.viper.upenn.edu/academics/sample-schedules)全页计数和是否覆盖四年。无个人路径、姓名或逐人统计|

## 如何判断一张表能提供什么

* `pages()` 返回校级页的结构化投影。正文中报出的学分小计与单项学分分开。校级页明确给出课号的清单行共 5,205 条，1,888 个不同课号。具名清单按同一份规则表至少两个不同完整课号判定。示例格出现课号不自动补进清单。课程范围保留范围标记，不扩写成一串确定课号。课号间关系、等效、学分上限或成绩等条件若需用于正式审核，仍须核对原文。
* `load_templates()` 单列 [BA](https://catalog.upenn.edu/undergraduate/programs/history-general-history-ba/) 等 143 份仅有秋春总量的八学期负荷表，以及 BAAS 的 17 份秋春夏负荷表。后者有 9 份非全日制和 8 份全日制，学年为空。部分学期细分 `part_detail` 已包含在总行中，不重复相加。这些表不能与独立的课程清单相乘构造按年课程需求。
* `load_paths()` 提供学校编排表中的 1,154 行，其中 510 行有明确课号。原始 `items` 保留条目位置、连接语义、CU、选择或备注标志。目录表的 `bundles` 将无独立学分的连续替代行、并列行或菜单按版面归组，避免把每个印刷课号都当成一次选课。例见 [Bioengineering 选择组](https://catalog.upenn.edu/undergraduate/programs/bioengineering-bse/)和 [Nursing 并列格](https://catalog.upenn.edu/undergraduate/programs/nursing-bsn/)。`review`、有条件替代、自由选修和跨列编号仍需人工确认，菜单可能只列部分选项。
* 按校方 Course Units 计，不换算课时。336 个样例学期的行和与学期数相符，40 份全表与所有学期均可复算。Computer Engineering 和 Chemical and Biomolecular Engineering 各有一个第二年春季的选择组未取得独立 CU，不从差额反推。用 `exact_cu=True` 可只保留通过全表核算的样例。数值相符不代表课程、先修或毕业审核完整。
* [NHCM 文件](https://www.nursing.upenn.edu/live/files/2387-nhcm-pos-fall-2023-and-laterpdf)前两页的 51.5 CU 示例包含两门按需语言课。文件名 2023 秋起，首页写 2022 秋起，保留两个标记。第 3 页称 NURS 4000 在奇数年份春季开设，另有审批条件。样例没有固定实际起始年份，不能把相对第四年春季直接映射到任意公历年。
* [DMD 招生提示](https://catalog.upenn.edu/undergraduate/programs/digital-media-design-bse/)指明最后一届为 2026 秋，2027 秋由 [Visual and Interactive Computing](https://catalog.upenn.edu/undergraduate/programs/visual-interactive-computing-bse/) 接替。两个目录 ID 均保留，后者的 2026 通用指导语与具体招生期冲突，`temporal_review` 提示另核。两个生物工程学位的项目要求有 2020 秋起标记。16 页明确说明 2027 秋起高年级综合课新增商科基础先修要求，只记录实际观察到的页面。
* `supplement.communication_options()` 从每个方向公布的 COMM 表中列举三门不同课程且至少两门在 3000–4999 的局部组合，四个方向分别有 2,600、77、390、880 组。允许按页面明列的学期筛选，空列表表示该投影没有明确学期。尚须另补两门经批准的非 COMM 课。此处不使用须系方许可的 COMM 3999 或 4797 途径。组合个数不能解释为参与人数、可行班次或真实共选。

## 来源和复算

[项目页](https://catalog.upenn.edu/undergraduate/programs/)、[协调双学位](https://catalog.upenn.edu/undergraduate/interdisciplinary/coordinated-dual-degree/)及[衔接](https://catalog.upenn.edu/undergraduate/interdisciplinary/coordinated-submatriculation-programs/)使用公开检索中校方原网址下的文本。目录服务器没有提供可存档的完整页面字节，`originals_sha256=null`。学校其他公开页面与 PDF 对照到段落或页码。保留事实和投影，未再分发原文件。校方索引可能截断、重复或滞后，特别是学期表缺失时无法判断校方是否另有表。公开文件哈希统一按 LF 复核。

`data/fields-*.jsonl` 的每行对应一个专业页，行号是公开检索结果正文起算的 1 基索引，非源 HTML 行号。网址只接受目录地址或 `index.html` 别名，题名一致。每张表在一个结果内读取，不跨结果拼接学期或年级。两个项目用同题同链接的另一条结果取得独立要求表，分别标注。政策注明原页、检索配置及所在行。研究者如已合法取得相同检索文本，可按 `profile/sha256(目录URL).txt` 分目录放置，首行完整标题与括号内链接，次行检索元信息，后续为正文。检索词见汇总表及 `proof.QUERIES`，通常按目录 URL 限定站点，第 3 种按本科项目根目录检索。用 `--from-index 目录 --out 新目录` 重新投影，变化需人工核对。方向与跨学位补充事实在 [communication.json](communication.json) 和 [supplement.py](supplement.py) 逐项记录。

```powershell
python -B -m university.catalogs.pathways.penn.records
python -B -m university.catalogs.pathways.penn.records --name "Computer Science, BSE"
python -B -m unittest university.catalogs.pathways.penn.test_penn
```

```python
from university.catalogs.pathways.penn import records, supplement
options = list(records.term_options(1, "fall", exact_cu=True))
for major in supplement.communication():
    menus = list(supplement.communication_options(major["program_id"], advertised_term="Fall 2026"))
```

`programs()` 遍历原分母，`support()` 逐指标返回 ID 与网址，`progress_rows()` 仅供本批引用。排课还需独立核对实际开班、先修、联选、容量、上课时间及教室可用性。
