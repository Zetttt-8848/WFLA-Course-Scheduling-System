# Vanderbilt 2026 秋学籍、教学单位重归属与校内转入

[校方 2026 秋统计，报告日期 9 月 23 日](https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/299/2026/10/06220636/2026_Fall_Enrollment_Report.pdf) 第 1、2、3 页区分院系登记、教学单位和学生学位。全校原表 13,893 项与去重 13,813 人相差 80。第 2 页按学业类别去重的本科小计为 **7,516 人**。只在同一维度内部相加。

## 五个学院和额外类别

以下为第 14–17、25 页的普通本科分项，另列第 10 页的交换或境外项目。学生学位总数见第 3 页，各校均可用前两类合计复核。

| 统计单位 | New Freshmen | Other Freshmen | Sophomore | Junior | Senior | 五项合计 | 交换或境外项目 | 学生学位表本科数 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Arts and Science | 1,009 | 51 | 1,159 | 1,110 | 901 | 4,230 | 42 | 4,272 |
| Blair | 71 | 8 | 67 | 62 | 49 | 257 | 4 | 261 |
| Connected Computing | 未列 | 未列 | 4 | 2 | 未列 | 6 | 未列 | 6 |
| Engineering | 369 | 8 | 402 | 407 | 356 | 1,542 | 5 | 1,547 |
| Peabody | 206 | 2 | 371 | 439 | 387 | 1,405 | 18 | 1,423 |
| 小计 | 1,655 | 69 | 2,003 | 2,020 | 1,693 | 7,440 | 69 | 7,509 |

- Division of Unclassified Studies 第 19 页另列 7 人，本科总计 7,509 + 7 = 7,516。保留 69 名交换项目学生及 7 名 DUS 学生，均不擅自指定学籍等级。Other Freshmen 的 69 人是独立类别，人数相等纯属巧合。授课需求未知。
- 第 9 页 NYC 项目另报 87 人，校区与学籍为不同维度。表中没有给出该项目与四年等级交叉，不再计入或从分母扣除。Connected Computing 的 59 名职业项目学生不计入本科。
- 原报告同期对照列按原顺序存储为 [2026, 2025]。核对[上一年度校方档](../../detail.json)四院系 20 个学籍分项和额外类别。上一年本科为 7,366，未用今年新增学院的列替换旧年分类。

## 三个容易混淆的视图

1. **教学归属。** 第 2 页说明交换项目会按教学单位重新归属。该页将 69 人全部记到 Arts and Science，并与第 10 页去重人数一致。由此唯一确定四个登记学院至一个教学单位的分配，保留 42 人同单位，另有 4 + 5 + 18 = 27 人跨单位。这里统计的是校方归属，不能推断实际课堂、教师、学分量或跨院共选。在第 2 页将 69 人落回原学院会出现 54 个单位人数绝对差之和，因错误移入和移出各计一次。
2. **转入。** 第 11–13 页各有学院及入学季分项，另以合计核验。新生 1,655 人、校外转入 440 人、校内转入 266 人。校内转入中 Arts and Science 38、Connected Computing 6、Engineering 48、Peabody 174。第 13 页注释提到暑、秋入学，表内 Peabody 另列 Spring 4 人，计入后才与总量相符。保留原行，未补出春季年份。没有来源学院与去向学院的流量表，不能将这些人重复加入学籍分母。
3. **学生负荷。** 第 4 页 Academic Load 列出本科全日制 7,435 人，非全日制 81 人。第 5 页 Primary Career 口径为 7,469 与 47，分别相差 +34 和 −34。两表总量均为 7,516。按第 5 页三分之一口径折算非全日制等值 16，原表总 FTE 7,485。未用第 4 页重算或强制调整第 5 页。全时当量仅代表该表的学生计量。

## 接口与复核

- `rows()` 给出去合计 27 行 `(school, category, academic_class_or_None, headcount)`。两类 Freshmen 保留原标签，普通本科以外类别的学籍为 None。
- `exchange_map()` 给出 4 行 `(enrollment_school, teaching_school, headcount)`。`compare_exchange(cells)` 只核对这 69 人的汇总分配，None 表示未知院系。逐格绝对差总和不等于人数。
- `admit_rows(category)` 支持 `new_freshmen`、`external_transfers`、`internal_transfers`，返回 `(school, admit_term, count)`。
- JSON 中 `academic_load` 和 `academic_load_exchange` 的数值次序为全日制、非全日制、合计。`primary_career` 依次为全日制、非全日制、非全日制 FTE、总 FTE。`degrees` 只保留本科表非空学位人数。`sources` 记录获取日期和原文件及入选数值摘要。
- `progress_rows()` 输出一期。离线校验只用标准库。在线重读使用 PyMuPDF 校验 16 页，外部 PDF 不随项目分发。

```powershell
python -B -m university.census.faculty_detail.extension.vanderbilt_flow check
python -B -m university.census.faculty_detail.extension.vanderbilt_flow replay
python -B -m pytest university/census/faculty_detail/extension/test_vanderbilt_flow.py -q -p no:cacheprovider
```
