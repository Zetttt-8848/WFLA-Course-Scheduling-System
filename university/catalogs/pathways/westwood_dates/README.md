# UCLA 2026 秋项目截止日与考试时刻

[CS 31 大纲](https://web.cs.ucla.edu/classes/fall26/cs31/syllabus.html)把第一次期中安排在 10 月 27 日星期二晚。项目 3 在次日 23:00 截止。10 月 20 日的[课程通知](https://web.cs.ucla.edu/classes/fall26/cs31/announcements.html)列了三种需报名的晚间场次。第二轮期中在 11 月 17 日晚，前一天有项目 5 截止，当天公布项目 6。该课的两个项目节点都能关联同一套公开样表，无法从截止日确定学习投入。

## 同一组可见教学时段

沿用[数学与计算机时刻对照](../westwood_clock/)的 COM SCI 31 加 MATH 31A 案例。它出现在两份工程样表第一年首季，25 个可见教学组合不存在周内时段重叠。假设相应周仍按正常周时刻表上课，对每个组合逐一叠加当次三种期中时刻。

|事件|场次|单次试配数|从考试结束到次日最早可见课的分钟范围|
|---|---|---:|---:|
|10 月 27 日期中|17:30–18:35、18:00–19:05、18:15–19:20|75|760–1,225|
|11 月 17 日期中|19:20–20:25、19:40–20:45、20:05–21:10|75|650–1,115|

可见时间均无重叠。例如第二轮 21:10 结束、次日数学 08:00 开始时，仅隔 10 小时 50 分。这个间隔还包含通勤、用餐、作业等未知活动，不能当成睡眠时长。未验证报名余位、讨论班联动、其他课程、当日变更与逐班日期，150 为两个单次实验数量相加。期末的三组起止钟点来自 12 月 3 日更新，按大纲原时窗作白天解释。校方指定应试组别，未将其作为自由选项，也没有记录分组条件。9 月 27 日公开警示另外列出 MGMT 102A 和 PHYSCI 5 的期中冲突，仅限此季、此课的提醒。

## 单课记录口径

三门课来自公开教学页面。PAGES 中的 7 份来源于 2026-12-26 访问，原响应 SHA-256 和位置见 [events.json](data/events.json)。项目和实验不保留题面，人员信息不入库。时间采用校方本地钟点，来源未明确时区的字段留空。项目通知日期仅代表网页显示的公布或可以开始日期。

|课号及适用范围|带日期事件|明列日期与时刻的交付|能关联单项评分的事件|单项合计|
|---|---:|---:|---:|---:|
|CS 31 课程大纲及考试更新|13|10|3|64%|
|[CS 35L 第 2 讲课班](https://web.cs.ucla.edu/classes/fall26/cs35L-2/assign.html)拟定表|19|6|10|39%|
|[CS 111 拟定表](https://web.cs.ucla.edu/classes/fall26/cs111/syllabus.html)|7|0|7|63%|

* CS 31 有 7 个项目，含两次预热和项目 4 两个分项，共 10 个交付点。每点都有对应通知。三处划去日期以历史值保留，计数只用修订日期。项目按整类权重记录，未平分到每点。
* CS 35L 的 6 次编号作业注明须早于 23:55。项目节点和调查保留日期，未推断时刻。[课程通知](https://web.cs.ucla.edu/classes/fall26/cs35L-2/news.html)和拟定表均指向 11 月 5 日的第 4 次作业。[计分表](https://web.cs.ucla.edu/classes/fall26/cs35L-2/grading.html)规定项目整体占比，未逐项分摊。
* [CS 111 计分表](https://web.cs.ucla.edu/classes/fall26/cs111/grading.html)明列实验 1 至 4 平分 32%，所以各按 8% 计。12 月 4 日是全部提交的最后日期，单独保存。CS 35L 和 CS 111 的期末未在相应表内给出确定日期，未推排。
* 每门课的分类权重均合计 10,000 个基点。零散日期能关联的权重只是其中一部分。未知单项权重在 `events()` 中留空，`daily()` 同时给出已知部分和缺项数。分数占比不代表作业时长。
* 同一课程的秋季样表列命中 CS 31 两次、CS 111 三次。CS 35L 在这批可比样表中没有秋季位置。三门课没有同栏证据，无法据此推断学生实际共选这些课程。

```python
from university.catalogs.pathways.westwood_dates import records

for event in records.events():
    if event["course"] == "COM SCI 31":
        print(event["key"], event["date"], event["time"], event["source"])
for case in records.midterm_cases():
    if case["minutes_to_first_observed_next_day"] == 650:
        print(case["sections"], case["end"])
```

`at` 为来源键、表序和行序，后两者从 1 起。静态证据不包含老师临时通知、私人课程平台或个体记录。仅依赖 Python 标准库即可离线审计，采集另需 lxml。每次网络采集使用新目录，源页变更后重新复核。

```sh
python -B -m university.catalogs.pathways.westwood_dates.records
python -B -m unittest university.catalogs.pathways.westwood_dates.test_dates
python -B -m university.catalogs.pathways.westwood_dates.source --fetch --out tmp/catalogs/dates-new
python -B -m university.catalogs.pathways.westwood_dates.records --from-directory tmp/catalogs/dates-new --publish
```
