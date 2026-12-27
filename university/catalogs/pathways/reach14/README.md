# 第十四版本科培养证据核验

[逐校核对表](evidence.md) · [复核前的 115 条](cohort.csv) · [仍缺依据的 10 条](remaining.csv) · [按年级和学期定位的课程](anchors.csv) · [41 校统计](coverage.json) · [上一版](../reach13/)

**What changed.** The review checked all 115 program IDs without links in release 13. Public university material supported 105 additional IDs. Only 20 of the 105 have an explicit 2026–27 or Fall 2026 source. Seven have identifiable course codes in two or more named academic terms. No new term sequence in this release has an explicit 2026–27 or Fall 2026 label. Ten IDs remain outside the supported set.

The unit is an admissions directory ID. One degree may appear under several IDs. A document can establish a single rule, an option, or a historical example. Actual student requests, instructor availability, rooms, enrollment and campus-wide scheduling feasibility remain unverified.

## 计数口径

截至 2026 年 12 月 27 日。沿用第十三版 41 所学校、4,332 个招生项目编号和底层目录学年。先按每所学校的全部原始编号减去有来源的编号，得到 14 校 115 条缺口，再查官方本科公告、院系教学页、学院手册及校务文件。发现原目录含研究生项目时也保留原分母。没有按结果删改目标学校、专业、样本或资源。

|版本|至少一项正文依据或既有资料关联|具名课程|培养样表|有年级课号|同表四年均有课号|
|---|---:|---:|---:|---:|---:|
|第十三版|4,217|3,017|1,409|1,062|607|
|新增|105|52|7|7|4|
|第十四版|4,322|3,069|1,416|1,069|611|

关联一栏核对 41 校，其余四栏各沿用 35 校已检查范围。未检查的指标仍为 `null`。新增 12 校的证据，另外 29 校的记录保持一致。原分母中还有 10 个未关联编号、2,906 个已关联但无样表的编号。样表栏仅反映资料中能核对的例子。不同版本沿用当时的提取规则，本批更具体的依据标准也不回填到旧版。

**这些数字不能作为真实全校排课可行率。** 学校是否通过 95% 验收仍需要逐校冻结的真实全量需求、资源、规则、完整排课及独立校验。新增资料不修改原有建模项目数、测试项目数和任何学校的验收状态。

## 学年与证据层级

|有该种直接来源的新增 ID|关联|具名课程|样表|年级|四年|
|---|---:|---:|---:|---:|---:|
|明确 2026–27 或 2026 秋|20|11|0|0|0|
|历史版本|29|18|1|1|1|
|旧届起适用|4|3|1|1|1|
|未明确学年|54|20|5|5|2|
|2027 春起的提案|3|0|0|0|0|

五个项目同时有两类来源，故本表各行不能相加。按互斥组合复算，19 个只有当版，27 个只有历史，2 个只有旧届起，49 个只有未标年，3 个仅未来。另有 1 个当版及未标年、2 个历史及未标年、2 个旧届起及未标年。学年标签按来源逐条绑定，页面版权年份、申请横幅、当前抓取日均不能设定培养版本。旧届起仅表示原件标明适用某个较早入学届别及以后，仍须核查当届规则。仅有文件名或档案日期时，说明中单独记录了依据与局限。

- **关联** 至少有一条可读的校方本科培养材料，范围可以小至课程组、选项、转学分条件、教学环节或学位路径。未来提案只保留资料链接。目录中项目同名、学位不同、仅有搜索摘要、网页失效或用途纯属背景均不增加该项。
- **具名课程** 在同一可用来源中保留至少两个不同的明确课号。课号可来自二选一、选修或示例，不能当作全体学生同时必修。没有按标题猜测课号。
- **培养样表和年级** 在同一来源中至少有两个明确的年级与学期组合，并且各有课号。只有第一学期、只有开课季节、仅标第一或第二学期而无法核对秋春的表格均未补齐。新增七份材料有 41 个可逐格追溯的课号位置。这里只摘录定位用的最少课号，不复刻完整课表。
- **四年** 同一份样表的第一至第四学年各有一个以上明确学期课号。一份计划有多个年级不代表该专业每年级真实学生均已建模。

## 边界与反例

