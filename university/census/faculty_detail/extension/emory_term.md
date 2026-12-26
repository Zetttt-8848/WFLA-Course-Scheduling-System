# Emory · 2022 至 2024 秋注册与学年服务量

[注册处 2024–25 Annual Report，页 12–19](https://registrar.emory.edu/_includes/documents/sections/about/2024-25-annual-report.pdf)。页内图表为位图，数字按图中标注逐格人工转录，未保存原图。JSON 的 sources 记录摘要、读取日期和来源。仅留校级和学院汇总。

| 页 | 字段 | 单位和范围 |
| --- | --- | --- |
| 13 | student_fte、headcount | 秋季所有学籍的学生全职当量、人数。原值保留，未从人数倒推 FTE。 |
| 14 | credit_hours_taught | Total Credit Hours Taught by Career，各学院全层次授课学分量。不能换算教师可排工时。 |
| 15 | printed_totals 末三列 | 本科学位、研究生学位、非学位人数。前三列依次为页 13 的 FTE、人数及页 14 的学分量。 |
| 16、17、18 | special_non_degree、undergraduate_degree、graduate_degree | 各层次图按学院拆分的人数。仅对明确标了 0 的格子保留零。未列学院为 null。 |
| 19 | all_full_part | Total Enrollment by Load 的全时、非全时人数，含所有学籍层次。 |
| 12 | annual_services | 始于当年秋的学年服务计数。依次为场地预约、Classes Scheduled、Cross Registration 入校已登记、出校已登记。未说明按人去重，无本科或秋季单独范围。 |

学院键按页 13 顺序，Graduate 在页 16、18 原标 Grad A&S、Graduate A&S，Medical 在这两页为 Medicine。页 17 的五项独立加总，2024 秋 College 5,525，Oxford 970，Business 1,370，Nursing 347，Allied Health 61，合计 8,273 名本科学位生。未公布其年级、双专业、转入、通修或共同选课交叉，也未把非学位者自动归入本科。

**原表差额**。三期页 16–18 的各列均对上页 15。页 15 三层相加等于页 19 的两种负荷之和。2022 与 2023 秋都对上页 13。2024 秋合计 16,176，超过页 13 的 16,167 达 9 人。按学院的已列学籍合计减页 13 人数分别为 Allied Health +6、Public Health +3，其余 0。未推断原因或修补学院值。页 14 各期十行学分量相加均比该表合计多 1，2024 秋分项 231,330，表列 231,329。不可合并为一个无差异的总账。

`rows()` 为 30 条学院×秋季记录，含来源页码和残差，不含合计。`progress_rows()` 另列三期秋季与三个学年。用 `python -m university.census.faculty_detail.extension.emory_term check` 离线复核。切换 `replay` 重取 PDF，严格比对文件 SHA-256，再核验既有人工读数，无自动 OCR。文件更新时须重新逐格读取方可引入新版本。测试见 test_emory_term.py。
