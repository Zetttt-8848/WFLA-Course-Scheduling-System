# Boston College 双重注册漏报、同期配对与不同统计表的边界

[校方评估页面](https://www.bc.edu/bc-web/schools/morrissey/undergraduate/core-curriculum/about/assessment.html)公布的 [2025–26 学年原报告](https://www.bc.edu/content/dam/bc1/schools/mcas/core/pdf/stocr/State%20of%20the%20Core%202025-2026.pdf)提供了可用于检验联选规则的真实事件。下文页码为 PDF 顺序，纸面页码小 3。

**2026 春一年级注册期间，至少 33 人受多类问题影响。** 报告第 47–48 页称两门各 3 学分组成一套 6 学分注册，系统需把同一名学生登记到两边。最常见的问题是只登记一边，如有 ARTH1730 却漏掉配套的 FORM1730。有人按一边的上课时间安排其余课程，后来选择整组退课。校方称影响约占当春相关席位的 10%。该数为约数，不能反推有 330 个席位。33 是各类问题涉及学生总数的下界，具体课对涉及人数、单边漏报人数、事后恢复人数和确切席位分母均未知。

## 能直接核验的课程组

第 63–92 页分要求开课表中，按学期和课号去重后，秋季 50 条归属涉及 36 个标签，春季 37 条归属涉及 25 个标签。只用第 47、97–100 页明确连写的两个课号确认配对，并核实两边在同学期分要求表中同属 CP 或 EQ。逆序提及按同一课对处理。保留每次引用的 PDF 页号。两边对应的教学活动能否合并须另查，不能按编号数直接推班次数。参考 [早期试点](bc_pairs.md)，尤其要区分共同授课 CP 和分开授课 EQ。

|学期|项目|有明确配对依据的课号|
|---|---|---|
|2025 秋|CP|ECON1704 + UNAS1725、EESC1720 + ENGL1733、ENGR1801 + HIST1627|
|2025 秋|EQ|ENGL1742 + UNAS1737|
|2026 春|CP|ECON1503 + ENGL1738、HIST1734 + UNAS1741|
|2026 春|EQ|ARTH1730 + FORM1730、ENGL1750 + HIST1735、HIST1736 + UNAS1742|

还有 28 个秋季、15 个春季标签未在上述配对依据中定位到搭档。未按相邻行或课程名称相似度猜配。所有 9 组的实际交集人数均未知。联选检验应要求同组全部登记，再检查其他课的冲突。事件可为模拟设定提供依据，无法验证模拟修复率。

## 三类分母

- **学期核心课程席位。** 第 55 页限 MCAS、CSOM、CSON 和 LSEHD。2025 年 9 月 5 日秋季开出 23,727、已填 22,668，2026 年 1 月 28 日春季开出 21,880、已填 19,949。11 项分别核对合计。第 62–91 页另列相同四学院的分项表，统计日未明确。逐项另加再减第 55 页，秋季差 +278、−274，春季差 +258、+234。保持两个版本，不能当作净增减或教室实际容量。部分项目已填多于开出，照录。一个课号可跨要求，各项相加不能视作独立学生。
- **年度班次和修课人次。** 第 59–60 页列 AY15–AY26，每期 10 项加总与班数、人次总计全部相符。按人次除以班数，公布的整数平均班级规模均在半人以内。AY26 为 1,032 班、35,715 人次、平均 35。该表不另列 Cultural Diversity，注册数表脚注 37 包含 Messina College，不能与上面秋春表直接相加核对。
- **一年级全日制群体。** 第 46、138 页，2022–23 至 2025–26 每年九项。最近一年 FYFT 为 2,479 人，CP 为 388 个席位、316 个登记，EQ 为 563、462。不能据此推断某一春季、某个课号或独立学生人数。PHIL1088/THEO1088 和 PHIL1089/THEO1089 的开出数及占用率缺失。按表内可见数字求和，再减公布总数，前两年分别差 −1,102、−989 和 −950、−849。绝对值恰好等于当年 CP 加 EQ 的对应数，原因未说明。后两年差额为 0。每项已公布的两个百分数均可在 0.5 个百分点内复算。

## 重读与字段

`bc_current.json` 的 `facts` 分列 seats（summary 和 by_requirement）、annual、cohort、offerings、linked 及 incident。文件首部按数组顺序给出列名和 PDF 页码。课程组标识为学期和两个排序后的课号，`shared_students` 保持 null。来源和选取字段摘要存于 `sources`，`controls` 保存重算差额和缺口。函数 `linked_rows()` 逐组返回，`progress_rows()` 仅列两个学期。

```
python -B -m university.census.faculty_detail.extension.bc_current check
python -B -m university.census.faculty_detail.extension.bc_current replay
python -B -m pytest university/census/faculty_detail/extension/test_bc_current.py -q
```

联网重读使用 PyMuPDF 和公开的约 16.5 MB 报告。仅读取统计字段与课程代码，不发布原文、个人姓名、师生名单或凭据。
