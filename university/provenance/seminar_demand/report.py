"""Publish capacity, observed refusals, counterfactual models and assignment rules distinctly."""


def markdown(x):
    items = x["sources"]["cases"]
    p, h, n, s, c = (items[k]["sources"] for k in ("princeton.edu", "harvard.edu", "northwestern.edu",
                                                    "stanford.edu", "cmu.edu"))
    demand = x["demand"]
    paper = x["literature_check"]
    exact = paper["reports"]["exact"]
    alt = paper["reports"]["approximate"]
    rows = []
    for k, r in enumerate(x["illustrative_closures"]["rows"][:5]):
        rows.append(f"| {k} | {r['possible_subsets']:,} | {r['remaining_seats']} | "
                    f"{r['min_displaced']}–{r['max_displaced']} | {r['unavoidable_seat_deficit']} |")
    table = "\n".join(rows)
    return f"""# Five campuses · What happened to the applications?

普林斯顿一门新生研讨课明确报告 83 人未获该课席位。哈佛和西北大学只公布申请或报名与席位数的差额，不能据此推断有多少人最后没有选上课。斯坦福的一项写作要求允许两种申请路径。卡内基梅隆的课程项目展示了历史志愿的算法分配结果，其中一组汇总不能对齐。五校材料分别核算，均不构成全校验收。

## First-year demand at three institutions

| Offering | Reported interest | Listed places | Difference | Explicitly turned away from this offering |
| --- | ---: | ---: | ---: | ---: |
| [Princeton FRS 138, spring 2016]({p['department']}) | 98 first choices | 15 | {demand['princeton.edu']['excess_over_listed_capacity']} | 83 |
| [Harvard economics seminar, fall 2010]({h['gazette']}) | 200 applications | 16 | {demand['harvard.edu']['excess_over_listed_capacity']} | unknown |
| [Northwestern MatSci 195, fall 2024]({n['engineering']}) | 50 students signed up | 25 | {demand['northwestern.edu']['excess_over_listed_capacity']} | unknown |

**Princeton.** The November 2015 entry concerns spring 2016 first choices. The program reports that 98 exceeded one fifth of all applications. If that comparison uses the same application unit throughout, the integer total can be at most {demand['princeton.edu']['conditional_all_applications_upper']}. The exact denominator and unique applicants across seminars remain unknown. A [report from one session]({p['visit']}) counts 15 first-years and five teams of three. It corroborates the advertised group size but says nothing about subsequent enrollment of the other 83. The [12-week course]({p['course']}) used off-campus kitchen instruction, a constraint missing from a conventional classroom count.

**Harvard.** The university explicitly encouraged multiple applications. We do not join those applications to its separate previous-year program totals. The arithmetic gap refers to one offering.

**Northwestern.** The engineering school's December 2024 account describes first-year signups. It gives neither a final admission tally nor linked choices. A replacement, later offer or cancellation can change the number of people left without seats.

## Stanford · Two application routes, one requirement

The [writing office]({s['writing']}) requires seven distinct section selections. Two times of the same course count separately. [Writing 2 equivalence]({s['faq']}) and the [IntroSem instructions]({s['seminars']}) explain how a qualifying seminar relates to a same-quarter PWR2 request.

| IntroSem decision | Same-quarter writing path | Requirements |
| --- | --- | ---: |
| Admitted | IntroSem replaces the PWR2 list | 1 |
| Waitlisted | PWR2 choices remain in use | 1 |
| Declined by program | PWR2 choices remain in use | 1 |

The source also describes about one third of **seminars** as oversubscribed. That figure provides no student denominator or specific term. The code checks three hypothetical routing cases. It never treats all eight potential choices as simultaneous seat needs. An earlier-quarter pre-enrollment has a separate cancellation rule outside this example.

## Carnegie Mellon · A published denominator discrepancy

A [Fall 2014 operations research project]({c['project']}#page=4), also listed in the [course archive]({c['index']}), describes 308 incoming Dietrich students in 2013, 22 seminars, and a cap of 16. On page 2 the preference form allows a first choice and three tied second choices. We cannot verify that these were initial submissions. Nineteen reportedly gave no preference. We retain them in the cohort.

The following calculations check the authors' model outputs on PDF pages 4–5. The input is a historical cohort. The reported assignments have no verified implementation.

| Reported algorithm | First | Second tier | Top two tiers | Divided by 308 | Divided by 289 reporting preferences |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact | 207 | 82 | {exact['top_two_tiers']} | {exact['whole_cohort_pct']}% | {exact['specified_preferences_pct']}% |
| Approximate | 151 | 132 | {alt['top_two_tiers']} | {alt['whole_cohort_pct']}% | {alt['specified_preferences_pct']}% |

* For the approximate method, the published 91.9% matches all 308. The text refers to respondents with preferences, for whom the printed numerator gives 97.9%. Adding five later choices and 19 without preferences gives {alt['rank_total']}. One placement remains unaccounted for in that grouping.
* The same method's occupancy description covers {alt['seminar_total']} seminars totaling {alt['occupancy_sum']} seats used. There is a difference of one seminar and {alt['occupancy_residual']} people. An omitted seminar of size 12 would balance that total. Its existence is unverified. We leave both discrepancies open.
* Only the exact method's printed distribution reconciles on both dimensions. The findings check the stated counts. They do not establish optimality or validate the reported costs.

### Hypothetical seminar cancellations

Consider the exact method's occupancy histogram with 18 groups at 16, one at 15, one at five and two empty. Keep all 308 students and fixed 16-seat limits. Count all seminar subsets of each size, including empty seminars. This is an arithmetic stress case. No actual closure was documented.

| Seminars removed | Subsets | Remaining seats | Possible displaced count | Minimum seat deficit |
| ---: | ---: | ---: | ---: | ---: |
{table}

For a loss of k seminars, summing the k smallest and k largest occupancies gives the sharp range endpoints. The unconditional deficit is the positive part of 308 minus remaining seats. With three losses, at least four students cannot be accommodated even with interchangeable seats. Smaller losses can still fail with restricted choices. The calculation supplies neither actual moves nor a recovery rate.

## Reproduction and boundaries

~~~text
python -m university.provenance.seminar_demand --out output/dec27/provenance/seminar_demand
python -m unittest university.provenance.seminar_demand.test_review
~~~

The offline check accepts the frozen public aggregates in facts.json and recomputes each denominator. Review date was December 27, 2026 UTC. University pages were read directly and the project report was reviewed through indexed PDF text. A direct network policy check timed out. We used only the report's summary counts for calculations. Its appendix uses a student identifier heading and the scope of anonymous reuse was unclear. We excluded individual records, identifiers, rankings and assignment links from this package.

No cross-school total, school-wide feasibility rate or student recovery metric is derived. Each person’s full original course requests, approved alternatives, simultaneous availability, final allocation and changes remain unresolved.
"""
