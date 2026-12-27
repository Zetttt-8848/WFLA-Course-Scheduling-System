# 第十三版本科专业目录与培养证据

[逐项证据和校方链接](evidence.md) · [可复算汇总](coverage.json) · [第十二版](../reach12/) · [CMU](../pittsburgh/) · [Vanderbilt](../nashville/)

本次核对将 27 个原先没有培养资料链接的招生 ID 与有明确学年的依据关联。**17 个有 2026–27 依据，9 个仅旧版，1 个最早 2027 秋入学。** 计数单位是学校招生目录的项目编号。真实学生人数、开课、容量与校级排课结果均无法依此推断。

## 核对结果

|按 ID 去重|有来源|具名课单|培养样表|年级课号|同表四年均有课号|
|---|---:|---:|---:|---:|---:|
|第十二版|4190|2991|1398|1051|602|
|CMU 增量|12|12|5|5|4|
|Vanderbilt 增量|15|14|6|6|1|
|第十三版|4217|3017|1409|1062|607|

沿用上版的 41 校、4,332 个招生 ID，另 39 校的整行保持不变。仍有 115 个 ID 缺链接，2,808 个已有关联但未取得样表依据，合计 2,923 个未获样表证据。第一项指标核查了 41 校，其余四项各核查 35 校。未核查保留为空。几个指标并不互斥，具名课单无需含样表，同一跨院学位也可能有多个 ID。

|新增来源|2026–27 有依据|仅旧版|未来|仍缺链接的 ID|
|---|---:|---:|---:|---:|
|CMU Pittsburgh|11|1|0|5|
|Vanderbilt|6|8|1|0|

- **CMU** 的 5 个语言项目同时出现于 2024 年专业要求和 2026–27 年培养方向。按 URL 分列，按招生 ID 去重。法语仅保留旧版。统计学的四年级只列类别或通配符。器乐的两条路径共用一个 ID。
- **Vanderbilt** 的 Blair 教师教育两条路径共用一个 ID。Peabody 菜单来自 2025–26，仅作旧版依据。未来 AI 只计有来源。Vanderbilt 的 69 个 ID 有链接，不能当作 69 个现行独立学位或全校真实覆盖。
- **版本界限**。当版指 2026–27 文件，不保证班次开放。旧版可能适用于特定入学届别。上版 4,190 个已关联 ID 继承原学期标注，本批未为其统一标定版本。不能用其中任意一个计数作为校级 95% 验收的分子或分母。

## 查询与复核

在仓库根目录运行。无需联网、网页解析库或原始 PDF。

```console
python -m university.catalogs.pathways.reach13.coverage --deep
python -m university.catalogs.pathways.reach13.inventory --deep
python -m unittest -q university.catalogs.pathways.reach13.test_reach13
python -m university.catalogs.pathways.reach13.coverage --school cmu.edu --title Chinese
python -m university.catalogs.pathways.reach13.coverage --school cmu.edu --added-only --metric sample
python -m university.catalogs.pathways.reach13.coverage --school vanderbilt.edu --period historical --metric named_list
python -m university.catalogs.pathways.reach13.coverage --school vanderbilt.edu --period future
```

- `query()` 默认保留上版调用方式。字段 `sources` 为对应指标的来源链接，空数组表示已核查但未找到，`null` 表示该校这项尚未核查。`scope` 描述整个项目在本批的证据状态，`edition_sources` 仅列与所选指标匹配的来源及各自版本。旧记录的 `legacy_unclassified` 表示未纳入本批逐条定年，`excluded` 附原因。
- `--added-only` 限制在新增 27 个 ID，即使所查指标为空也保留。指定 `--period current`、`historical` 或 `future` 时，只返回本批有相应来源且符合指标的记录。旧版筛选会同时包含 5 个另有当版依据的语言项目。该筛选不能用于判定其他学校是否有当版资料。
- [editions.py](editions.py) 从目录、历史语言表和逐项样表重新建立 32 对 ID 与 URL、90 组 ID 与 URL 及指标。与两个来源模块的独立输出、累积台账三者对比。四年证据必须在同一张样表内成立。该复核共用封存的提取记录，未独立重采全部校方网页。
- `--deep` 追加上版链及两个新来源的逐层校验。用 `--out 新文件.json` 或 `--evidence 新文件.md` 重建汇总或逐项表，已有目标会拒绝写入。

## 资料清点

截至 2026-12-27，[inventory.py](inventory.py) 清点本地 `pathways/*/records.py` 的 52 个模块。45 个已纳入招生 ID 口径，其中 40 个来自历次增补，另有 [Boston College](../boston/)、[分支目录](../branches/)、[Berkeley](../discovery/)、[UCLA Samueli](../samueli/) 和 [Stanford](../stanford/) 经早期台账纳入。[Boston University](../bu/) 采用原生格式，已归入 [combined](../combined/) 的补充层，不另计一个模块。

另 7 个模块提供以下补充证据，不增加培养样表或招生 ID。

|学校|补充研究|
|---|---|
|USC|[Dornsife 同周冲突](../dornsife_fall/)、[Marshall 课间余量](../marshall_fall/)|
|Virginia|[跨学期组合](../uva_pairs/)、[秋春班次](../uva_register/)|
|UCLA|[同栏组合时刻](../westwood_clock/)、[项目和考试日期](../westwood_dates/)、[每周负荷](../westwood_load/)|

命令会输出清单及未归类的新增模块。仅扫描当前工作树，不能据此证明文件已在远端发布。证据只包含必要的短名称、项目标识、原始链接、版本和自编判定。原文页面、PDF 及个人记录均不在本目录中。
