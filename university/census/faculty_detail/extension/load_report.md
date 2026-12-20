# 年度学分、入学边际与独立共选样本工作簿

在项目根目录运行以下命令，默认写入 `output/research/census_load.xlsx`。复核只使用仓库内的汇总记录，生成工作簿另需 openpyxl。

```bash
python -B -m university.census.faculty_detail.extension.load_report --check
python -B -m university.census.faculty_detail.extension.load_report
python -B -m pytest university/census/faculty_detail/extension/test_load_report.py -p no:cacheprovider
```

`load_report.as_sheets()` 返回列名和 13 张表的可过滤记录。工作簿保留原来源编号、网页链接、选取位置、快照日期及摘要。按工作表筛选时，应先确定统计单位，避免跨口径加总。

- [IPEDS](e12.md) 的 41 个年度总量、861 个人数单元和 656 个加法检查。全年学分时和人头分别按 EFIA、EFFY 取，IC 限定主导校历，2024 秋季分母另取 EF。
- [USC](usc.md) 的新生和转学生各有 14 个显示位置，转学未列 OT 保留缺值。工程学院的 18 行包括多个时期的在读和师资类别。化工表按 3 年、2 种状态和 4 个学分层次列出，行总数重复展示用于核对。
- [Michigan 讲授与实验](michigan_pair.md) 的历史研究数据，原表和推导合计分列。周负荷表按组件列示，同一形式的合计和教师数随组件重复，不按列加总。
- [匿名工程样本](historical_bundles.md) 在独立三表内按 6 个起始数学层、30 组已公开组合和 86 个组件对列出。学校未公开，不能归为任何目标校的数据。其学分分布与已列组合分母不同。

离线检查会验证来源链接、人数口径及匿名样本范围。测试还逐格回读、检查筛选与冻结，并禁止用导入的文本产生公式。
