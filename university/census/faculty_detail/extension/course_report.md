# 逐校班量与课程统计工作簿

```sh
python -m university.census.faculty_detail.extension.course_report
python -m pytest university/census/faculty_detail/extension/test_course_report.py
```

默认写入 `output/research/census_courses.xlsx`，支持 `--output` 和只读的 `--check`。直接调用 `as_sheets()` 取得长表。复用 `university.reports.export_book` 创建可筛选工作表。核验仅用归档，原件在线复跑见各批说明。

- **逐校最新**按 [I3 选择规则](jhu_i3.md) 逐域名保留一份最新非空主班表。同年附属班缺失不得另借年份。41 校里 38 校按 2025 秋题干，2 校 2024，1 校 2022。
- **班量档与班量核对**汇总 48 份校年资料、96 个主附班位置，共 672 个档位。含 [38 校官方表](sections.md)、[MIT 五年](mit_classes.md)、[Brown](brown.md)、[Johns Hopkins 四年](jhu_i3.md)。分档空白与明示总计 0 分开。校级班量界含可能在同班的研究生。不得把它当作容量或学生数。
- **Dartmouth 分季**的 160 行含 [D-Plan](dplan.md) 各组明细、小计、地点核对和总计，不能直接汇总。
- **Brown 修课**保留 95 行历年修课人次、不同 CRN 和校级 I1。**Brown 课程**与**Brown 年级**单列[毕业群体](brown_progression.md)，按共同视图及课号对照。百分数与图示计数不具备直接乘算的人头分母。
- **来源索引**列出 78 份取数记录。JHU 核读原始网页 PDF 文本，未取得原件字节摘要。阅读说明另表。

测试检查所有页的筛选范围、冻结位置和逐格回读数据，禁止将原始链接或课号解释成公式。
