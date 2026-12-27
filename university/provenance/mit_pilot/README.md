# Who received an offer in MIT’s communication course pilot?

In fall 2014, MIT reported that 67% of waitlisted students received an offer. Only 54% of waitlisted students joined a single list. If both percentages refer to the same group and are exact, 13–46% of all waitlisted students joined multiple lists and received at least one offer. [MIT News](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217)

**This measures one stage of a historical pilot.** A student could decline an offer, hold an alternate seat or still lack another required class. The number of students with a complete feasible schedule and the 95% campus result remain unknown.

麻省理工学院 2014 年秋季试点有 2,184 名工具用户。校方没有公布其中多少人加入候补，也未给出每人完整的课程需求。下表分别列出工具用户、志愿填报者、候补学生、登记人次和问卷答复者。只有在候补统计对应同一组学生且百分比四舍五入到整数时，才可推得其中约 12–46.5% 同时符合加入多份候补名单和收到邀请两个条件。这一范围不能用作全校排课可行率。

## Published observations

[MIT Faculty Newsletter, Vol. XXVII No. 2, November–December 2014](https://web.mit.edu/fnl/volume/272/henderson.html) describes the undergraduate CI-H pilot, including the writing-focused CI-HW subset. The [same article on PDF page 16](https://web.mit.edu/fnl/volume/272/fnl272.pdf#page=16) confirms the three headcounts and the first-or-second-choice percentage. These two formats refer to one publication. [MIT News, Office of the Dean for Undergraduate Education, December 17, 2014](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) reports separate outcomes.

| Observation | Value | Population or unit | Source location |
| --- | ---: | --- | --- |
| Used the pilot tools | 2,184 | Pilot users | [Opening, second paragraph](https://web.mit.edu/fnl/volume/272/henderson.html) |
| First-year students | 971 | Pilot users | [Opening, second paragraph](https://web.mit.edu/fnl/volume/272/henderson.html) |
| Second-year students | 681 | Pilot users | [Opening, second paragraph](https://web.mit.edu/fnl/volume/272/henderson.html) |
| Received first or second choice | 85% | Fall scheduling group, exact base unspecified | [Scheduling algorithm bullet](https://web.mit.edu/fnl/volume/272/henderson.html) |
| Scheduled for a primary or alternate selection | 89% | Subject Selector users | [Subject Selector results](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |
| Joined one list | 54% | Waitlisted students | [Waitlist participation](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |
| Joined two lists | 20% | Waitlisted students | [Waitlist participation](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |
| Received an enrollment offer | 67% | Waitlisted students | [Instructor offers](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |
| Entered through waitlists | 26% | CI-H/HW enrollments at add date | [Add date](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |
| Reported getting desired subject or subjects | 84% | Responding students | [Pilot survey](https://news.mit.edu/2014/enrollment-tools-support-communication-instruction-1217) |

The residual of 532 tool users is arithmetic only. Their class years are not specified. The 85% and 89% scheduling measures use different choice definitions. Neither percentage has a confirmed base of 2,184. We cannot infer a placement count or estimate which class year fared better.

## Bounds for students on one or more lists

Assume the three percentages about waitlisted students cover the same people and time window. Each student appears once in that denominator. Let A be the share on exactly one list, B on exactly two and C with at least one offer. No independence assumption is needed.

- At least three lists accounts for 1 − A − B. Giving every such person exactly three list entries minimizes the mean at 3 − 2A − B. These are list memberships across the reporting period. They need not be simultaneous.
- Offers to people on multiple lists have a lower bound of max(0, C − A). Even if everyone on a single list received an offer, any excess offers to distinct people must reach students on multiple lists. The upper bound is min(C, 1 − A).
- The rounding sensitivity permits half a percentage point on either side of each published value. The university did not specify a rounding convention. Without a common cohort, the three-way calculation does not apply.

| Among all waitlisted students | As printed | Half-point sensitivity |
| --- | ---: | ---: |
| Joined multiple lists | 46% | 45.5–46.5% |
| Joined at least three | 26% | 25–27% |
| Joined multiple lists and received an offer | 13–46% | 12–46.5% |
| Received no offer | 33% | 32.5–33.5% |
| Minimum mean list entries per student | 1.72 | 1.705 |

The nominal 26% for three or more lists coincides numerically with the 26% of add-date enrollments coming through waitlists. The two denominators differ. Neither percentage identifies an offer acceptance rate.

## How many people could these percentages represent?

With no upper limit on the group size, a valid table can be replicated any number of times. The percentages alone therefore imply no finite upper bound. Assuming nearest-point rounding, the first compatible group size is 46. This is a mathematical minimum under the assumptions above. The actual number is unknown.

The next table adds an **unverified containment assumption**. Every waitlisted student must be among the 2,184 reported tool users. For each denominator from 1 through 2,184, the code checks whether integer counts fit each percentage. It records the smallest and largest permitted counts for each column separately. Intermediate integers may be impossible.

| Percentage convention | Compatible denominators | Waitlisted students | Multiple lists with an offer | No offer |
| --- | ---: | ---: | ---: | ---: |
| Exact percentages | 21 | 100–2100 | 13–966 | 33–693 |
| Nearest point, ties either way | 2,110 | 46–2184 | 6–1015 | 15–731 |
| Truncated down | 2,114 | 53–2184 | 7–1004 | 17–720 |

At the smallest nearest-point denominator, 25 people on one list, nine on two and 31 offered produce the three published percentages after rounding. This arithmetic witness is one possible table. No synthetic records enter any campus assessment.

## Reproduce

The source check on 2026-12-27 used two university articles. The project distributes [ten numerical observations](observations.json), original analysis and paragraph fingerprints. The articles and photographs remain with their publishers. [MIT News terms](https://news.mit.edu/terms-of-use)

Run these offline from the repository root. With `--out <folder>` the first command also writes the bounds as JSON. Percentage intervals in JSON are in basis points, with 100 basis points per percentage point. Count intervals are in people. A missing bound is null.

```bash
python -B -m university.provenance.mit_pilot
python -B -m unittest university.provenance.mit_pilot.test_pilot
```

To check the original HTML, install `requirements-dev.txt` and append `--html faculty.html news.html` with the downloaded articles in that order, or use `--fetch` to request both public pages. The optional verification selects six paragraphs by fingerprint and checks values and units. Changed text requires a new source review.
