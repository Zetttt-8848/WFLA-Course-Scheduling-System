# 41 校本科专业覆盖，第 4 版

基于[第 3 版](../reach3/README.md)的同一组校区与目录，主条目 4,332 个，涉及单位展开对应 4,178 个。新增[杜克大学](../duke/README.md)和[弗吉尼亚大学](../virginia/README.md)。按 school_id 与 program_id 去重。逐校范围和来源层见[数据表](coverage.json)。

| 指标 | 旧版 ID 数 | 杜克本次净增 | 弗吉尼亚本次净增 | 现 ID 数 | 有正例学校 / 已检查学校 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 专业证据 | 3,071 | 55 | 63 | 3,189 | 41 / 41 |
| 具名课程清单 | 2,016 | 46 | 54 | 2,116 | 27 / 28 |
| 培养样例 | 984 | 6 | 13 | 1,003 | 25 / 32 |
| 同一样例至少一年带课号 | 667 | 6 | 11 | 684 | 22 / 32 |
| 同一样例一至四年各有课号 | 365 | 6 | 8 | 379 | 17 / 32 |

两校各有一个历史关联条目已计入母表。补充后杜克可关联 56/56、弗吉尼亚可关联 64/87。杜克的双专业样例只计表格归属的主专业。弗吉尼亚的法语和 BIS 样例只有学期序号，均不作为年级证据。化学方案只有年级，能用于年级指标，无法定位到季节。具名只说明出现课号，可能含先修、替代、选修或排除项。不能据此判断全部培养要求、开班、真实需求或毕业可行性。

仍有 1,143 个主条目未在本口径关联材料，2,186 个已有关联但未匹配培养样例。null 为未检查，0 为已检查来源内未匹配。保留往版对索引级、跨院衔接、历史样例的限定。

```powershell
python -B -m university.catalogs.pathways.reach4.coverage --deep
python -B -m unittest university.catalogs.pathways.reach4.test_reach4
python -B -m university.catalogs.pathways.reach4.coverage --school virginia.edu --title Physics --metric sample_with_four_year_codes
```

沿用 `school_rows`、`query`、`progress_rows`、`provenance`。校级补充层及实际版本分别见 supplements 和对应工件，query 返回指定指标主条目对应的校方链接。
