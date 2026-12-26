# Wake Forest 学籍等级、入学方式与全日制状态

[注册处公开目录](https://registrar.wfu.edu/facultystaff-information/official-enrollment-reports/) 的 5 份官方统计中，第 1 页给出各学籍等级人数和全时当量（FTE），第 2 页另按入学方式分列。两页对应的本科各行及全非全日制合计一致。只使用本科块，排除旁听，不把研究生和职业学位计入。校方说明已包含境外学习，地点未知的学生保留在分母。

| 原表日期 | 四个等级人数 | 另列类别 | 本科表总量 | 本科 FTE | 表内境外学习两项 |
|---|---:|---|---:|---:|---|
| [2024-10-01](https://prod.wp.cdn.aws.wfu.edu/sites/120/2024/10/Enrollment-Report-Web-Fall-2024.pdf) | 5,485 | Unclassified 5 | 5,490 | 5,458.75 | 244、465 |
| [2025-02-19](https://prod.wp.cdn.aws.wfu.edu/sites/120/2026/03/Enrollment-Report-Web-Spring-2025rev.pdf) | 5,377 | Post Baccalaureate 4 | 5,381 | 5,273.75 | 170、32 |
| [2025-09-30](https://prod.wp.cdn.aws.wfu.edu/sites/120/2025/10/Enrollment-Report-Web-Fall-2025-2.pdf) | 5,592 | Unclassified 3 | 5,595 | 5,577.75 | 243、534 |
| [2026-02-18](https://prod.wp.cdn.aws.wfu.edu/sites/120/2026/03/Enrollment-Report-Web-Spring-2026.pdf) | 5,546 | Post Baccalaureate 0 | 5,546 | 5,457.5 | 52、37 |
| [2026-09-30](https://prod.wp.cdn.aws.wfu.edu/sites/120/2026/10/Enrollment-Report-Web-Fall-2026.pdf) | 5,813 | Post Baccalaureate 3 | 5,816 | 5,800.25 | 249、680 |

## 2026 秋联合分布

| 学籍等级 | Continuing/Readmits | New | Transfers | 总量 | 其中非全日制 |
|---|---:|---:|---:|---:|---:|
| First Year | 52 | 1,540 | 18 | 1,610 | 0 |
| Sophomores | 1,399 | 47 | 38 | 1,484 | 2 |
| Juniors | 1,405 | 未列 | 11 | 1,416 | 0 |
| Seniors | 1,303 | 未列 | 未列 | 1,303 | 35 |
| 四级分项合计 | 4,159 | 1,587 | 67 | 5,813 | 37 |

New 中 47 人在二年级，转学生中有 18 人在一年级。按入学身份分组与按学籍等级分组得到不同边际。额外 3 名 Post Baccalaureate 均为非全日制，入学身份未列。学籍等级和年限不可互换，未将任何缺项分到一至四年级。未列的交叉行不作硬性禁入规则。各季是独立截面，不追踪个人。

[校方本科公告的注册章节](https://bulletin.wfu.edu/undergraduate/procedures/advising-registration/) 列出二、三、四年级的已获学分下限 25、55、87。普通学期全日制最低 12 学分，通常为 15，College 和 School of Business 未获许可的上限为 17。非全日制需特别许可，非商科或非会计专业修读商学院课程还涉及先修、教师同意和余位。单页没有确认适用学届，`separate_policy` 仅单列规则，未对 5 期反算个人学分或判定资格。FTE 是学生全时当量，不能替代选课学分或教师工作量。

## 校验与接入

- `rows(term="Fall 2026")` 输出 `(standing_or_extra, entry_or_None, time_basis, count)`。数值含明确刊出的 0。春季沿用校方 Continuing/Returning，秋季沿用 Continuing/Readmits。额外类别入学方式均为 None。第 2 页 2026 春 Post Bacalaureate 对应第 1 页 Post Baccalaureate，原页两个性别子格留空，全、非全和总格都写 0。
- `details(term)` 返回源日期、`class_and_fte`、境外两类的原名称及数值、另列规则。三个表头数值 `Full Time / Part Time / TOTAL` 按人数存整数，余三列 FTE 按原始小数精度存字符串。未公开境外与学籍等级交叉，不推断本地需求。
- `compare(histogram, term)` 接受同形去合计表，保留模拟端缺漏标签 None 与额外群体。总变差为各自分母下概率差绝对值之和的一半。返回未标等级人数、四级外人数及参考表未列组合的人数，不推断课程是否可排。
- 使用注册处公布的第 2 页合计列。2024 秋两列性别之和相对合计少全日制 1、非全日制 1，均未擅自填列。JSON 只保存本科块的汇总差 `p2_ug_total_minus_two_subcolumns`。校核未用性别预测学籍或可用性。
- 对照本项目 [IPEDS 2024](../../institutions.json) 报告单位，注册处秋季全日制少 1、非全日制多 1，合计相同。分项差异没有已证实的解释。2025 秋全非及合计对 [CDS](../../cds.json) 一致，分等级人数与[早期快照](../../detail.json) 也一致。各来源保留，不相互覆写。
- `progress_rows()` 输出五期参考。正文给出主要口径，机器数据及原表 SHA-256、已选单元 SHA-256、日期见同名 JSON。离线校验只用标准库，联网重读需要 PyMuPDF 和 BeautifulSoup。

```powershell
python -B -m university.census.faculty_detail.extension.wake_standing check
python -B -m university.census.faculty_detail.extension.wake_standing replay
python -B -m pytest university/census/faculty_detail/extension/test_wake_standing.py -q -p no:cacheprovider
```
