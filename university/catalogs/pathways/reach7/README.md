# 41 校本科专业证据第 7 版

在[第 6 版](../reach6/README.md)上加入 [Harvard](../harvard/README.md) 和 [Illinois Urbana-Champaign](../illinois/README.md) 2026–27 校方资料。保持原有 4,332 个目录主 ID、4,178 个组织展开 ID。新增证据来自公开检索中的正式校方页面，原站字节哈希不可得，保存页码、标题、结构化事实和复算结果。

| 口径 | 第 6 版 | 净增 | 现 ID | 阳性学校 / 已检查 |
|---|---:|---:|---:|---:|
| 关联补充证据 | 3,367 | 214 | 3,581 | 41 / 41 |
| 具名清单 | 2,198 | 222 | 2,420 | 30 / 31 |
| 培养样例 | 1,117 | 161 | 1,278 | 26 / 33 |
| 单份样例有明确年级及课号 | 780 | 159 | 939 | 23 / 33 |
| 单份样例第一至四年各有课号 | 433 | 108 | 541 | 18 / 33 |

Harvard 从 1 项专业证据增至 50 项。手册年级条件不计培养样例，沿用既有 1 项样例。Illinois 的 182 项专业证据、173 项清单、178 项样例、176 项年级课号、124 项前四年课号已按 ID 与既有资料合并。多 ID 共指一份表时，目录统计与实际表格数量不同。重复学期标签、课程数不吻合、部分学期截断及本硕兼修项目的限制详见两批说明。

另有 751 个 ID 本层未关联，2,303 个有关联但未查到样例，含尚未检查。沿用[指标定义](../union/README.md)。不据此推导学生需求、当学期开班或排课可行性。[逐校表](coverage.json)由以下程序复算。

```powershell
python -B -m university.catalogs.pathways.reach7.coverage --deep
python -B -m unittest university.catalogs.pathways.reach7.test_reach7
python -B -m university.catalogs.pathways.reach7.coverage --school illinois.edu --metric sample_with_four_year_codes
```

保留 `school_rows()`、`query()`、`provenance()`、`progress_rows()`，不改变旧版本数据或程序。
