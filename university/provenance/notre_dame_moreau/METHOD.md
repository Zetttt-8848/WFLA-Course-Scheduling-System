# Moreau evidence and reproducibility · 核验方法

[Back to the findings · 返回结果](README.md)

**Scope.** This is a check on a published course and its linked activities. All five printed neighborhoods and every visible Fall 2026 section of MOR 10101 in the advising list enter the calculation. The Spring 2027 MOR 40101 pilot is kept in a separate table. Those listings supply no complete population of required student course bundles, available seats, competing room and staff commitments or resulting schedules. We therefore leave `N`, `K`, `pass_95`, violations and recovery indicators unobserved. The result cannot enter an acceptance denominator or a holdout evaluation.

**研究范围。** 本章覆盖 2026 年秋公开选课指导所列 5 个住宿区、122 个班次及课程关联活动。2027 年春高年级试点独立列示。学校未在这些资料中提供完整的本科选课需求、剩余席位、人员与教室占用或最终分配。全校指标留空，班次、时段及冲突数量均不能替代验收人数。

## Rebuild without web access · 离线复算

Use the repository's Python environment at its root. The verifier reads the frozen facts, constructs the tables in memory, runs a second calculation and compares the resulting content with the checked-in files. The output folder must be new. The explicit date below is a demonstration of one unavailable interval, with no associated person.

~~~sh
python -m university.provenance.notre_dame_moreau
python -m university.provenance.notre_dame_moreau --out output/moreau-review
python -m university.provenance.notre_dame_moreau --admission first_year_degree --tag 02 --busy 2026-09-07 08:15 09:15
python -m university.provenance.notre_dame_moreau --admission formal_cooperative_transfer
python -m pytest -q university/provenance/notre_dame_moreau
~~~

The first command checks 17,690 class–activity comparisons and reports 425 time overlaps covering 24,495 **pair-minutes**. A minute can be counted against different pairs. The third command flags section 23 because September 7 is a teaching day. Replacing it with October 19 removes that conflict during fall break. Repeat `--busy` for additional local intervals. `--buffer 15` adds 15 minutes on both sides of each commitment as a sensitivity test. It is not a campus policy.

在仓库根目录运行以上命令。第一条会核对已发布的七份结果，第二条要求新的输出目录，第三条测试一次临时占用。9 月 7 日会挡住 23 班，改成 10 月 19 日则处于假期。可重复传入 `--busy` 参数，`--buffer` 对占用前后各留相同分钟数，仅测试缓冲影响。24,495 的单位是每对时间交集分钟数的合计，同一分钟可以出现在多个组合中。

## What can be checked · 原始证据与复查方式

