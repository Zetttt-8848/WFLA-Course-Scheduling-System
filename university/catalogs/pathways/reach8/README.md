# 41 校培养证据第 8 版

本版接续[第 7 版](../reach7/README.md)，按同一组 4,332 个项目 ID 复核 [Penn](../penn/README.md)、[Cornell](../cornell/README.md) 和 [Michigan LSA](../lsa/README.md)。维持既有组织展开计数 4,178。[逐校快照](coverage.json)提供各学校原分母、指标、材料期次和来源文件。各项命中彼此重叠。

| 指标 | 第 7 版 | 净增 | 本版按 ID 去重 | 命中学校 / 检查学校 |
|---|---:|---:|---:|---:|
| 补充资料 | 3,581 | 331 | 3,912 | 41 / 41 |
| 具名清单 | 2,420 | 302 | 2,722 | 31 / 32 |
| 培养示例 | 1,278 | 44 | 1,322 | 26 / 33 |
| 单份示例含明确年级及课号 | 939 | 44 | 983 | 24 / 33 |
| 单份示例第一至四年各有课号 | 541 | 16 | 557 | 20 / 33 |

仍有 420 个 ID 未关联本层证据。另有 2,590 个已关联但未见本层样例，包含没有检查样例的来源。继续沿用[原指标定义](../union/README.md)。学校是否提供、适用人群、教学班是否开放及学生个人资格须分别核实。

- Penn 的 160 份纯学分负荷表单列，没有算入示例。43 个有示例的 ID 中，42 份为课程与相对学期可以连读的校方方案，另 1 个只有公开回顾性整页合计。
- Cornell 保留原 91 项作为累计基数，1 项被确认是硕士，单列排除。本科口径 90 项，均有本层补充资料。既有 14 份工程表只有学期标号，新补的 2 份有明确年级。建筑学按五年制保留，两份均能在同一份样例中见到前四年课号。
- Michigan LSA 新旧 72 项中 71 项重合。停办的 Plant Biology 仅作为旧版历史证据。新出现的 Biotechnology and Bioenvironmental Sciences 及 23 个子方向没有扩大旧分母。未把先修、学分或生效期当成样例。

```powershell
python -B -m university.catalogs.pathways.reach8.coverage --deep
python -B -m unittest university.catalogs.pathways.reach8.test_reach8
python -B -m university.catalogs.pathways.reach8.coverage --school upenn.edu --metric sample_with_four_year_codes
```

接口 `school_rows()`、`query()`、`provenance()`、`progress_rows()` 保持兼容。学校名义年版和具体项目适用期分别保存在索引与来源包内。
