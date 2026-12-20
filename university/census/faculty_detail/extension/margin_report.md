# 三校边缘分布的便携工作簿

```sh
python -m university.census.faculty_detail.extension.margin_report
python -m pytest university/census/faculty_detail/extension/test_margin_report.py
```

生成 `output/research/census_margins.xlsx`。可传 `--output` 指定文件，或用 `--check` 只验证数据。Python 的 `as_sheets()` 返回各张长表和首行标题。此入口不联网、不更改进度表。独立来源重读见 [Penn](penn.md)、[UCLA](ucla_profile.md) 和 [Dartmouth](dartmouth.md)。

| 工作表 | 数据行数 | 适用范围 |
|---|---:|---|
| 注册 | 221 | 全校或学院人数与 CDS、UCOP 对照值。先按学校、统计期、分组筛选 |
| 人员分类 | 52 | Penn 的两份校级表、设计学院岗位与 Dartmouth 五学院长聘分类。人数和百分数分列单位 |
| UCLA 工资 | 40 | 同一工资 FTE 的十进制文本、数值和 PDF 整数显示，附方法页 |
| Dartmouth 专业 | 829 | 441 个专业位置含 47 格未印出值，其余为逐层合计、BE 与数据卡原数 |
| 差额 | 445 | 校内及跨表的算术对照。左、右来源可按编号查询 |
| 来源索引 | 17 | 13 个本批校方视图和 4 个原有对照。CDS 和 UCOP 的所选值哈希取对应学校及年份的已归档整条记录 |

阅读说明另表。各表均有筛选、冻结及可点击来源。计量列不能跨单位相加。工作簿按原表独立保存 Dartmouth 年级与声明专业、UCLA 入学路线与工资、Penn 两种本科范围，无法从边缘合计识别个人的授课或选课关系。测试对生成文件的表名、行列、冻结、筛选、数值、文本、日期及链接逐格核查。
