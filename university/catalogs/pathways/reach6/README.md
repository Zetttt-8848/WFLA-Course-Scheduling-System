# 41 校本科专业覆盖，第 6 版

[第 5 版](../reach5/README.md)基础上合并 [USC Dornsife](../dornsife/README.md) 131 份公开 PDF 中 156 条四年方案。按校方目录 ID 去重后，USC 原有 27 个 Viterbi 主 ID 有样表，新增 93 个，合计 120/207。目录主 ID 共 4,332 个，组织展开 4,178 个。详见[逐校表](coverage.json)。

| 指标 | 旧版 ID | 本次净增 | 现 ID | 有正例学校 / 已检查学校 |
| --- | ---: | ---: | ---: | ---: |
| 专业证据 | 3,274 | 93 | 3,367 | 41 / 41 |
| 具名课程清单 | 2,198 | 0 | 2,198 | 29 / 30 |
| 培养样例 | 1,024 | 93 | 1,117 | 26 / 33 |
| 同一样例至少一年带课号 | 687 | 93 | 780 | 23 / 33 |
| 同一样例一至四年各有课号 | 381 | 52 | 433 | 18 / 33 |

沿用原[口径](../union/README.md)，Dornsife 与 Viterbi 属于按学期编排的样例。Dornsife 摘要中的 named_ids 只衡量样例内能否读取至少两个课号，不把它们自动记入独立要求清单，因此 USC 的 named_list 仍为 null。四年指标含通识写作等课号，允许历史版本，要求同一张表的四个年级都能定位课程。Dornsife 只取 2026–27 版会得到 51 个符合的 ID。全版本剔除 WRIT 与 GESM 后有 43 个。

仍有 965 个主 ID 未关联补充资料，2,250 个已关联却未查到样表，含尚未检查的情形。null 表示未检查，0 表示已查来源未匹配。[秋季时刻对照](../dornsife_fall/README.md)是单独的条件实验，不计作学生、教学班、开课学期或注册可行性覆盖。

```powershell
python -B -m university.catalogs.pathways.reach6.coverage --deep
python -B -m unittest university.catalogs.pathways.reach6.test_reach6
python -B -m university.catalogs.pathways.reach6.coverage --school usc.edu --title Physics --metric sample_with_four_year_codes
```

兼容 `school_rows`、`query`、`progress_rows` 和 `provenance`。查看 supplements 对照各校来源、时期与上版差异。
