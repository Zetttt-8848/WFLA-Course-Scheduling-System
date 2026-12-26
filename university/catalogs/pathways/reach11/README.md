# 41 校专业证据第 11 版

2026-12-26 将 Virginia 的 [教育](../uva_education/README.md)、[工程](../uva_engineering/README.md)、[化工](../uva_chemical/README.md)、[建筑](../uva_architecture/README.md) 和 [数学](../uva_math/README.md) 5 个批次按原专业 ID 与 [第 10 版](../reach10/README.md) 做并集。只更新 Virginia 补充证据，不替换院系目录。学位变体、联合专业、方向和受限入口都可能是原目录独立 ID。固定分母 4,332，组织线索展开后 4,178。

| 指标 | 第 10 版 | 本轮增加 | 第 11 版 | 命中校 / 已核校 |
|---|---:|---:|---:|---:|
| 关联资料 | 4,142 | 23 | 4,165 | 41 / 41 |
| 具名清单 | 2,948 | 18 | 2,966 | 34 / 35 |
| 培养样表 | 1,365 | 13 | 1,378 | 28 / 35 |
| 样表含年级及课号 | 1,024 | 8 | 1,032 | 26 / 35 |
| 单表一至四年级均有课号 | 583 | 3 | 586 | 21 / 35 |

仍有 167 个专业 ID 未关联补充资料。另 2,787 个已关联但未取得样表，含尚未检查的情形。所有目录 ID 中共 2,954 个无已登记样表。分项会重叠，不能相加。不同院校的相同专业名不合并，提前毕业、分流与转入模板不据序号推年级。命中不等于课程可用、学生分配或整校排课达标。

Virginia 的 87 个原专业 ID 都有补充资料。其中具名 72、样表 26、年级课号 19、单表四年 11。命中含停收新人的工程科学、旧版样图与未标年院系页。工程 11 个 ID 分成工学院 10 项与化工 1 项。医学预备纳入化工的辅助路径，不增加专业数。建筑论文窗口与数学荣誉方向条件不计样表。数学两季实际班表及荣誉方向的假设试算也不计样表。

~~~powershell
python -B -m university.catalogs.pathways.reach11.coverage --deep
python -B -m university.catalogs.pathways.reach11.coverage --school virginia.edu --metric sample --title Engineering
python -B -m unittest university.catalogs.pathways.reach11.test_reach11
~~~

[快照](coverage.json) 可逐校核对。读者可继续调用 `school_rows`、`query`、`progress_rows` 和 `verify`。`--deep` 递归复核全部已发布结构化数据，无需联网。每批次均记录来源与局限，未取得原文原始字节的网页不填原文哈希。
