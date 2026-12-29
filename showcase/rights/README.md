# Who keeps a full schedule?

**72 full schedules in both plans. 64 students change sides.** One simulated major, Speech & Hearing Science, goes from 2 complete schedules to 34 out of 34. Every student who gains a full schedule is matched by another who loses one.

[Download the one-file explorer](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/rights/index.html) · [Check the schedules and bounds](../../university/coordination/CONDITIONAL-GROUPS.md) · [Reproduce this page](../../university/coordination/rights_ui/)

Open the downloaded HTML in any recent browser. It works offline. The story and figures below are visible directly on GitHub.

![Comparison of two simulated schedules on the Illinois calendar. The total stays at 72. 32 students lose a full schedule and 32 gain one.](comparison.png)

## Why can’t everyone get a place?

The Illinois calendar example has **128 simulated students**. Each needs a core lecture. The original menu can fit at most 72 such places, and the reference reaches that ceiling. A 95% target would take **122** complete schedules. The remaining 56 students have partial schedules and stay in the denominator.

The alternative above is a thought experiment before publication. It reduces the full count in 11 overlapping groups. When every other group must keep its original count, no single group can improve. No experiment authorizes taking away an issued course.

## What if nobody gives up a course?

| Alternative plan | Full | Lost full | Requests met | Credits | Students with a higher peak |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference | 72 | 0 | 316 | 1,020 | 0 |
| Prioritize Speech & Hearing Science | 72 | 32 | 216 | 720 | 40 |
| Add only · maximize requests | 72 | 0 | 328 | 1,056 | 12 |
| Allow swaps · maximize credits | 72 | 0 | 328 | 1,080 | 36 |
| Protect workloads · maximize requests | 72 | 0 | 316 | 1,020 | 0 |

All changes are measured against the reference. Each row describes one checked plan. The final column counts individual increases in daily peak load, measured as contact minutes weighted by simulated intensity.

**Add courses only.** Keeping every assigned item lets 12 students take an extra course. None completes their package. The 95th percentile of student peaks stays at 860, even as 12 students take on a higher peak.

**Allow swaps before publication.** The credit-maximizing alternative replaces 24 mandatory items. It preserves the mandatory count per person. 24 students now have more time in gaps between classes.

**Protect individual workloads.** Preserving meeting counts, contact time and the other personal limits leaves no increase on any of the five academic totals with this timetable fixed.

![Daily peak changes for students and instructors under the one-major alternative. The instructor P95 falls but 4 instructors see a higher peak.](workload.png)

The one-major alternative lowers instructor P95 from 620 to 560. Yet 4 instructors see their personal peak rise. Preparation, grading and homework times are unknown.

## Explore another calendar

Choose a calendar, try any of the six earlier methods and compare it to the same reference solver. For a specific group, try preserving either the total, every full schedule or all other group counts. Each maximum belongs to its own timetable. Overlapping groups and separate maxima cannot be added.

These are **synthetic experiments** on 41 Fall 2026 calendar profiles. The explorer covers 943 group labels and 820 separate fixed-timetable objectives. Real university-wide results remain **unverified**. Calendar profiles do not establish student requests, teaching availability, room rights, eligibility or actual workload.

本页全部为合成实验。Illinois 案例的两个方案都让 72/128 名学生完整获配，其中 32 人失去完整课表，另有 32 人得到。目标需要 122 人。真实全校验收仍缺完整需求与资源记录。

[Calendar comparisons](../../university/coordination/CALENDAR-ROUTING.md) · [Capacity diagnosis](../../university/coordination/CALENDAR-DIAGNOSIS.md) · [Acceptance protocol](../../university/campus/PROTOCOL.md) · [Other case studies](../README.md)
