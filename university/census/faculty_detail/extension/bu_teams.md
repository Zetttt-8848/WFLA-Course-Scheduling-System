# Boston University · College of General Studies 联选核验

[2027 春一年级指南](https://www.bu.edu/cgs/resources/academic-advising/registration/class-of-2030-spring-registration-guidelines/)和[二年级指南](https://www.bu.edu/cgs/resources/academic-advising/registration/class-of-2029-spring-registration-guidelines/)均规定，同一学生在同一学期的 CGS 课程班号必须以同一字母开头，包括讲授、讨论或实验。院外选修课无此要求。两份指南均列 15 分钟课间时间，通常紧邻课不算冲突。实际路线和个别通勤条件仍需核验。

## 三份注册指南，六个校方示例

|学期及届别|校方列出的正例|反例中的组别|
|---|---|---|
|[2025 秋，2028 届](https://www.bu.edu/cgs/news/class-of-2029/fall-2025-registration-guidelines/)|NS 201 讲授 SS、实验 S1，加 HU 201 讲授 SS、讨论 S3|W、S|
|2027 春，2029 届|NS 202 讲授 VV、实验 V1，加 HU 202 讲授 VV、讨论 V3|W、T|
|2027 春，2030 届|HU 103 的 FF、F1，RH 103 的 FA、F2，SS 103 的 FF、F1|A、F、C|

三个正例和三个反例的同组判定均与校方一致。2025 秋指南网址含 2029，适用届别依页内标题。仅删除了原例班号字符之间的空格。前缀相同不代表同一物理课，也不能证明班次开放、已满足全部组件或符合先修规则。例子不含学生身份，未计算学生获配率。

按[注册常见问题](https://www.bu.edu/cgs/resources/academic-advising/registration/registration-faqs/)，无团队候补。选中一门不能保证同组其余课程有位，显示的席位不代表实际容量。因学业冲突申请调整时，相关必修课的全部可选班次与开放的 CGS 班次均冲突才属于校方定义的不可避免冲突。其他特别安排需另行审核。春季首学期 18 单位、继续在读 20 单位的限制另保留。指南所列 AP 或 IB 对应关系仅供核对，个人被认定的抵免、选修学分和 Hub 要求应另取。特别是 IB Philosophy HL 对应的 HU 2XX 选修学分不能自动免掉 HU 202。

## 课程数、单位数与暑期联动

[培养方案](https://www.bu.edu/academics/cgs/programs/program-of-study/)与[课程页](https://www.bu.edu/cgs/academics/our-program/courses/)列有 12 门课。仅为比对学分，把课程页三门 104E 与培养方案同学科 104 对读，保留两套原标签。两门 RH、两门 NS、HU 104 和 SS 104 为必需项，HU、SS 各再选至少两门。从这 12 门列出的整课中，不计抵免或其他选项，有 16 种组合满足课数要求。CGS 单位数为 42、43、44、47、48、52 的组合数分别为 1、4、4、2、4、1。略去 HU 103 和 SS 103 的唯一 42 单位组合仍比 CGS 最低 43 少 1。该差额说明需要独立核对单位数，不代表学校无法安排。另有至少 20 个院外选修单位和合计 63 单位要求。

2030 届春季组别关联 2027 暑期地点和学段。A 对应 Boston，5 月 18 日至 6 月 25 日。C、D、E 对应 London，5 月 16 日至 6 月 26 日。F、G、H 对应 London，6 月 27 日至 8 月 7 日。以上为学段日期，两处注册说明逐项复核。课程页列伦敦六周 14 单位，[暑期 FAQ](https://www.bu.edu/cgs/experiences/study-abroad/london-faqs/) 的 New England 部分列 HU、RH、SS 三门 104 共 14，已含 2 个课外体验单位。

[2026 年 6 月 2 日校方报道](https://www.bu.edu/today/close-ups/2026/cgs-london-semester/)列伦敦暑期一期 212 人、学院暑期二期 218 人。相加 430 为报道中的两期注册数。未取得分组名单、跨期去重、New England 人数或逐课交集，不向 2027 年团队分配。按[学院公告](https://www.bu.edu/academics/cgs/)，三名教师负责一个含三门课的跨学科团队，通常 70–85 名学生。[团队介绍](https://www.bu.edu/cgs/academics/the-team-system/)举例为 80 人、三名教授、一名学业顾问，教师每周协调。组别规模不能代替单班席位或教师剩余工时。

## 重读和接口

- `bu_teams.json` 的 `facts` 与 `sources` 按键对应。保存网址、读取日、原始内容与所选字段摘要。教学人数范围与培养方案按未署年页面说明处理。派生核对见 `controls`。
- `one_team(cgs_sections)` 仅接收同一学期的 CGS 班号序列，检查两字符大写示例格式及首字母。`example_rows()` 逐条输出六个官方示例和重算结果。`verified_full_schedule` 一律未知。
- `options(data["facts"]["requirements"])` 仅枚举培养方案组合和 CGS 单位差额。`progress_rows()` 对三个学期各报一行，状态仅供参考。
- 联网重读须有 BeautifulSoup，至多两个请求并发。跨日网页字节可能改变。2026-12-26 重读十页的所选字段与 2026-12-20 快照一致。

```
python -B -m university.census.faculty_detail.extension.bu_teams check
python -B -m university.census.faculty_detail.extension.bu_teams replay
python -B -m pytest university/census/faculty_detail/extension/test_bu_teams.py -q
```
