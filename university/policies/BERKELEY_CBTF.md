# 伯克利 2026 年秋季机考中心预约证据

2026 年 12 月 26 日逐项核对[机考中心列出的 25 项用途](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf)。这个分母含写作评估及合列课程。8 项有可定位的考试窗口，另 1 项能核到使用组件，余下 16 项只保留中心名单。本批只覆盖秋季公开材料。

## 日期口径

| 来源 | 正常考试窗口 | 重考窗口 | 重要限制 |
| --- | ---: | ---: | --- |
| [CS 61A](https://cs61a.org/fa26/) | 1 | 4 | 期中二重考只能参加一次，四段机会分别开放预约。9 月 14 日的期中一为晚间固定考试，未当作机考窗口 |
| [CS 61C](https://cs61c.org/fa26/exam/) | 3 | 3 | Quest 及两段期中，纸笔期末独立处理 |
| [Data C88C](https://c88c.org/fa26/) | 1 | 1 | 第一场期中面向机考。未纳入 11 月 12 日晚间第二场 |
| [Data 100](https://ds100.org/fa26/) | 3 | 1 | [大纲](https://ds100.org/fa26/syllabus/) 说明日期可变，课程日历对应三次主考。12 月 7–11 日只有合并的重考时段，具体分配未知 |
| [Stat 20](https://stat20.berkeley.edu/fall-2026/) | 4 | 4 | 课程日历和[大纲](https://stat20.berkeley.edu/fall-2026/syllabus.html)对三次注册开放日和最后重考截止日有分歧 |
| [Stat 131A](https://stat131a.berkeley.edu/fall-2026/syllabus.html) | 3 | 3 | 每次期中支持一次重考 |
| [Stat 133](https://stat133.berkeley.edu/fall-2026/) | 7 | 0 | [大纲](https://stat133.berkeley.edu/fall-2026/syllabus.html)确认测验使用机考中心，未找到重考时段 |
| [Stat 135](https://stat135.berkeley.edu/fall-2026/syllabus.html) | 4 | 0 | 4 次 50 分钟测验，未找到重考时段 |

`windows()` 保留 42 段已发布日期、39 个机会组、20 个可核预约开放时刻，均使用校区本地时间。组是同一课程同一次主考或重考的预约集合。组数不能直接当作每人必考次数。空的重考次数表示没有匹配记录。以 Stat 20 的逐周日历为默认显示，`differences()` 同时给出大纲中的不同值。第四次重考最晚分别为 12 月 10 日或 4 日，实际预约系统采用何值未知。中心开放工作日与窗口相交只给出候选日，假日是否营业、具体可订场次和保留席位未核。

[Math 51 两个讲授班](https://math.berkeley.edu/~apaulin/51%20%28Fall%202026%29.html) 的 5 次测验安排不同，001 在周五讨论课堂，002 需在测验周另约机考。两次期中均在课内，未重复计入机考。测验周明细尚未核得。

## 共享设施及不同权利

- [学生指南](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students) 允许多门课共用同一场。标准试题时间 50 分钟，含签到共 60 分钟。期末为 110 和 120 分钟。超过预约开始时间 10 分钟未到按缺席处理。
- [改约及取消说明](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students/making-changing-deleting-exam) 正文和[教学人员问答](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/instructors/instructor-faq) 给 30 分钟，前页汇总表和 [Stat 135 说明](https://stat135.berkeley.edu/fall-2026/CBTesting.html) 给 90 分钟。`self_service(minutes_before_start)` 并列计算。30 至 89 分钟间有分歧，不能自行裁定。缺席记录须先移除才能再约，余位和过期例外均不保证。
- [中心特殊安排](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/students/dsp-accommodations) 由课程团队在开放预约前至少两个工作日提交。Stat 135 另有开考前一周的提前指引，两种期限锚点不同。150% 或 200% 考试时间可能跨到下一场。独室另约，[Moffitt 175](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/cbtf-location-175-moffitt) 的 16 个低干扰位和 72 个常规位分开，不能随意挪用。无个人资格或需要数据。
- `duration_basis` 标出时长按当期课程、60 分钟预约时段或设施标准记录。课程未逐次写明时，标准时长只供条件实验。重考、特殊需求和同一时刻的其他课程都会占用资源。没有读取登录服务、人员名单、站位、预约或实际考生数据。

```sh
python -B -m university.policies.berkeley_cbtf
python -B -m pytest -q university/policies/test_berkeley_cbtf.py
```

`booking()` 给出规则和来源，`roster()` 列分母，`math51()` 保留分组件证据，`progress_rows()` 供汇总。日期、开放时刻和实际可预约时间分栏存储。
