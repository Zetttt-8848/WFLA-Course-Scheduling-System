# 五批统计的便携工作簿

在仓库根目录生成 `output/research/census_cross.xlsx`，或在命令后指定 `--output`。此入口通过项目自带的 `university.reports.export_book` 输出八张带筛选、冻结首行和校方链接的表。默认重读已验证的五批资料，不请求网络或变更进度。使用 `--check` 可只核对数据。可用 Python 的 `as_sheets()` 直接取得各表含标题的行数组。

~~~sh
python -B -m university.census.faculty_detail.extension.cross_report
python -B -m pytest university/census/faculty_detail/extension/test_cross_report.py -q
~~~

| 资料 | 数值口径 | 阅读提示 |
|---|---|---|
| [Michigan 注册](umich_enrollment.md) | 1,158 个四等级、学术单位与原始领域交叉格 | 409 个校验格另表，不能重加。2026 年另经[导入校验器](michigan_import.md)逐格核对 |
| [Yale 高年级](yale_majors.md) | 专业登记项 | 处理校方半项分配，按分项过滤，不能当作独立学生 |
| [Illinois 概况](illinois_profile.md) | 人、FTE、IU、登记、班次和百分数 | 先按指标筛选。百分数按 0–100，份额差按百分点，未返回位置保留空白 |
| [Michigan 任职](umich_staff.md) | 主要岗位人头 | 同一总数在明细与汇总中重复，差额独立列出 |
| [UT Austin 任职](utexas.md) | 主要学院 Faculty 人数 | 排除医学院，原表小格屏蔽，无全校合计 |

工作簿不把观察到的教学量等同于教师人数，不将等级分组统计解释为实际课程请求或独立通过样本。
