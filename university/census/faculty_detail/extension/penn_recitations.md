# 宾夕法尼亚大学 CIS 1200 辅导组与换组条件

范围为 2026 秋。课程[教学大纲](https://fling.seas.upenn.edu/~cis120/current/syllabus/)把每周 recitation 描述为 10–20 人一组、两名助教共同带领，另有全学期 3–4 次跟进会面。课程[问答](https://fling.seas.upenn.edu/~cis120/current/faq/)也明确要求登记并参加辅导组，每组两名助教。允许两次缺席，之后有扣分。某周遇到冲突改去另一组须获对方助教许可，并至少在两组中较早一场开始的 24 小时前通知两方。

[当季教学日程](https://www.seas.upenn.edu/~cis120/26fa/schedule)标为暂定，共 16 个周次标签，明确第 6 和 14 周停辅导。其余周未逐班确认开课，不按 14 周直接累计实授时长。没有公开的实际在班人数、全体分组、助教任用和答疑或批改用时。

## 可用的条件计算

`group_scenario(students, disjoint_periods)` 将上述人数范围暂作硬限额，假设每组可使用任一互不重叠的时段，助教可跨时段重复带组，同时只能带一组。人数为 n 时最少组数是 n 除以 20 向上取整，仅当组数不超过 n 除以 10 向下取整才可实现。把组员和组时段分别尽量均分即可实现最小并发量。返回 `balanced_sizes` 为人数和组数的数对，另列助教带组人次与最小并发人数。

例如假设 41 人、两个互不重叠时段，可按 14、14、13 人分成三组，每周带组共六人次，至少四人须在同一时段到场。这是假设下的要求，未观测实际供给。若只有九人，按本假设无可行分法，不能因此认定学校会取消该班。

`notice_review(own_start, alternative_start, notified_both_at, host_permission=...)` 以带时区的日期时间判断同一教学周内临时换组的通知时效，传入的通知时刻为两方均已获知的时间。按 UTC 判断是否早到 24 小时，只输出时限与许可的独立状态，审批和余位仍待确认。

运行 `python -m university.census.faculty_detail.extension.penn_recitations check` 离线核查，`replay` 用 Beautiful Soup 复核三个来源。前两页含滚动路径 current，学期变更会停止重放，避免把新学期条款写到 2026 秋。`progress_rows()` 一条，单测见 `test_penn_recitations.py`。
