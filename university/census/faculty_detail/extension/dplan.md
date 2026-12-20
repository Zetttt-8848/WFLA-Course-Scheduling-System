# Dartmouth 分季注册与在校状态

[校方季度普查](https://www.dartmouth.edu/oir/data-reporting/factbook/studentcensus.html)的 [2025–26 学年公开视图](https://public.tableau.com/views/EnrollmentCensus/Censussingleyear.pdf?:showVizHome=no)有两张本科相关表。按上表 Location × School 只取 Undergraduate Arts & Sciences，再读下表 Undergraduate Enrollment by D-Plan and Class 的七组。两表均按列标题确认夏、秋、冬、春次序。研究生表的学期顺序及医学学期映射另有规定，不纳入。

| 校方范围 | 2025 夏 | 2025 秋 | 2026 冬 | 2026 春 |
|---|---:|---:|---:|---:|
| 在 Hanover 的 R | 1,100 | 4,319 | 4,108 | 4,362 |
| 校外 O、X、T、I、L | 2,485 | 545 | 697 | 384 |
| 其他或未定 | 72 | 197 | 127 | 127 |
| D-Plan 全部 | 3,657 | 5,061 | 4,932 | 4,873 |

- `facts.by_plan` 记录 29 行 Class 标签和各组原始 Total。范围包括毕业届别、高年级、来访交换及特殊身份，保留校方原标签，不将毕业届换算成年级。116 个分项位置中 94 个有数字，22 格在原表留白。分组和只使用观察值。夏季 X 整组及其小计均为空。
- `facts.by_location` 记录上表三个独立位置控制行。O 为校外项目，X 为交换，T 为转学项目，I 为实习，L 为离校。每季检查 7 组分项与原始合计、三种位置与分组合计、两表与 Grand Total。字段中的 T 不代表所有转入学生。校方对[学期安排](https://registrar.dartmouth.edu/students/enrollment/d-plan-changes/d-plan-petition-definitions)另有规定。
- `controls` 对照 [2025 秋常规本科注册](dartmouth.md) 4,653 人。D-Plan 多 408，R 少 334。D-Plan 含 L 302 人，其他或未定 197 人，R 中含来访交换 69 人。不能从人数差反推逐人资格，也不能把 R 或全体视为所有需要到校分班的人。四季有人重复，不能相加推算独立人数。

```sh
python -m university.census.faculty_detail.extension.dplan check
python -m university.census.faculty_detail.extension.dplan replay
python -m pytest university/census/faculty_detail/extension/test_dplan.py
```

在线重读需 PyMuPDF。离线 `iter_counts()` 校验后逐条返回 `(term, dplan, class_label, count)`，仅明细，未显示的数字为 `None`。不展开个人或构造选课请求。
