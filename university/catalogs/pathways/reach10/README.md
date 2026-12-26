# 41 校专业证据第 10 版

[本版快照](coverage.json)在[第 9 版](../reach9/README.md)基础上新增 USC 的[商学院](../marshall/README.md)、[戏剧艺术学院](../drama/README.md)和[音乐学院](../thornton/README.md)。三批可分别复核。沿用原 4,332 个目录 ID 及 4,178 个组织展开 ID，不增加联合专业所属学院、样表、选修方向或转学路径作为新专业。

| 分项 | 前版 | 增量 | 去重 ID | 命中学校 / 已检查 |
|---|---:|---:|---:|---:|
| 补充材料关联 | 4,101 | 41 | 4,142 | 41 / 41 |
| 命名课程清单 | 2,916 | 32 | 2,948 | 34 / 35 |
| 培养示例 | 1,339 | 26 | 1,365 | 28 / 35 |
| 单份示例有年级和明确课号 | 998 | 26 | 1,024 | 26 / 35 |
| 同一份示例前四年各有课号 | 559 | 24 | 583 | 21 / 35 |

USC 的 207 个目录 ID 中，材料关联从 120 增至 161，示例从 120 增至 146，同表四年从 68 增至 92。旧版对该校的命名课程清单未单独评估，新版的该项仅按这三批的清单计数。旧版的 Viterbi、Dornsife 示例未在此自动转换为命名清单。跨批次有一个已覆盖专业，不能将各批命中数简单相加。

原目录中 190 个 ID 未关联本层材料，另 2,777 个已关联但无示例，包括未核查示例的条目。新增关联中，15 个未增加示例。历史样图、年级有序但无季节、方向限制、联合院系及学期表证据分别保留在各来源中。混合年度证据只用于检索，不等于目标年度开课或注册申请成功率。

[商学院秋季分班试算](../marshall_fall/README.md)独立保留，不计作新增专业。接口沿用 `school_rows`、`query`、`progress_rows` 和 `verify`。深检递归核查各冻结版本。

```sh
python -B -m university.catalogs.pathways.reach10.coverage --deep
python -B -m unittest university.catalogs.pathways.reach10.test_reach10
python -B -m university.catalogs.pathways.reach10.coverage --school usc.edu --title "Choral Music" --metric sample
```
