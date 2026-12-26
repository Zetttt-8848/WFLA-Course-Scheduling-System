# UW–Madison 教师平均教学量与入学学分的时间边界

[2026 年 UW 系统问责报告，PDF 第 6–7 页](https://www.wisconsin.edu/accountability/wp-content/uploads/sites/361/2026/08/UW-2026-Accountability-Report.pdf) 的 Madison 分校表给出 2025 秋 faculty 人均三项实绩。三者量纲不同，不相加。

| 字段 | 数值 | 校方统计单位 |
|---|---:|---|
| group_instruction_sections | 1.8 | 每名 faculty 的集体授课班次数 |
| one_on_one_directed_study_or_research_students | 4.0 | 每名 faculty 在个别指导学习或研究中指导的学生数 |
| student_credit_hours | 158 | 每名 faculty 指导下学生所获学分之和的均值 |

表中没有单列本科、教师人数、工作量分布、合教计数和个体可用时段。不能从平均数反推每位老师可接的班次、课程容量或本科教学总量。JSON 保留小数原精度为字符串，整数按原表精度保存。

## 同一报告中的异期边界

- `fall_entry` 记 2025 秋在校上课的高中生 118 人。该季新生中 91.1% 带入转入学分，共 201,884 学分。此处无逐人转入学分、取得途径或学籍对应关系。
- `transfer_students` 记 2025 年新转学生 1,756 人，占全部新本科生 17%。转学生身份与新生携带转入学分是两个维度。均不可分摊至 2026 秋的新生或一至四年级。
- `degrees` 记 2024–25 学年 13,733 份学位。按两页原表复算 9,180 学士、2,954 硕士及专门学位、850 研究博士、749 临床博士。另一页的硕士 2,935 加专门学位 19 与前页相等，另两项博士数分别一致。学士毕业者平均在本校取得 114 学分，不能用作毕业学分门槛。

## 后续规则

[UW-1100 教学工作量政策](https://policy.wisc.edu/library/UW-1100) 于 2026 年 4 月 13 日发布，9 月 1 日生效。其适用的标准全职 faculty 和 instructional academic staff 九个月聘期学年最低 12 学分、十二个月 15 学分。常规要求为每学期至少一门课，十二个月聘期另有一门暑期课。第 V 节等值折算情形须保留三学分集体教学，可能无需满足每学期课程下限。兼职按 FTE 调整，另有临床、推广、休假、经费买断及行政等条件。引用前应核查原文适用范围与院系实施方式。

该政策的年度最低教学学分不能与 2025 秋单季学生所获学分直接比较，也不作为排班上限。未模拟个人或判定合规。

## 复核

`references()` 返回 `observed` 与 `separate_policy`。`progress_rows()` 只登记教学实绩所在的 2025 秋一期，`ug_staff_load` 保留空值。采集时间与文件及选定字段 SHA-256 见同名 JSON 的 `sources`。本地检查仅用标准库，在线复核需要 PyMuPDF 和 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.wisconsin_faculty check
python -B -m university.census.faculty_detail.extension.wisconsin_faculty replay
python -B -m pytest university/census/faculty_detail/extension/test_wisconsin_faculty.py -q -p no:cacheprovider
```