| Evidence | Scope and source | Recorded on |
| --- | --- | --- |
| [facts.json](facts.json) | Public [advising rows](https://advising.nd.edu/first-year-and-incoming-students/registration-tools-and-resources/how-to-choose-a-moreau-fys-section/), [syllabus](https://moreaufirstyear.nd.edu/assets/655965/moreau_fys_syllabus_f26_.pdf), [calendar](https://registrar.nd.edu/calendars/), policies and the 28 [program activity pages](https://moreaufirstyear.nd.edu/co-curricular-events/) | Original facts dated 2026-12-27, rechecked 2026-12-29 |
| [clarifications.json](clarifications.json) | [Code](https://facultyhandbook.nd.edu/assets/625900/undergraduate_academic_code_2025_final.pdf#page=4), academic exceptions, two PDF digests, [directory](https://moreaufirstyear.nd.edu/people/) aggregates and secondary event windows | 2026-12-29 |
| [pilot.json](pilot.json) | Spring 2027 [pilot](https://moreaufirstyear.nd.edu/senior-capstone/) listings in source order and [rollout](https://moreaufirstyear.nd.edu/about/) | 2026-12-29 |
| [sources.jsonl](sources.jsonl) | 48 official URLs with review date and method, including one indexed listing | 2026-12-29 UTC |

The original facts are unchanged. The additional files are independently pinned. Their canonical JSON digests and the two PDF byte digests serve different purposes. The former detect a change to the reviewed structured inputs. The latter identify the exact academic code and syllabus. HTML replay checks parsed facts and selected clauses. It cannot attest to the previous bytes of a page that has since changed. The initial replay covered 40 sources. Overlapping focused replays checked the expanded rules and seven more sources, including the partner institution and the pilot, for 47 distinct direct checks in all. A direct request to the [theatre listing](https://performingarts.nd.edu/event/19715/fpa-presents-cs-lewis-the-screwtape-letters/) failed. Its indexed duration remains conditional and is excluded from the fixed intervals.

原有事实快照保留。结构化数据摘要用于识别改动，两个 PDF 的原始字节摘要用于核对版本，网页复查只核对选定字段。共 48 个官方链接，47 个可直接复查。剧场时长仅见于官方页面的检索摘要，单列为条件测试。公开来源只保留定位链接、规则与计算所需事实。目录只计条目与职称文字类别，不保存人员身份、个人页面或提名、报名记录。

The optional online check uses `beautifulsoup4` for the directory and embedded calendar parameters and `PyMuPDF` for the two official PDFs. It follows the fixed public source list, checks host crawling rules and waits between requests. It never requests a personal calendar, registration form or authenticated service. Later revisions or access failures require review. The indexed listing is explicitly omitted. The selected-source command accepts source keys or bare decimal topic numbers.

~~~sh
python -m university.provenance.notre_dame_moreau.replay
python -m university.provenance.notre_dame_moreau.replay advising core code syllabus calendar gateway staff_list pilot capstone 1 3 14 18 20 25
~~~

在线回放与离线验证分开。前者只读公开网页与两份 PDF，后者不需要网络。对网页正文、表格或服务状态的变化要重新核对，不自动替换已审阅的规则。

## Reading the tables · 表的单位和关联

| File | Row key and meaning |
| --- | --- |
| [sections.jsonl](sections.jsonl) | `section` is the printed number. `detail` is the body tag, `heading` contains all heading claims and `agreed` requires exactly one matching claim. `days` contains the eleven teaching dates. `beloved`, `called` and `letter` are dates. `conditional` holds alternative timing assumptions. |
| [activities.jsonl](activities.jsonl) | One printed clock row. `topic` follows [facts.json](facts.json) and `choice` is the one-based row position within that topic. `source` maps to the corresponding E key in [sources.jsonl](sources.jsonl). A missing clock is distinct from a flexible interval. |
| [clashes.jsonl](clashes.jsonl) | Join `section` with the section table and `(topic, choice)` with the activity table. `session` starts at 1 and identifies the affected class date. `minutes` counts the intersection. |
| [pilot_rows.jsonl](pilot_rows.jsonl) | `position` preserves each listed row, even if the section label or CRN repeats. The `rule` points to a predicate in [pilot.json](pilot.json). |
| [checks.json](checks.json) | Summary by topic, session and population, conditional scenarios, admissions and pilot status. The sparse `by_topic` map includes only topics with an overlap, while `events.details` covers all 28 topics. |

班次按 `section` 关联。活动按 `topic`、`choice` 共同定位，`session` 是从 1 开始的第几节课。试点按原页行序 `position` 定位，以免同号班级或重复 CRN 被错误合并。活动页共 28 个，其中没有明确开始时间的活动仍在 `events.details`、例外表和来源表中。

## Dates, restrictions and workload · 日期、资格与授课负担

1. `M T W R F` mean Monday through Friday, with R for Thursday. All times are campus civil time. A block includes its start and excludes its end. A class ending at 09:15 and a commitment starting at 09:15 have zero clock overlap. Travel may still matter. Program dates run from August 24 through November 13 with the October 17–25 break. August 31 is the registrar’s last date for class changes. These are retrospective checks. No booking is attempted.
2. [routing.py](routing.py) keeps the heading and body claims separate. An unconfirmed tag, mismatched residence, unresolved admission or conflicting cooperative agreement needs review. The [academic code](https://facultyhandbook.nd.edu/assets/625900/undergraduate_academic_code_2025_final.pdf#page=5) sets a separate agreement rule for formal cooperative transfers, including at least 61 Notre Dame credit hours and the last two semesters on the main campus. The [partner description](https://www.hcc-nd.edu/gateway-program/) alone does not establish that any particular agreement or admission category applies.
3. The [history](https://moreaufirstyear.nd.edu/about/history/) distinguishes the 2015 program, the Fall 2024 pilot, and the transition announced for Fall 2025. The current [writing rules](https://advising.nd.edu/first-year-and-incoming-students/requirements-and-credits/core-curriculum/first-year-core-curriculum-requirements/) distinguish a confirmed advanced writing credit from a completed core requirement. A WRIT course remains necessary on that route. No substitution is inferred from exam scores here.
4. A [pilot cohort](pilot.json) has alternative qualifying paths. All predicates along one path must be confirmed. A missing fact yields review if any path remains possible. The empty path means no listed cohort restriction. In the language cohort, study in Rome requires a separate approval path. For Theology the major, application and approval travel together. The Stanford Hall route checks five or more semesters and approval. A valid predicate never resolves a repeated identifier or confirms enrollment.
5. The [faculty](https://moreaufirstyear.nd.edu/people/join-the-faculty/) and [peer leader](https://moreaufirstyear.nd.edu/people/become-a-moreau-peer-leader/) descriptions link a Fall 2026 roster and Fall 2027 recruitment. Their conditions are descriptive. Directory counts come from each list’s direct cards. Title categories first separate records without the whole word professor, then emeritus forms, assistant or associate professor phrases and other professor wording. Counts of individual words can overlap. Treating ten minutes before each class as reserved for peer leaders adds 138 section–activity intersections in the same comparison. This tests sensitivity only. A peer leader need not attend a given activity, and the program’s additional gatherings have no complete set of dated assignments.

各班每次课按本地时间左闭右开，端点相接只表示无分钟重叠。学术条例对一般转学和正式合作协议分别处理，Gateway 身份本身不能推断适用的合同。经确认的预修写作学分仍需配合 WRIT 课程。试点有多条达标路径时任意一条完整满足才算符合公开条件。缺失审批、授课时间或冲突编号均不能自动通过。教师及助教页面的招募学期与目录学期不同。助教提前十分钟到场的条件会新增 138 对时间重叠，不能解释成 138 名学生受影响。

## Activity arithmetic · 活动算法和边界

[review.py](review.py) compares **122 × 145** alternatives using dated intervals. [audit.py](audit.py) separately enumerates the calendar day by day and checks the exact occupied minute sets for each pair. It reconstructs the section counts, peak, due dates, alternative pairs, sensitivities, claim disagreements and every clash. It shares the reviewed inputs and generic readers. This second algorithm cannot verify absent university records or eliminate a mistake shared by the source pages.

Of 147 clock rows, event 20 has no program end and event 25 is a drop-in window. Events 1, 14 and 21 have no enumerated individual clocks in the base list. Event 17 has two starts and an explicit 60-minute performance length. Its 15-minute suggested lead is separate. The program’s ticket deadlines on October 11 and October 26 for events 17 and 20 apply to registration, not meeting duration. The 90-minute venue duration for event 20 and a 30-minute lead create a conditional 19:00–21:00 interval only. The 24-hour retreat has no verified transfer times.

For the fixed rows, choose two distinct time rows without replacement. A pair is kept only if their intervals do not intersect. A stricter scenario requires different topics. These pairs represent possible additional activity times assuming the signature event can be attended. No fixed row falls on its date. The comparison leaves the signature meetup unresolved and never awards credit. Repeats of a topic have no confirmed equivalence rule. The event-3 discrepancy and early-event advice are tested independently.

| Scenario | Count before class comparison | Range after comparison with one section |
| --- | ---: | ---: |
| No overlapping times, same topic allowed | 10,404 | 8,879–10,260 |
| Different topics | 8,575 | 7,318–8,483 |
| Different topics, exclude three dates beyond the printed event-3 heading | — | 6,994–8,100 |
| Different topics, at least one before September 30 | — | 5,022–5,976 |

The [life lab deadlines](https://moreaufirstyear.nd.edu/co-curricular-events/life-labs/) are tied to section sessions. For event 18 the tested condition is end by the start of session 10 with no collision. The optional walk model expands the activity on both sides by 20 minutes and also requires return by the tested cutoff. An event too late for that model may still be usable for another purpose. The illustrative `credit_route` assumes completion of each supplied topic. It handles event 14 as two units, distinguishes event 13’s separate assignment from event 18’s dual use and preserves all three event units when the signature event is missed. It does not determine completion, deadline compliance, approval or grading. Attendance and grading exceptions in the syllabus do not erase a scheduled conflict.

The three cap subtotals count nominal places under different population labels. A single event limit is counted once. A per-slot limit multiplies only explicitly listed slots. The figures are 1,070 under first-year students, 2,880 under students and 460 under attendees. Event 8 includes other roles in that last category. Events 1, 13, 18 and 21 lack a usable subtotal. The totals include the listed event-3 dates. They give neither a count of unique people nor a vacancy estimate.

活动页的 147 行中，有 145 个定长区间进入主核算。保留结束时间未知的演出、自由入场窗口及没有明确时刻的活动。时间组合以无序对计算，分别比较同主题、不同主题、超出标题日期和 9 月底前参加的建议。第 18 项服务能否计入作业按第 10 节开始时间做条件分析，不替代教师实际规定。报名截止、活动时段和授课时间分开。报名上限按原网页统计对象分列，不能相加当成人数或空位。独立复核按分钟集合重新计算，仍受公开数据完整性限制。
