# Berkeley 2026 秋季考试、讨论班与共用测试中心

2026-12-26 复核。四门课的教学计划含 6 个讲课、8 个统计课配套时段和 1 个开放实验室。`teaching()` 标出每条来源、教室上限和历史班额。`attendance()` 另存到课条件。学生能否同时登记、房间是否空闲和当前席位均未核实。

## 不同课程的条件

- [MATH 51](https://math.berkeley.edu/~apaulin/51%20%28Fall%202026%29.html) 的 001 和 002 分别对应 [P59 院表](BERKELEY_MATH.md) 的 27288、27289。同一 Wheeler 150 的前后两个授课班，按课程站写到 09:30 与 11:00，院表为 09:29 与 10:59。001 要求按登记班到讨论，每周三小时，五次小测在周五讨论中。002 在周二、四 17:00–18:30 另有可选开放实验室，小测在 CBTF。到场可选不能直接推导免除讨论登记。五次小测的日期取自该页课程日历。10 月 1 日、11 月 5 日均为课内期中。两个讲课班的期末日期与场地各异。
- [MATH 54 两个讲课班](https://math.berkeley.edu/~kwohm/Math54-FA26.html)为 22384、22385。[大纲](https://math.berkeley.edu/~kwohm/Syllabus54-FA26.html)要求按登记班参加讨论，[课程日历](https://math.berkeley.edu/~kwohm/Calendar54-FA26.html)列首个讨论日 8 月 28 日，8 月 26 日与两次课内期中日 9 月 30 日、11 月 4 日无讨论。十次约 15 分钟的小测中，第八次移到 11 月 13 日周五，其余为周三。不能每周再额外占一个固定时段。
- [STAT 135](https://stat135.berkeley.edu/fall-2026/syllabus.html) 有一讲和六个周二小班。讨论从 9 月 8 日开始记到场分，13 周中 9 周达到该项满分。期中为 10 月 15 日 20:00–22:00，地点按大纲原标 UABX100。两条配套历史索引 [102](https://classes.berkeley.edu/content/2026-fall-stat-135-102-lab-102)、[106](https://classes.berkeley.edu/content/2026-fall-stat-135-106-lab-106) 讲明各 35 的限额和 6 的候补上限。其余 4 个小班的上限保持空值。
- [STAT 151A](https://stat151a.berkeley.edu/fall-2026/) 的两班实验均在 Gateway B1012，明示要求到场，允许 4 次不计。历史班号 [20727](https://classes.berkeley.edu/content/2026-fall-stat-151a-101-lab-101)、[20728](https://classes.berkeley.edu/content/2026-fall-stat-151a-102-lab-102) 各限 35，候补上限各 8。主课 [Moffitt 145](https://odac.berkeley.edu/navigating-berkeley/classrooms/145-moffitt) 的名义室容 80，主课班额未知。4 个 STAT 班号均来自约 5 个月前的校方检索索引。与课程站核对课号、节号、星期、起点和地点，索引结束为 :59，课程站写到下一整点，两列分存。统计课的 10 个时段中 8 个能按 [ODAC 已核目录](BERKELEY.md)对应容量。
- `fixed_exams()` 按讲课班列 10 项期中与 6 项期末。9 项期中在课内，时段是外框。`lecture_conflicts()` 只核共同星期的讲课与明确日期的期末。MATH 51 001 和 STAT 151A 的讲课同为周二、四 09:30 开始，期末也都在 12 月 15 日 15:00 开始。其余组合仍需另查讨论、实验、候补、先修与预约。

## 预约窗口不等于座位

[Berkeley CBTF 秋季清单](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf)包含 MATH 51、STAT 135、CS 61A、CS 61C、EE 156 等。[场地说明](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/cbtf-location-175-moffitt)列主场 Moffitt 175 常规 72 席和另设的 16 个低干扰席位，未注明适用学期。[教师安排](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/instructors)列普通测验 50 分钟、期末 110 分钟，原课程原计划优先。未取得每次开放、监考和已用名额。

`appointments()` 保存 MATH 51 002 五次预约范围、STAT 135 四次 50 分钟测验范围，以及 [CS 61A](https://www-inst.eecs.berkeley.edu/~cs61a/fa26/) 公开索引的期中二另考 11 月 5–6 日。只核查这些公告。范围端点按页面保留。STAT 135 的范围表首末相距三天，另有三天窗口的说法。MATH 51 部分范围包含教学假日。不能据端点生成每个自然日都有预约的假设。

`shared()` 在这十项公告中检出一对交叠。9 月 14–17 日同时列为 MATH 51 002 的第 2 次和 STAT 135 的第 1 次预约。`pressure(36, 37)` 只演示两课各申请 36、37 个常规座位且都占满标准 50 分钟的条件。假定都在上述主场，至少有一席处理两次，跨度下界 100 分钟。改为各 36 则下界 50 分钟。未把 16 席加到常规池。申请数、数学课时长、个人时窗和其他课负荷都未观测。

[预约操作页](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students/making-changing-deleting-exam)正文提到提前 30 分钟，末表又列提前 90 分钟。[教师问答](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/instructors/instructor-faq)与[学生问答](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students/student-faqs)分别给出这两种说法。[统计课预约说明](https://stat135.berkeley.edu/fall-2026/CBTesting.html)与该课大纲也有口径差异，不据此假设可在最后一刻自由调换。[到场须知](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students/cbtf-getting-started-students)要求预留 10 分钟签到，不把它直接算成额外工作站占用。

```powershell
python -B -m university.policies.berkeley_windows --example 36 37
python -B -m pytest -q university/policies/test_berkeley_windows.py
# 若有获准的本地 51 课程页面，可比对原响应和十条测验元数据
python -B -m university.policies.berkeley_windows --html tmp/math51.html
```
