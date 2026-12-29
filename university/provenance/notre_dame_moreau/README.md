# Notre Dame · How a neighborhood changes the schedule

**MOR 10101, Fall 2026 · University of Notre Dame, Indiana**

Use [the neighborhood list](https://advising.nd.edu/first-year-and-incoming-students/registration-tools-and-resources/how-to-choose-a-moreau-fys-section/) to compare two nearby sections. Friday section 20 appears under God Quad, yet its heading starts at 23. Monday section 23 appears both in that heading and in the list. Both times are known. The registration status of section 20 needs confirmation.

**圣母大学本科一年级研讨课**。学生应选择与住宿区相符的班级。周五的 20 班列在 God Quad 明细内，标题却从 23 班开始。下面保留标题、明细和两者一致的范围，五个有歧义的班不自动视为可选或取消。本研究没有全校原始请求、学生资格、可用席位、教室和已获配名单，正式验收仍无法判断。

[122 sections](sections.jsonl) · [147 event rows](activities.jsonl) · [425 class–event clashes](clashes.jsonl) · [Checks](checks.json) · [Sources](sources.jsonl) · [Methods and reproduction](METHOD.md)

## Which sections belong to each group? · 住宿区与班次

MOR 10000 is a preassigned NOVO registration marker. Only MOR 10101 takes a seat and carries one academic credit. PATH may warn about the preassigned marker. A NOVO eligibility error still needs investigation. The advising page describes additional seat releases during registration. No exact release, occupancy or vacancy series is supplied.

| Neighborhood | Tag | Member labels | Detail rows | Heading range | Agreed rows | Weekly times, detail | Weekly times, agreed |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| North | 01 | 6 | 19 | 1–19 | 19 | 14 | 14 |
| God | 02 | 6 | 15 | 23–34 | 12 | 13 | 10 |
| East | 03 | 8 | 34 | 35–70 | 34 | 22 | 22 |
| South | 04 | 7 | 25 | 69–93 | 23 | 17 | 15 |
| West | 05 | 7 | 29 | 94–122 | 29 | 19 | 19 |

The headings omit 20–22 and claim 69–70 in both East and South. The detail lists put 69–70 only in South. All 122 remain in the timetable. A heading-only count would give 121 claims on 119 unique IDs. There are 117 agreements. Member labels include Holy Cross Gateway and a temporary housing location. They are not a census of occupied buildings.

The [Registrar calendar](https://registrar.nd.edu/calendars/) and [syllabus, pp. 1–2](https://moreaufirstyear.nd.edu/assets/655965/moreau_fys_syllabus_f26_.pdf#page=1) give 11 weekly sessions of 75 minutes per section, 100,650 planned section-minutes over 1,342 meetings. They occupy 31 distinct weekday/time combinations. The maximum is 14 simultaneous sections on Mondays, 15:30–16:45. September 7 remains a class day. The week of October 19 is excluded.

MOR 10000 只标识住宿区，不能重复计成一门课。20–22 班没有标题覆盖，69–70 班同时落在 East 和 South 的标题范围内。五个班都保留在时段核算中。校历明确 9 月 7 日照常上课，10 月 17 至 25 日放假。实际教室、班额和增开席位需要另行核实。

## Who needs the course? · 新生、转学与联合项目

- [Notre Dame first-years](https://advising.nd.edu/first-year-and-incoming-students/requirements-and-credits/core-curriculum/first-year-core-curriculum-requirements/) take the seminar in the fall. The University Seminar (USEM) and Writing and Rhetoric are separate first-year obligations in either order. A USEM can cover a second core area without a second seat. With confirmed advanced writing credit, the WRIT replacement may come later. WR 13200 also includes 10–12 off-campus hours without dated times.
- [Academic Code §2.2.1.4, p. 4](https://facultyhandbook.nd.edu/assets/625900/undergraduate_academic_code_2025_final.pdf#page=4) exempts degree-seeking transfer students from the first-year seminar. The senior capstone still applies. For a transfer under a formal [cooperative agreement, §2.2.6](https://facultyhandbook.nd.edu/assets/625900/undergraduate_academic_code_2025_final.pdf#page=5), the contract governs graduation requirements. Check it separately before applying either Moreau rule.
- [Holy Cross Gateway](https://www.hcc-nd.edu/gateway-program/) appears in South. Its partner page still describes two first-year Moreau terms. [Notre Dame describes a change in Fall 2025](https://moreaufirstyear.nd.edu/about/history/) with the second course deferred. Confirm the relevant cohort and actual tag before any cross-institution registration. No spring obligation or transfer status is assigned here.

一般攻读学位的转学生豁免一年级研讨课，仍须修读毕业阶段课程。依正式校际合作协议转入者的毕业要求按协议另核。Holy Cross Gateway 的合作方简介与 Notre Dame 改制后的表述不一致，不能据此推定第二学期安排。大学研讨课 USEM 可以同时满足写作和另一门核心要求，每次选班只占一个位置。

### A different year, a different gate · 高年级试点另计

The [Spring 2027 pilot](https://moreaufirstyear.nd.edu/senior-capstone/) of MOR 40101 is voluntary. Its introduction announces 20 sections. The [published list](pilot_rows.jsonl) contains 17 rows with 16 distinct section labels and 16 distinct course reference numbers (CRNs). Two rows use section 18 and another two share CRN 39489. None was relabeled or merged. 13 rows have an explicit cohort condition. The two Engineering rows identify a preferred audience while remaining open. The pilot list supplies no meeting times.

The [planned rollout](https://moreaufirstyear.nd.edu/about/) addresses graduating seniors in spring 2029. The [Fall 2026 syllabus, p. 3](https://moreaufirstyear.nd.edu/assets/655965/moreau_fys_syllabus_f26_.pdf#page=3) also refers to spring 2029, while [the September event](https://moreaufirstyear.nd.edu/co-curricular-events/an-evening-with-the-president-w-fr-robert-dowd-c-s-c/) refers to a 2030 commencement. A student’s senior term depends on the actual cohort and graduation plan.

2027 年春试点为自愿参加的高年级课程。简介称 20 班，逐行只见 17 条。18 班和编号 39489 分别重复，保留四行冲突。工程学院两个班面向全校，另有专业、学院、住宿年限和审批条件，详见[规则表](pilot.json)。2029 年计划推广不等于每名 2026 年秋季新生都在该年修读，两个学期的班次和规模分别核算。

## Counts of people and work · 师资与授课任务

The [program introduction](https://moreaufirstyear.nd.edu/) reports a cohort of 129 faculty and staff. The [Fall 2026 directory](https://moreaufirstyear.nd.edu/people/) shows 127 faculty cards and 123 peer leader cards. The roster categories differ from the section list. Neither difference identifies a reserve instructor or extra capacity.

Among faculty card titles, 77 contain the word professor. Disjoint text groups include 14 associate, 4 assistant, 2 emeritus forms and 57 other professor wordings. Another 50 lack that word. Formal rank, FTE and teaching hours cannot be recovered from title wording.

The [instructor](https://moreaufirstyear.nd.edu/people/join-the-faculty/) and [peer leader](https://moreaufirstyear.nd.edu/people/become-a-moreau-peer-leader/) role descriptions each mention one section. Peer leaders are also upper-class students with their own timetable, meetings and outside duties. If each class requires both roles, Monday’s peak needs at least 14 simultaneous positions in each role. Neither the advising estimate of about 19 students per class nor the program’s approximate cap of 20 creates an exact capacity.

项目简介写 129 名教师与职员，目录列有 127 个教师条目、123 个同伴助教条目。职称关键词只用于统计公开文本，不能推定正式职级或合同。助教本人也有课程，不能因两个数字相减就增加可替补人手。

## A date can change which activities count · 截止时间与活动

The [program](https://moreaufirstyear.nd.edu/co-curricular-events/) requires attendance and reflection covering three event units. The [signature event](https://moreaufirstyear.nd.edu/co-curricular-events/an-evening-with-the-president-w-fr-robert-dowd-c-s-c/) on September 24 is expected unless an unavoidable conflict prevents attendance. It has its own no-registration exception. An extra event before September 30 is recommended. The [Beloved and Called Life Labs](https://moreaufirstyear.nd.edu/co-curricular-events/life-labs/) are due in sessions 5 and 10 respectively. The final letter falls one week after session 11. Its deadline does not automatically extend to other work.

The 28 topic pages list 147 time rows. 145 have a dated, fixed interval on the program’s own terms. Across 17,690 section–event pairs, 425 overlap. Each section encounters 1–11 such clashes. One student would select only some activities. These are conflicts between options, with no implied count of people affected.

[Volunteering](https://moreaufirstyear.nd.edu/co-curricular-events/volunteer-opportunities-w-the-robinson-community-learning-center/) counts toward both an event and the Called lab. Its 53 time options have no fixed public capacity. The following is a timing sensitivity using the start of each section’s tenth session as the cutoff. The source describes the due class without specifying an exact submission minute.

| Event 18 compared with each of 122 sections | Section–time pairs |
| --- | ---: |
| All listed alternatives | 6,466 |
| Ends after session 10 starts | 1,067 |
| Ends in time but overlaps class | 136 |
| Ends in time with no overlap | 5,263 |
| Of those, ends on an earlier calendar day | 5,249 |
| Of those, ends on the same day | 14 |
| Fits with a 20-minute travel allowance on both sides | 5,025 |

The last row applies the approximate walk from Main Circle as a symmetric sensitivity. Actual origins, accessibility needs and time for writing are unknown. The last three rows are subsets of the no-overlap row.

课外活动须完成三项并反思。志愿服务还可计入 Called 作业。若按各班第 10 节开始前结束，5,263 个班与服务时段组合符合且无撞课，其中 14 个当天才结束。另按双向各留 20 分钟步行测试，剩 5,025 个。这只是时间筛选，未核实具体教室、交通、反思时间或可用名额。

### Exceptions worth preserving · 保留例外

- The [signature event](https://moreaufirstyear.nd.edu/co-curricular-events/an-evening-with-the-president-w-fr-robert-dowd-c-s-c/) has a public calendar template showing 19:00–20:00 without a timezone. If interpreted locally, 25 sections meet that day. The shortest gap is 40 minutes. The required section meetup time is unknown.
- [Event 3](https://moreaufirstyear.nd.edu/co-curricular-events/art-and-mission-w-campus-ministry/) lists 3 starts in October after its September heading. We retain the times and also count pairs without them. [Event 13](https://moreaufirstyear.nd.edu/co-curricular-events/dating-at-notre-dame-w-prof-bill-mattison-and-moreau-peer-leaders/) offers a separate assignment option. Its stated 200-student limit does not specify whether it applies per date.
- [The retreat](https://moreaufirstyear.nd.edu/co-curricular-events/journey-retreat-w-campus-ministry/) spans October 2–3 and counts as two events. The [campus listing](https://weareall.nd.edu/get-involved/upcoming-events/2026/10/02/journey-retreat/) gives a shorter, same-day display. 13 sections meet on October 2. Any overlap or travel remains unknown.
- [Event 20](https://moreaufirstyear.nd.edu/co-curricular-events/the-screwtape-letters-w-c-s-lewis-on-stage/) lists 19:30 on October 29. The indexed [venue listing](https://performingarts.nd.edu/event/19715/fpa-presents-cs-lewis-the-screwtape-letters/) gives a 90-minute duration, yielding 21:00 as a conditional finish. Direct venue retrieval failed. The [sold-out report](https://moreaufirstyear.nd.edu/news/the-devil-came-to-dpac-fpa-presents-c-s-lewis-the-screwtape-letters/) does not identify Moreau attendance.
- [Event 21](https://moreaufirstyear.nd.edu/co-curricular-events/discerning-work-w-the-center-for-career-development/) gives general hours. [Event 25](https://moreaufirstyear.nd.edu/co-curricular-events/restfest-w-student-health-and-wellness/) allows three 20-minute rotations. Assuming consecutive rotations, sections 5, 44 and 100 can fit three of the four start options. The earliest retained start for those sections touches the end of class. Travel remains unknown. Four start options do not multiply one registration cap.

重点活动的公开日历链接没有时区。退修活动一次计两项，实际出发和返回时间未核实。校方不同页面的日期或时长不一致时分别保留，未把一次报名上限按可选开始时间重复放大。

## Reproduce · 复算

~~~sh
python -m university.provenance.notre_dame_moreau
python -m university.provenance.notre_dame_moreau --out output/moreau-review
python -m pytest -q university/provenance/notre_dame_moreau
~~~

The first command independently rebuilds occupied minutes, examines the event pairs and compares each published table. See [METHOD.md](METHOD.md) for source dates, units, material limitations and the optional online replay. 中文数据说明和复算方法见同一文件。
