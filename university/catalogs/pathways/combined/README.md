# 以专业标识核对 41 校培养资料

[逐校结果](coverage.json) 以 2026 年 12 月 19 至 20 日采集的 4,332 个主记录为索引。29 校的 2,732 个标识至少有一项补充资料，包括院系说明、课程要求、培养示例和年级地图。其余项目在当前批次仍有缺口。这批资料没有个人选课、资格或毕业审查记录。

| 指标 | 取数学校 | 有匹配的学校 | 去重专业标识 |
|---|---:|---:|---:|
| evidence，至少一种相关资料 | 29 | 29 | 2,732 |
| named_list，结构化具名课程清单 | 22 | 21 | 1,812 |
| sample，至少一份培养示例 | 24 | 17 | 876 |
| sample_with_year_code，示例课号有明确年级 | 24 | 15 | 574 |
| sample_with_four_year_codes，单份示例一至四年每年都有课号 | 24 | 11 | 314 |

每列按校方目录对应的 program_id 去重。多专业可共用院系网页，同名专业也可因学位而有多个记录。表中项目之间可能重叠，不能相加。0 表示本批按指定结构检查后没有匹配，null 表示尚未检查或不能由现有资料判定。全表保留 modeled_programs 和 tested_programs 为未知。年度表仅要求出现可识别课号，无法推出每门课都是必修、已经开班或可在同一学期获配。没有将只给出学期顺序的表换算成年级。

## 与前批记录的关系

[前批 24 校](../audit/README.md) 的 2,291 个标识保留不变，新增 441 个标识。expanded_unit 沿用前批组织线索，全样本为 4,178 个标识。8 校有额外公布数字，只有 Harvard 与 Caltech 的分母在该批次可直接比较。下表以招生或项目清单主记录为索引，未据此推断全校专业总数。点击校名查看纳入标准、学年和例外。

| 新增批次 | 目录 | 有资料 | 具名清单 | 培养示例 | 年级课号 | 单表四年 |
|---|---:|---:|---:|---:|---:|---:|
| [Stanford](../stanford/README.md) | 67 | 67 | 67 | — | — | — |
| [UC Berkeley](../discovery/README.md) | 109 | 107 | — | 13 | 12 | 6 |
| [UCLA](../samueli/README.md) | 143 | 10 | — | 10 | 10 | 7 |
| [Boston College](../boston/README.md) | 55 | 55 | — | 5 | 5 | 3 |
| [Boston University](../bu/README.md) | 202 | 202 | — | — | — | — |

Berkeley 的 105 个时间线关联标识与 44 个学位目录关联标识合并去重。地图上只有 Coming Soon 的入口不单独提供实质资料。培养示例仅计入目录的 Plan of Study 表，不把学业探索建议视作课表。UCLA 的工程转学生工作簿可作年级示例，不能当作从大一开始的四年计划。Boston University 的 194 个招生项目相关页含叙述性线索，此处未将其列为具名课程清单。

## 如何逐项复查

```sh
python -B -m university.catalogs.pathways.combined.coverage --deep
python -B -m unittest university.catalogs.pathways.combined.test_coverage
python -B -m university.catalogs.pathways.combined.coverage --school berkeley.edu --metric sample_with_year_code --title Computer
```

默认检查按学校逐项重算的值。--deep 先重验所有上游快照。--out 指定全新的 JSON 文件可独立导出。检索按学校和标题输出目录条目、校方网址及满足指标的 sources。空数组表示没有匹配，null 表示未检查。可在 [Berkeley 主记录](../../programs/berkeley.edu.jsonl) 等文件按 program_id 获取院系标识、学位和目录字段。

progress_rows() 输出 41 条专业级资料汇总和 1 条 Berkeley 学位页核查，均为 real_partial。汇总的 term 沿用主目录的年版或 undated，各项补充证据的适用时间仍须查各校来源。新旧批次为累计快照，不能把两轮计数相加。
