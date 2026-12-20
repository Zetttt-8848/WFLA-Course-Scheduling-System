# 41 校专业证据对账 | 2026-12-20

本批用 [program_id 对照表](coverage.json)把[此前 29 校](../combined/README.md)与后续增补逐项合并。分母是校方索引中的 4,332 个主记录，含学位变体、联合专业、方向和受限的衔接路径。**41 校都有补充资料，只有 338 个目录 ID 找到单份示例内四个年级各有明确课号的证据。** 此处不计排课模型覆盖率、学生或开班数，不替代官方学位审查。

|累计指标|本批检查学校|命中学校|去重目录 ID|
|---|---:|---:|---:|
|evidence 关联院系、培养或索引证据|41|41|2,869|
|named_list 解析出具名课程表或列表|25|24|1,882|
|sample 关联一份或以上培养示例|30|23|930|
|sample_with_year_code 示例有明确年级及课号|30|20|613|
|sample_with_four_year_codes 一份示例四年均有课号|30|14|338|

各指标可能交叠，不能相加。余 1,463 个 ID 没有本层补充资料，1,939 个虽有关联但没有本层样表，含尚未查表的情形。样表不自动算要求课程清单，文字中出现的个别先修课也不算。已有 4,178 个 ID 具备扩展组织线索，与培养资料独立。计数 0 表示已执行相应结构检查但未命中，null 表示本层未作对应检查。两者均不能断言校方没有相应资料。对目录 ID 重复出现的不同学位、样表、开课季及网页只计一次。四年指标不会拼接多条路径。目录与学年、跨校项目的例外保留在各层。

## 本轮增量

|来源与适用时间|目录 ID|具名清单|样表|年级课号|单表四年|
|---|---:|---:|---:|---:|---:|
|[Cornell](../engineering/README.md) Fall 2026 入学，只有学期标签|14|—|14|0|0|
|[Vanderbilt](../engineering/README.md) 2026–27|8|8|8|8|8|
|[Tufts](../engineering/README.md) 2026–30 毕业届别表单索引|16|—|—|—|—|
|[Emory](../transitions/README.md) 2026 年 2 月手册中的顺序双学位入口|1|—|—|—|—|
|[UChicago](../chicago/README.md) 2024–25 起学位修订及未标年课程列表|1|1|—|—|—|
|[Georgetown](../georgetown/README.md) 2026–27|65|61|4|3|0|
|[Michigan](../michigan/README.md) 未标年示例与 2025–26 年册|1|—|1|1|0|
|[Harvard](../departments/README.md) Fall 2021 要求样表|1|—|1|1|1|
|[Princeton](../departments/README.md) 2025 届起，分届别|2|—|—|—|—|
|[Duke](../departments/README.md) 2026 秋入学新旧版|1|—|—|—|—|
|[Virginia](../departments/README.md) 2024 年 8 月更改微积分及未标年要求|1|—|—|—|—|
|[USC](../viterbi/README.md) 2025–26，含后段方向片段|26|—|26|26|15|

Georgia Tech 的 42 个 co-op 表 ID 和 11 个转入专业都在原关联集合，计数不增加。Emory 的入口本身不独立授予专业。Georgetown 仅有校区标注冲突页的 ID 为 4 个，另有学位标注冲突的 CS 主记录也有无矛盾的独立页面。通用核心表也属于 named_list。USC 与 Michigan 只计样表列，不将少量手工复核的规则例子当成完整清单。Tufts 尚未逐份解析按届表单。

## 可复核的检索

```sh
python -B -m university.catalogs.pathways.union.coverage --deep
python -B -m unittest university.catalogs.pathways.union.test_union
python -B -m university.catalogs.pathways.union.coverage --school usc.edu --metric sample_with_four_year_codes --title Computer
```

默认重建指标，--deep 还复核上游冻结快照。--out 指定未存在的 JSON 文件可独立导出。query(school, title=..., metric=...) 逐项目返回来源链接，未匹配为 []，指标未纳入为 null。prior_sources 是相对于 university/catalogs 的上游目录，supplements 是仓库相对路径和补充资料的名义时段。网页的实际版本、访问日、未标年或跨年度规则应查来源字段。directory_term 单指索引年版。progress_rows() 提供 41 条累计记录，不可与以前批次相加。

## 与排课输入的关系

课程需求、课程开设、分班和实际注册各自独立。Michigan 与 USC 在各自 records 模块通过 term_options(year, season) 返回同一方案同季的候选组合。Harvard 按 table 和 semester 组合。关联开课数据时先核 school_id、学期、校区和完整课号，逐格处理替代和角色，保留未匹配课号、选修位置、实验或讨论班依赖与教室未知。系级预览不表示最终开课。没有班次、名额、资格、教学周或冲突资料时，不能从样表直接得出学生分班或可执行的整校课表。
