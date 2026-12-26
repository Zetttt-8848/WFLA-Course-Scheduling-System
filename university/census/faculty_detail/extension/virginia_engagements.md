# UVA Arts & Sciences · 一年级 Engagements 的课组和换班边界

[适用条件](https://gened.as.virginia.edu/frequently-asked-questions-0)限定为 College of Arts & Sciences 的 Engagements Pathway 一年级学生。未把路径外的学院、特殊课程路径或转学生默认套入。

## 直接读取的六页

[培养要求](https://gened.as.virginia.edu/college-curriculum-requirements)和[路径清单](https://gened.as.virginia.edu/engagements-pathway-checklist)均要求 EGMT 1510、1520、1530、1540 每门一次，每门 2 学分，共 8 学分。通常四个 quarter 各登记一门。quarter 是学期内的教学段。

* 通常方案为每学期两门连续的 7 周课。周时钟相同、实际日期互斥的课堂可以不发生时间冲突。
* 明确配对的 14 周课程占两个登记项，必须同时选择，教师与主题相同。两门共 4 学分。需要实际配对证据和见面时段，不能把任意课号拼成获准组合。也不能仅据相同教师推定两个登记项占用同一段教室时间。

[2026–27 校历](https://college.as.virginia.edu/calendar/2026-2027-academic-calendar)、[换班说明](https://college.as.virginia.edu/engagement-swap-form-and-instructions)及[选课变更规则](https://college.as.virginia.edu/schedule-changes-add-drop-withdraw)区分常规加退课、特殊申请和记 W 的退课。

|2026 秋|加退截止日|换班申请表截止，当地时间|表格列出的场景|
|---|---|---|---|
|Q1|8 月 31 日|9 月 9 日 23:59|8 月 31 日之后申请换 Q1|
|Q2|10 月 21 日|10 月 28 日 23:59|10 月 21 日之前申请换 Q2|

表格还列出当前超过 18 学分的情况。Q2 表格说明 10 月 5 日不晚于 16:00 开放。没有从表格截止日推断普遍延长的加退权限，特别是 10 月 21 日之后的个案还需校方确认。EGMT 不可按记 W 的通常程序退课。通用培养页没标具体入学届，与 2026 秋专用时间节点分开记录。

## 尚待原文重核的两项

下面两项均取自 2026-12-26 查阅的校方页面公开检索索引，和上述直接读取六页分开放置，`replay` 不复抓。未纳入实际开课证据。教师招募原页直连返回 403。

- [EGMT 1520/1540 课组](https://engagements.as.virginia.edu/courses/egmt-15201540-goods-and-uses-university)页面列出 14 周、秋季两个教学段均需登记，未确认年份。注释将 1520 描述成 Differences，与课程正文及培养要求中的 Empirical 不一致。保留原冲突。
- [College Fellows 招募页](https://engagements.as.virginia.edu/call-college-fellows)列 2026 年 9 月 25 日申请截止，未由此推断任课学年。按其两年聘期的年度例表，T/TT 标准合同每年 4 门，无学业指导时 4 门 EGMT，有指导时 3 门。AGFM 标准合同每年 6 门，无指导时 4 门 EGMT 加 2 门系课，有指导时 3 门 EGMT 加 2 门系课。例表中 7 周 EGMT 按一门常规学期课计，指导减免一门。不能再叠加原来的全额系课负荷。另一个限量参与类别只在 Q1 额外教一门，上限 20 人，无减免，不能推广为所有班上限。

## 接口与复核

`annual_pattern(fall, spring, paired_semesters=...)` 校验课号覆盖和学分，只产生有条件的仿真方案，未确认开课。`deadlines(quarter)` 只支持 2026 秋两个教学段。`indexed_annual_budgets()` 返回 4 个尚待核实的年度示例，不创建可用教师或班额。`progress_rows()` 统计 6 页直接证据，实际课组数与可承担工作量未知。

```
python -B -m university.census.faculty_detail.extension.virginia_engagements check
python -B -m university.census.faculty_detail.extension.virginia_engagements replay
python -B -m pytest university/census/faculty_detail/extension/test_virginia_engagements.py -q
```

联网复核六个公开 HTML 页面需 BeautifulSoup。没有访问或填写换班表格。
