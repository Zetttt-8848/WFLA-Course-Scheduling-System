# UC San Diego 2026 秋微积分与共享考试资源

2026-12-26 复核 [MATH 10A](https://mathweb.ucsd.edu/~abowers/courses/10a_fall_2026/index.html)、[MATH 10B](https://mathweb.ucsd.edu/~abowers/courses/10b_fall_2026/index.html) 当季课程页与[数学系表格](TORREY_MATH.md)。主课表保留 `MATH 010A`、`MATH 010B` 及八位班号，课程页没有印出的班号来自已核对的院系表。七班讲授时间和地点相符，10A 为 001、002、003、005，含新增的 005，未纳入撤班 004。10B 为 001 至 003。

[10A 周表](https://mathweb.ucsd.edu/~abowers/courses/10a_fall_2026/calendar.html)标周一讨论，[10B 周表](https://mathweb.ucsd.edu/~abowers/courses/10b_fall_2026/calendar.html)标周三，两者讲课均为周一、三、五。48 条未撤销讨论的星期与此一致，仍有两条缺 ID。周表注明允许调整，不能证明个人联选关系或实际到课。[教学日历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.htm)投影每个讲课班 29 天。课程要求平常到课，候补期间前两周也有出席和作业要求。没有按候补上限增加学生。

[校方地图的 LEDDN 标签](https://m.ucsd.edu/maps/static/location/7001221694001656?query=LEDDN)和[数学系的 Ledden Auditorium 对照](https://mathweb.ucsd.edu/~gptesler/assigningseats.html)共同指向 HSS 2250。[注册教室属性](https://facilities.ucsd.edu/NA/ClassroomAttributes/Default.htm?view=ClassroomAttributes)列 216 席，未标适用学期。接受该别名的条件下，院系表已通过 ID、时间与地点筛选的组件中有名义室容者从 299 增到 305。只读原始表，不据此建立实际座位配额。

## 预约与周考的差别

[10A 教学大纲](https://mathweb.ucsd.edu/~abowers/courses/10a_fall_2026/syllabus.html) 与 [10B 教学大纲](https://mathweb.ucsd.edu/~abowers/courses/10b_fall_2026/syllabus.html) 都安排线下预约考试。常规每次 45 分钟，第 2、3、5、6、7、9 周为小测，第 4、8 周为期中。第 10 周可选补一次期中，考试周的期末为 110 分钟。符合同一学生同一门课程的预约只算一次，不能按四个讲课班把考试量乘四。

院系表给 10A 四个未撤讲课班各列 10 月 23 日和 11 月 20 日 18:00–18:50 的 MI。日期在教学大纲的期中周内，时长和自行预约制度与全体同时出席假设不符。没有查到具体预约与 MI 的一对一关系。保留两组证据，不把八条 MI 当成额外考试，仍须复核是否预留避让。每周的周一日期只作索引。

[教师 FAQ](https://tritontesting.ucsd.edu/computer-based-testing/instructors/cbtf-faq-for-instructors.html) 说明 CBTF 两间实验室**合计**至多 75 人，未标明确的秋季生效日。[考试要求](https://tritontesting.ucsd.edu/computer-based-testing/instructors/cbtf-requirements.html)给出常规与期末的时长上限。[学生 FAQ](https://tritontesting.ucsd.edu/computer-based-testing/students/cbtf-faq-for-students.html)将一般更改截止设在开始前 10 分钟。另有单独地点、程序和提前期的专门安排，本模型不含该渠道，不采集个人情况。[一般营业介绍](https://tritontesting.ucsd.edu/computer-based-testing/instructors/cbtf-intro.html)不能替代[具体学季开放表](https://tritontesting.ucsd.edu/computer-based-testing/hours-and-location-cbtf/index.html)，后者查询时已指向 2027 冬季。秋季实际时窗、同时开放台数、其他课程需求和已用席位均未知。

## 可重算的条件下界

`demand` 接受两门课各自的标准预约需求。若每个预约独占一个位置完整使用指定分钟数，且所有考生共享至多 75 个位置，则至少有一个位置需轮转 ⌈需求总数 / 75⌉ 次。最早开始到最晚结束的时间跨度至少是该值乘以单次分钟数。预约无需同步开始。正式通过率和实际考场占用仍未知。

例如假设两门一次分别有 40 和 36 个标准预约，单次测验跨度至少 90 分钟，期末至少 220 分钟。实际仅有 75 人时下界分别为 45、110 分钟。未提供补考请求时，第 10 周保留未知。`lectures()` 中的讲课室名义席位合计不得当作学生人数。`assessments()` 记录每门每次事件，`check(path)` 可对本地获准的院表投影再次核验。

~~~sh
python -B -m university.policies.torrey_testing --standard 40 36
python -B -m university.policies.torrey_testing --csv tmp/math-rows.csv
python -B -m pytest -q university/policies/test_torrey_testing.py
~~~

按[原院表复现步骤](TORREY_MATH.md)设置 `WFLA_UCSD_MATH_CSV` 后会额外检查相同版本的本地数据。
