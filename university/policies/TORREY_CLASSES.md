# UCSD 数学课的联动、转场与逐次授课变更

2026-12-26 对照[数学系秋季班表](TORREY_MATH.md)与六门 2026 秋季课程网站。`components()` 并列 8 个讲课和 8 个讨论的八位班号、三段式编号、钟点及地点。八位班号来自 10 月 21 日版系表。课程网页另核星期、时刻与地点，可能和班表同源。讨论的 `parent_id` 仅关联同组讲课，不表示取得 TSS 联选资料。

| 校方课程来源 | 核对的讲课 ID | 证据与例外 |
|---|---|---|
| [100A](https://mathweb.ucsd.edu/~cpopescu/Fall2026/100A/100A.html) | 00001759 | 只适用周二、四 11:00 组。讨论周一 14:00 和 15:00 同在 APM 2301。另一个 09:30 组也在 APM B402A，不能按房号单独联结。 |
| [104A](https://mathweb.ucsd.edu/~cpopescu/Fall2026/104A/104A.html) | 00001778 | 周二、四 09:30，周三 17:00 讨论。这门课与上述 100A 明示讲课必须到场，四场期中均与授课时段相符。两门期末有日期、房间，钟点未标午别，保留 `raw_clock`。 |
| [140A](https://mathweb.ucsd.edu/~bseward/140a_fall26/) | 00001800 | 周三两次讨论。线下考试，期中只核到 10 月 22 日和 11 月 19 日，无补考，期末为 12 月 10 日 15:00–18:00。录像故障不免除学生到课责任。 |
| [142A 教学页](https://mathweb.ucsd.edu/~jeggers/math142a/instructors.html) | 00001806、00001807、00001808 | 公开教学页核到三个授课起点和讲堂，后两项均写成 002，系表把 12:00 PETER 102 列为 003。保留两值，最后一项单列复核。 |
| [184 大纲](https://cseweb.ucsd.edu/~dakane/Math184/Syllabus.pdf#page=1) | 00001866 | 系表 11:00–11:50，大纲午别疑似误写成 pm，[课程主页](https://cseweb.ucsd.edu/~dakane/Math184/)写至中午。周五 15:00 或 16:00 可任选方便的讨论到场。系表另两个已取消讨论未纳入。三次课内考试只占原课程窗口，不叠加。11 月 25 日单次课改网上举行。 |
| [188](https://mathweb.ucsd.edu/~ssam/188/) | 00001884 | 讲课 COA 121 和周二晨间讨论 WLH 2208 均可独立核对。10 月 26 日、11 月 18 日期中未给钟点，12 月 9 日 08:00–11:00 期末。 |

`shared_teaching()` 仅记录两个班的共同教师署名关系，不形成可追踪的人员名单。104A 到 100A 的 APM 2402 → B402A 有 20 个共同投影日，表面间隔 10 分钟。不能推断走楼时间、实际到场、其他时段可用或劳动负担。`mode_changes()` 仅改 184 的一次授课方式，不宣称相应教室已释放或重排开始时刻。

`assessments()` 的 13 项期中和 6 项期末按课程级通知统计。184 期末依据 11:30 至 2:30 pm 和非实验课 3 小时上限解释为 11:30–14:30，标记 `three_hour_span`。任何无午别的 100A、104A 期中均借助对应授课时钟，单列 `paired_lecture_clock`。[142A 统一课程日历](https://mathweb.ucsd.edu/~jeggers/math142a/calendar.html)的两场课外期中为 20:00–21:00，班表三组均为 20:00–21:20。保留两种结束时刻及 6 条班号层差异，可另做冲突敏感性检验。两来源可能分别描述试卷时间和预留时间，不能同时向同一学生加两个考试。[大纲](https://mathweb.ucsd.edu/~jeggers/math142a/syllabus.html)另要求避开期末冲突。

[Academic Senate 2026-02-23 版](https://senate.ucsd.edu/operating-procedures/educational-policies/courses/epc-policies-on-courses/policy-exams-including-midterms-final-exams-and-religious-accommodations-for-exams/)规定课内期中不得超过课长，课外期中最多 2 小时，须在期初大纲提前说明。除 TTC 考试外，课外期中需列入正式班表。非实验课期末不超过 3 小时，选择考试相冲突的课程不能直接作为获准另考的理由。TTC 期末可异时。教师原则上须在场，跨房间和 TTC 有例外。个别获准替代安排未知，未从姓名、考试或成绩推算任何学生情况。

对 [P56](TORREY_ENROLLMENT.md) 另作交叉核对。[当季校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html) 2026-10-07 更新，明确第 15 个教学日为 10 月 14 日。[预约与登记表](https://blink.ucsd.edu/instructors/courses/enrollment/calendars/2026.html) 2026-12-01 更新，明确 10 月 9 日结束自动候补与常规 TSS 加课。日期相符，仍需单独核实旧 ISIS 超注册政策是否适用。

```powershell
python -B -m university.policies.torrey_classes
# 可选，使用获授权且通过 P50 摘要比对的 CSV
$env:WFLA_UCSD_MATH_CSV = (Resolve-Path tmp/math-rows.csv).Path
python -B -m university.policies.torrey_classes --csv $env:WFLA_UCSD_MATH_CSV
python -B -m pytest -q university/policies/test_torrey_classes.py
```
