# 41 校专业证据第 9 版

[本版快照](coverage.json)在[第 8 版](../reach8/README.md)基础上新增
[Princeton](../princeton/README.md)、[Chicago](../hydepark/README.md)及
[UCLA](../westwood/README.md)三批，沿用 4,332 个原 ID。组织展开沿用原 4,178 个，不将增补来源上的院系数直接加总。

| 分项 | 上版 ID | 本轮净增 | 去重 ID | 命中学校 / 已检查 |
|---|---:|---:|---:|---:|
| 关联补充材料 | 3,912 | 189 | 4,101 | 41 / 41 |
| 命名课程清单 | 2,722 | 194 | 2,916 | 33 / 34 |
| 关联培养示例 | 1,322 | 17 | 1,339 | 28 / 35 |
| 单份示例有年级和明确课号 | 983 | 15 | 998 | 26 / 35 |
| 同一份示例前四年各有课号 | 557 | 2 | 559 | 21 / 35 |

仍有 231 个 ID 未关联附加材料。另有 2,762 个已关联 ID 没有本层示例，包括未检查的情形。
随着仅有培养条件与来源索引的 ID 增加，后一项会上升。按[原指标](../union/README.md)逐个 ID 做集合并集，
不拼接多份示例或把课号等级当成年级，把已检查未命中与尚未核查分开。证据覆盖不能用作选课分配成功率。

- Princeton 的 38 个 ID 有专业要求页，两个计算机学位共用网址，分两个面板。4 个专业有系方样例，其中 2 个有单份前四年课号。
- Chicago 的 58 个 ID 中 2 个仅有专业索引关联。16 个首季样例中 9 个指向具体候选专业，
  共 11 个不同专业。另 7 个预备或探索样例不挂专业。SALC 另有未分年的课程示例，Human Rights 有分年但未列课号的示例。
- UCLA 145 个本科地址与 143 个原主 ID 分开，140 个通过名称和代码同时匹配。生态学更名生效期和语言学代码有冲突，
  原 ID 只用系方证据。Public Health BS 的 00J5 仍未匹配，同名 0789 只记一次。本轮未将本科课程树算成分年示例。

```powershell
python -B -m university.catalogs.pathways.reach9.coverage --deep
python -B -m unittest university.catalogs.pathways.reach9.test_reach9
python -B -m university.catalogs.pathways.reach9.coverage --school ucla.edu --title "Public Health BS" --metric named_list
```

沿用 `school_rows`、`query`、`progress_rows`、`verify` 接口。深检递归核对冻结的原版与每批明细，离线可运行。
