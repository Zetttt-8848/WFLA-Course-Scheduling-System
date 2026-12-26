# USC 传播、新闻、公关广告与电影制作的培养表

2026-12-26 核对 16 份公开 PDF。覆盖 5 个此前缺少要求证据的目录 ID。每个项目至少有一份培养示例。4 个项目能核到某个具体年级的课号，3 个能在一张图上为四个年级各找到至少一个课号。旧版和新版没有重复计入专业总数。

[Annenberg 本科咨询页](https://annenberg.usc.edu/current-students/advisement-and-academic-services/usc-students-applying-annenberg)有 13 个样表入口、12 份不同文件。传播专业 2015 秋或 2016 春、2016 秋两个入口链接同一文件。文件标题只写前一组。本批再列两份未见于当前索引的学院公开旧图，以及两份电影制作图。

|范围|年级与学期|适用条件|
|---|---|---|
|[Communication](https://annenberg.usc.edu/sites/default/files/2025/08/26/2021%20COMM%204-Year%20Course%20Plan.pdf)|四年和大三起两年|索引写 2025 秋，图内为 2021 秋起，2025 年 7 月修订|
|[Journalism](https://annenberg.usc.edu/sites/default/files/JOUR%204%20Year%20Sequencing.pdf) 和 [Public Relations and Advertising](https://annenberg.usc.edu/sites/default/files/PRA%20%204%20Year%20Sequencing.pdf)|各有四年和大三起两年|2026 秋起，两专业另保留历史版本|
|[电影电视制作 BFA](https://cinema.usc.edu/production/sample_four_year_plan_bfa_production.pdf)|四个年级，第一、第二学期|2013 秋起的新生样图，未标秋春|
|[电影电视制作 BA](https://cinema.usc.edu/production/sample_two_year_plan_ba_production.pdf)|图内两年共四学期|2013 秋起，合计 64 学分，学位 128 含转入学分。图内相对年份保存在 `plan_year`，不换算本科年级|

传播两年图是大三与大四。四年图大四只有类别，不能据此直接指派课号。新闻和公关广告两年图也按大三与大四处理。老 PREL 表的专业名称保留为历史标记，仅借目录关系定位，不跨届补课。电影制作 BA 文件写作 Writing 340，本批保留类别 `writing_340`，不改成另一份文件的 WRIT 340。

## 可直接复核的差异

- [2025 秋公关广告](https://annenberg.usc.edu/sites/default/files/2025/08/26/PRA%204%20Year%20Sequencing.pdf)第二页列 PR 450 的先修为 PR 351B 与 PR 427，图中只有 351A。2026 版先修栏只写 PR 427，另加入 ASCJ 200，指定的高年级 PR 或 JOUR 选修由 20 降至 16 学分。均按文件原值保留。
- 2026 新闻四年图大三秋格内 2 + 4 + 4 + 4 + 4 = 18 学分，印刷总数 16。旧版新闻四年图第 6 栏格内范围 14–18，印刷 16–18。[2026 新闻两年图](https://annenberg.usc.edu/sites/default/files/JOUR%202%20Year%20Sequencing.pdf)第 3 栏格内范围 16–18，印刷为 16。112 个学期栏中 94 栏的范围与印刷总数一致，15 栏缺局部学分，2 栏只部分相交，1 栏不相交。未按总数均摊缺失学分。
- 新闻两年图第一栏 JOUR 207 格内要求同修 321，321 实际列在第三栏。新版两图共修说明把 JOUR 206 的两个一学分实践模块与 307、321 联系起来。两个模块分别搭配 307 或 321 时，格位对得上。若要求每次 206 都同时有 307 和 321，就对不上。真实选课规则仍需核实。
- 新闻四年图专题报道位置明确列五个课号，第二页以后的说明含更长菜单。说明里的无编号音频选项没有补配课号，2 学分的 JOUR 320 未套入 4 或 6 学分对应的选修要求。说明与图各自保留，学分差不解释为学生资格。
- COMM 两图理论三组选一，方法两组选一，ASCJ 再两门选一。每组只用一次，按格关联共有 768 种安排。若同一学期多个格不计顺序，两年图有 384 个不同学期组合。课程表里写 COMM 301，说明页写 COMM 301Lg，两者分列。

## 使用

~~~python
from university.catalogs.pathways.usc_media import records, rules

plans = {p["key"]: p for p in records.load_paths()}
first = next(rules.variants(plans["comm2"]))
fall = list(records.term_options(3, "fall"))
~~~

`records.term_options` 默认只用索引每专业最近的四年与两年链接，返回本栏具名选择。跨学期必须再检查全图约束。单课、明确任选、跨格共用选项、斜线待核、示例、类别与空位分别计数。共 507 个位置，含 12 个空白和 456 个有明确学分的位置。`units` 为格内上下界，`units_by_code` 记录具名选项的差异。该批没有获取学生、班表余位或真实修读频率。

[按文件的来源和指纹](data/sources.json) 与 [逐版本核对](data/checks.json) 分开。所有图第 1 页人工逐格辨读，以 `grid.py` 保存结构，不发布课程描述。脚本在原件上按秋春栏中心复核数字课号，电影制作图按页复核，共 235 次课号提及。这项校验不能证明每个前缀、学分和格位都正确。版面、脚注和规则人工核对。原件变化时重建停止，需人工复核。离线验证只需标准库，重取官方来源需要 PyMuPDF、lxml，下载只应写入本地缓存。

~~~powershell
python -B -m university.catalogs.pathways.usc_media.records
python -B -m unittest university.catalogs.pathways.usc_media.test_media
python -B -m university.catalogs.pathways.usc_media.records --fetch --raw tmp/catalogs/usc-2026/media --out tmp/catalogs/usc-2026/review --reviewed 2026-12-26
~~~

最后一行适用于复核同版快照。复查新材料时使用新目录、实际复核日期及相应版本的格位核对。