- [Georgetown 国际商务区域研究 BSBA](https://bulletin.georgetown.edu/programs/international-business-regional-studies-bsba/) 中，International Business 是主项，下方有两种选择。招生目录另有 Regional Studies 编号。对照 McDonough 学院、学位、原目录定位和同一页的专业表，两个编号均可关联，只有具体方向增加具名课号。[既有提取结果](../georgetown/data/pages.jsonl)保持原样。核验时复用 2026 年 12 月 20 日保存的原页，SHA-256 与[原来源清单](../georgetown/data/sources.jsonl)一致。
- [USC 的 Human Technology Interaction](https://iovine-young.usc.edu/learn/undergraduate/bs-in-human-technology-interaction) 和[跨学科创新 BS](https://iovine-young.usc.edu/learn/undergraduate/bs-arts-technology-and-the-business-of-innovation) 在第一轮只看到索引说明。第二轮从两个公开页面直接返回的课程 JSON 中分别核到技术课程组选项和总学分结构。两次请求的每页字节摘要一致，不据此推定适用学年。
- [Illinois 工程物理 BS](https://www.senate.illinois.edu/2019-2020/20200210senate/EP20100_FINAL.pdf#page=9) 的校务文件第 4 页写明专业与 2020 秋，第 9 页为课程表。[工程学院说明](https://advising.grainger.illinois.edu/degree-programs/changing-majors)可核对旧名称。新版 Physics BS 索引未作为当届附加依据。
- [Michigan 护理学院](https://nursing.umich.edu/academics/BSN)区分新生与转学路径，并明确临床轮转起点。动态计划未读到课号，两份旧手册链接本次直读返回 404，只按本科培养内容计关联。
- CMU 的 [Global Studies](https://www.cmu.edu/dietrich/history/news-old/2019/projects-tackle-challenges.html) 只保留 2018 秋毕业项目的院系报道。另有 [Environmental Policy](https://www.cmu.edu/admission/majors-programs/undergraduate-program-finder) 的附加主修。未将索引里旧课号直接套到原址已更新的课程 PDF。数学与统计联合学位仅有旧目录索引线索，仍在待核表。
- [Emory 法学院手册](https://law.emory.edu/_includes/documents/sections/student-life/emorylaw_studenthandbook_18-19_180507_approved.pdf#page=30)第 29 至 30 页列出 2018–19 年 Emory College 的 BS 与 JM 联合规则。[法学院现行说明](https://law.catalog.emory.edu/lawprograms/masteroflegalstudies/mls)确认 JM 为 MLS 旧名。只关联历史 BS，不延伸到 BA、同页的 Georgia Tech 或本届录取。
- Cornell 的 BANA-MS 为研究生项目。Penn 的新旧希伯来语方向名称存在差异。上述两条及其他未解原因均可从[剩余清单](remaining.csv)追溯，未调整分母。

## 复核过程与文件

[第一轮](reviews/)有 231 条观察和 176 个含锚点 URL。`review` 命令只重放这次原始判定，其中 105 条关联候选包含只能从索引看到的材料。7 个候选在第一轮只有索引证据。[第二轮](rechecks.jsonl)按稳定 ID 另添 7 项核对、12 条观察，其中 6 项进一步核对索引候选，另 1 项重查旧学位名称。旧记录未被替换。初查候选和最终关联均为 105 个，但成员不同，CMU 的旧索引退出，Emory 的本科法学旧路径补入。合并后是 243 条观察、184 个含锚点 URL 和 180 个去掉页码等片段后的文档地址。文档地址不等同于独立学位，也未按跨地址内容去重。

- 179 条 `reader` 观察来自可阅读的校方网页或 PDF，有些通过公开阅读器的已索引版本取得。17 条 `page` 观察来自 11 份有原始字节校验值的资料。其余 41 条 `index` 和 6 条 `http_404` 不计入。后两者表明本次核对状态，无从断言页面永久失效。
- 本批 122 条观察、104 个含锚点 URL 满足关联口径。按指标、编号、来源网址去重有 194 组。手机或浏览器显示版本、课程目录后续更新和搜索缓存均可能不同。公开仓库只保留复核所需的事实、课号、定位、链接及已记录的校验值，不发布第三方原始文件。
- 本次对 11 个有字节校验值的文档作了原件核对。3 份取自先前保存的校方公开资料，8 份从校方再次读取。原始摘要、HTML 或课程 JSON 的指定事实标记及 PDF 指定页的标记均一致。其他阅读器、索引记录未作原件字节重放。
- [decisions.py](decisions.py) 校验规范化文本摘要、学校域名、版本、分母和原始证据。[audit.py](audit.py)直接读取 CSV 与 JSONL，独立重算 194 组和每校增量，未调用关联逻辑。该校验检验记录和计算的一致性，无法代替再次阅读每个网页或校方对规则的确认。

## 本地重放

从仓库根目录使用 Python 3.11 或以上版本。默认重放只读取已发布文件，不会联网。常规校验重建汇总、逐项证据、剩余清单和学期定位四个文件并逐字核对。`--full` 另从全量目录重建旧版缺口、逐 ID 比较新旧证据。 `--deep` 再递归调用以前各版校验。

```powershell
python -m university.catalogs.pathways.reach14.review --school usc.edu
python -m university.catalogs.pathways.reach14.coverage
python -m university.catalogs.pathways.reach14.coverage --full
python -m university.catalogs.pathways.reach14.coverage --deep
python -m unittest university.catalogs.pathways.reach14.test_reach14
```

查询可按学年和指标限定到单条来源。无来源时为 `[]`，原先没有核查该指标时为 `null`。`--added-only` 只看本批新增关联，`--reviewed-only` 还包括本次没有关联的 ID。历史查询可沿用第十三版已标注来源，不给更早的未分类来源分配学年。导出只写新目录，防止覆盖旧证书。

```powershell
python -m university.catalogs.pathways.reach14.coverage --school usc.edu --added-only --metric sample_with_four_year_codes
python -m university.catalogs.pathways.reach14.coverage --school cmu.edu --reviewed-only
python -m university.catalogs.pathways.reach14.coverage --school illinois.edu --period future
python -m university.catalogs.pathways.reach14.coverage --bundle tmp/new-reach14-review
python -m university.catalogs.pathways.reach14.sourcecheck
```

最后一条只列出原始字节已核验的公开文档。若另持有与清单对应的本地文件，可对 `sourcecheck` 加 `--file 文件路径`，校验 HTML、PDF 或 gzip 解压后的摘要。HTML 另核公开正文或指定的课程 JSON 位置。可选 `--inspect-pdf` 使用 PyMuPDF 检查指定页面的事实标记。字节改变时会拒绝复用旧校验值，须按新版本独立复核。
