# Who gets a clear schedule?

**Cornell · Fall 2019** &nbsp; / &nbsp; Historical registrations, simulated time slots

**Later results.** This article preserves the first two searches. [One fewer slot?](cornell/) follows all four studies, including a clear 28-slot assignment across both levels and a 20-slot one for the undergraduate code. Try merging any two slots to see who would be double-booked.

Two schedules leave almost the same number of people with a clash. The difference is only **13**. Follow the same people across both schedules and **233** switch sides.

[Download the interactive comparison](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/ithaca.html) · [Check the first study](../university/ithaca/RESULTS.md) · [Check the second study](../university/ithaca/BOUNDS.md)

This page works on GitHub. To change the number of slots or explore a group, open the downloaded HTML file in a browser. It runs offline without an account.

![At twenty slots, 123 people gain a clash-free schedule, 110 lose one and 636 have a clash both times.](ithaca-flow.svg)

## Count pairs or count people?

Suppose three of your classes meet at once. That creates three overlapping pairs and one person with a conflict. A solver could improve its pair count by moving one of the three classes. You would still be double-booked.

In this test, each of 6,072 classes receives one abstract slot. At 20 slots, counting affected people first reduces the headcount from 759 to 746. The number of class pairs colliding across registrations rises from 820 to 838. Every one of the 118,314 registrations stays in the comparison.

| Classes per person | People | Affected with pairs first | Affected with people first | Gained | Lost | Affected share after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1–3 | 2,364 | 5 | 6 | 0 | 1 | 0.25% |
| 4–5 | 9,784 | 186 | 183 | 25 | 22 | 1.87% |
| 6–7 | 8,054 | 335 | 333 | 46 | 44 | 4.13% |
| 8+ | 1,849 | 233 | 224 | 52 | 43 | 12.11% |
| All | 22,051 | 759 | 746 | 123 | 110 | 3.38% |

Among people with eight or more classes, **224 of 1,849** still have a clash. A lecture and lab can appear separately. Registration count alone does not measure credits, required work or course difficulty.

In the separate undergraduate-coded group, including pre-baccalaureate continuing education, both searches leave 474 people with clashes. Yet 39 gain a clear schedule and 39 lose one. Excluding other levels is a sensitivity check. It removes the scheduling constraints of the other 7,240 people in the archive.

## Could everyone avoid a clash?

![In the later joint search the count drops from 118 people at 24 slots to zero at 31, with a reversal at 28.](ithaca-slots.svg)

At least 24 slots are needed for all levels. In one group of 24 classes, every pair shares at least one person. A schedule with 31 slots separates all enrolled pairs. At 30 slots one pair still affected seven people. The search can miss a better solution.

The busiest of the 31 slots has **3,817 registrations**. That matches the lower bound from dividing 118,314 registrations among 31 slots and rounding up. It is a load count. It does not establish that rooms, instructors or transfer time are available.

The earlier undergraduate-coded projection found a clear arrangement at 21 slots. The later search at 21 reduced the number of clashing class pairs from 53 to 47, while the number of people affected rose from 78 to 294. Both attempts remain in the records.

## What the evidence covers

These studies use anonymous [Cornell enrollment evidence](../university/provenance/cornell_enrollment/) and hypothetical equal-length periods. The data omit unmet requests, student eligibility, true meeting patterns and a complete record of available teachers and rooms. They cannot establish a real campus-wide completion rate. The explorer and its JSON export carry aggregate comparisons only.

康奈尔 2019 年秋季的公开登记记录有 22,051 人。20 个时段是假设。两张表相差 13 名冲突者，实际有 123 人从有冲突变为无冲突，110 人则相反。原始请求、席位、师资和教室信息不足，真实全校可行率仍无法计算。

[Independent checks](../university/ithaca/audit.py) · [Rebuild this page](../university/ithaca/gallery/) · [Building closure at Illinois](illinois.md) · [Berkeley class cancellation](README.md)
