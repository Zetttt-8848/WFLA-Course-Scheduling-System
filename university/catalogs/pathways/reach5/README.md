# 41 校本科专业覆盖，第 5 版

在[第 4 版](../reach4/README.md)的相同目录分母上补充[密歇根安娜堡工程学院](../annarbor/README.md)和[塔夫茨大学](../tufts/README.md)，按 school_id 和 program_id 去重。4,332 个主 ID 与 4,178 个单位展开条目不变。详见[逐校表](coverage.json)。

| 指标 | 旧版 ID | UMich 净增 | Tufts 净增 | 现 ID | 有正例学校 / 已检查学校 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 专业证据 | 3,189 | 18 | 67 | 3,274 | 41 / 41 |
| 具名课程清单 | 2,116 | 18 | 64 | 2,198 | 29 / 30 |
| 培养样例 | 1,003 | 18 | 3 | 1,024 | 26 / 33 |
| 同一样例至少一年带课号 | 684 | 0 | 3 | 687 | 23 / 33 |
| 同一样例一至四年各有课号 | 379 | 0 | 2 | 381 | 18 / 33 |

1,058 个主 ID 在当前口径未关联材料，2,250 个有关联但未找到按期或年安排的样例。后者增加 64，源自新增的 85 个证据关联与 21 个样例之间的差额。null 为未检查，0 为已查来源未匹配。

密歇根 18 个新增工程 ID 仅有按顺序的学期，不赋年级或季节。含有学分冲突或栏位疑问的样表仍保留为有出处的材料，生成候选时须查原批的 review 与 credit_check。塔夫茨原先依赖工程学位表索引的 16 个主 ID 均已关联补充院系页，故 tufts_index_only 降为 0。部分院系正文仍无详细学分表。83 个招生目录主 ID 包含学位类别匹配及同一专业的语言方向。其 25 组环境学方向选课组合没有日期，不计培养样例。名称、院系关联和具名课号都不证明已有当季班次、实际联报或可排。

```powershell
python -B -m university.catalogs.pathways.reach5.coverage --deep
python -B -m unittest university.catalogs.pathways.reach5.test_reach5
python -B -m university.catalogs.pathways.reach5.coverage --school tufts.edu --title Chemistry --metric sample_with_four_year_codes
```

接口保持 `school_rows`、`query`、`progress_rows`、`provenance`。报告的 `supplements` 指向分校数据与适用时间。不同届别和未标年的材料保留各自限定。
