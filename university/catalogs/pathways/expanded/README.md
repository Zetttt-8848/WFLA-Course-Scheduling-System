# 41 校本科专业证据增补核对

2026-12-20 在[上一版](../union/README.md)冻结的 4,332 个 ID 上加入三校资料。对照单位为学校与 program_id，来自校方索引中的学位、项目、方向及少数衔接路径。4,178 个 ID 具扩展单位对应。关联证据只能说明找到了对应资料，实际建模与测试专业数仍留空。

| 证据 | 上一版 ID | 本版 ID | 有正例学校 / 已检查学校 |
|---|---:|---:|---:|
| 任意专业证据 | 2,869 | 2,988 | 41 / 41 |
| 具名课程清单 | 1,882 | 1,972 | 25 / 26 |
| 培养样例 | 930 | 946 | 23 / 30 |
| 同一示例有年级和课号 | 613 | 629 | 20 / 30 |
| 同一示例一至四年各有课号 | 338 | 354 | 15 / 30 |

[覆盖矩阵](coverage.json)有 1,344 个 ID 在本范围未找到关联，另有 2,042 个关联了资料而没有示例。null 表示尚未测量，0 表示检查范围内未匹配。未匹配不能推论校方没有相应要求。每校目录日期与证据版本需分别读取。旧版 Georgetown 校区争议、Tufts 索引级资料、Emory 衔接项目性质等限制继续保留。

- [Illinois](../grainger/README.md)只计目录对应的 29 张图，17 个 ID 有年级与课号，16 个具备四年覆盖。与原 ID 去重后增加 16 个有样例 ID。不将历史图、专业分支或先修提示重复纳入课程清单。
- [Penn](../wharton/README.md)增加 26 个方向及轨道 ID，其中 23 个有具名清单。共同课程计划不摊到各方向。[九系表](../wharton_sections/README.md)只提供课程供给与时间交叉证据，不单独为专业加分。
- [Emory](../emory/README.md)本科目录 90 页，77 个新 ID。规则部分至少两个独立显式科目课号的 ID 有 67 个。此前工程衔接路径计入证据，合计 78 个。AP/IB 条件入口不计为四年培养样表。

~~~console
python -B -m university.catalogs.pathways.expanded.coverage --deep
python -B -m unittest university.catalogs.pathways.expanded.test_expanded
python -B -m university.catalogs.pathways.expanded.coverage --school upenn.edu --title Analytics --metric named_list
~~~

沿用旧版 METRICS、prior.reach.schools()、school_rows、query、verify 和 progress_rows 接口。query 保留目录链接、支持资料链接、适用期与相对文件路径。查不到相关记录时，已检查领域返回空列表，尚未测量的领域返回空值。各校按证据层聚合的 supplements 只说明可用资料，不表示每个 ID 都匹配所有补充来源。
