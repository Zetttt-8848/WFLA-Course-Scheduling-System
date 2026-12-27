"""A public, regenerable guide to the scope of the calendar comparison."""

from ..atlanta_oscar.public import url


def markdown(x):
    e, cases, pairs = x["evidence"], x["examples"], x["pair_counts"]
    m, c, coverage = e["matrix"], e["calendar"], e["coverage"]
    old, new = (c["source_versions"][version] for version in ("april", "september"))
    programs = e["syllabi"]["documents"]
    trial = cases["summary"]
    reported = cases["first_without_two_language_flags"]["outcomes"][-1]
    before, after = reported["before"], reported["after"]
    rows = [
        "# Georgia Tech · Final exam calendars and conflict routing",
        "",
        f"佐治亚理工 2026 秋季期末矩阵中，4 月版将周二、周四 11:00–12:15 的课映到两个期末时段。"
        f"注册处当前链接的 9 月版只保留 12 月 15 日 11:20–14:10。逐条核对 {coverage['total']} 个数学班号，"
        f"其中 {coverage['candidate_crns']} 个能对应到候选考试时段。另有 "
        f"{pairs['same_slot_first_meetings_disjoint']} 对不同课程的首个上课时段不重叠，但候选期末时段相同。"
        "这些是潜在时间冲突，不能据此计算受影响学生人数。后文的重排使用假设组合和假设许可。",
        "",
        "## Observed calendar",
        "",
        f"The [registrar index]({c['official_index']}) linked the [September file]({new['url']}) on "
        f"December 27, 2026. The [earlier file]({old['url']}) has an April Last-Modified header. "
        "These headers establish a comparison order only. Both files have one page. "
        "All times use Atlanta local time. R denotes Thursday.",
        "",
        "| File | Rows for ordinary classes | Distinct meeting patterns | Ambiguous patterns |",
        "|---|---:|---:|---:|",
        f"| April 27 | {m['earlier_rows']} | {m['earlier_keys']} | {len(m['ambiguous_earlier'])} |",
        f"| September 29 | {m['current_rows']} | {m['current_keys']} | {len(m['ambiguous_current'])} |",
        "",
        f"All {m['current_keys']} current day/start/end patterns map to a single period each, spanning "
        f"{m['current_slots']} regular exam periods. The April sheet listed TR 11:00–12:15 both on December 17 "
        "at 08:00 and December 15 at 11:20. The later sheet retains only December 15 at 11:20. "
        f"This resolves one matrix ambiguity for [MATH 3012 D, 80363]({url('3012')}) and "
        f"[MATH 2552 E, 86571]({url('2552')}). The other regular rows, common entries, reading and conflict "
        "periods agree across the two files. No independent holdout is claimed.",
        "",
        "| Common course assignments | Scheduled final, 2026 |",
        "|---|---|",
    ]
    for code, slot in sorted(c["common"].items()):
        label = code + (" (online)" if code == "ECE 3710" else "")
        rows.append(f"| {label} | {slot} |")
    rows += [
        "",
        f"The campus lists [December 9 as a reading period]({c['reading_day']}) and "
        f"[December 10–17 for final exams]({c['exam_weeks']}). "
        "The matrix protects December 10 at 08:00 and 11:20 and December 15 at 08:00 for reading. "
        "It names December 18, 08:00–10:50 and 11:20–14:10 as conflict periods. "
        "The calendar alone gives no room, staffing, eligibility, capacity or approval for those periods.",
        "",
        "## Mathematics comparison",
        "",
        "Each public course registration number (CRN) appears once. Positive-credit Atlanta components "
        "receive the course-wide common exam when listed. A direct section syllabus can confirm a date "
        "independently. The remaining automatic candidates require the lecture field, at least two credits "
        "and a unique exact match to a standard pattern. Other cases remain visible for review. "
        "The [registration evidence](../atlanta_oscar/README.md) shows why a schedule-type field can "
        "differ from the instructional role.",
        "",
        "| Disjoint category | CRNs |",
        "|---|---:|",
    ]
    names = {
        "common_candidate": "Course has a published common final",
        "regular_candidate": "Unique regular pattern",
        "section_syllabus_aligned": "MATH 2550 A syllabus and grid agree",
        "no_separate_credit": "Zero-credit component, no independent exam inferred",
        "manual_low_credit": "Small credit value, direct scheduling review",
        "other_campus_or_video": "Outside the Atlanta check",
        "review_schedule_type": "Unresolved lecture or studio interpretation",
    }
    for key, value in coverage["statuses"].items():
        rows.append(f"| {names[key]} | {value} |")
    rows += [
        f"| **All reviewed CRNs** | **{coverage['total']}** |",
        "",
        f"Candidate coverage changes from {e['earlier']['candidate_crns']} to {coverage['candidate_crns']} "
        f"CRNs across {coverage['course_numbers']} course numbers. These candidates occupy "
        f"{len(coverage['candidate_slots'])} distinct windows on {coverage['distinct_days']} days. "
        f"{coverage['candidate_grad_phrases']} have graduate-only language. The comparison retains them "
        "for source accounting. General catalog labels cannot establish undergraduate admission or whether "
        "an exam will be held.",
        "",
        f"The calendar check enumerated all {pairs['all_candidate_pairs']:,} unordered candidate CRN pairs. "
        f"{pairs['same_course']:,} belong to the same course number. Of the remaining "
        f"{pairs['different_course']:,}, {pairs['same_day']:,} share a final date and "
        f"{pairs['same_slot']:,} share an entire exam period. Of those simultaneous pairs, "
        f"{pairs['same_slot_first_meetings_overlap']} already overlap at the first printed class meeting and "
        f"{pairs['same_slot_first_meetings_disjoint']} have disjoint first meetings. "
        "This calculation ignores actual co-enrollment, section links, prerequisites and later class rows. "
        "It measures a calendar risk only. No count here is a student denominator.",
        "",
        "## Assessment load",
        "",
        "Course-specific syllabi distinguish active assessment time from the block set aside. "
        "The minutes below are scheduled durations per course over the term. A dash means that the checked "
        "page does not independently supply the test duration. No estimates of preparation time or subjective "
        "difficulty are added.",
        "",
        "| Syllabus and page | Scope | Midterms | Published window | Window min in total | Test min in total |",
        "|---|---|---:|---|---:|---:|",
    ]
    scope = {"1551": "M", "1552": "Course document", "1553": "Course document",
             "1554": "Listed section group", "2550": "A, during class"}
    for course, r in e["dates"]["courses"].items():
        p = programs[course]["pages"][-1]
        uri = programs[course]["source"]["url"]
        rows.append(f"| [MATH {course}, p. {p}]({uri}#page={p}) | {scope[course]} | {r['count']} | "
                    f"{r['window']} | {r['total_window_minutes']} | {r['total_assessment_minutes'] or '—'} |")
    rows += [
        "",
        "The 1552 tests occupy 60 minutes inside each 75-minute block. The remaining 15 minutes do not become "
        "available class time. MATH 1553 and MATH 2550 A both publish September 23, October 21 and November 18. "
        "The former uses a Wednesday evening block, the latter the ordinary morning class interval. "
        "The coincidence of dates is verified. Individual exposure and assessment-room allocation are unknown. "
        "The three other syllabi establish counts and windows without a verified list of assessment dates here.",
        "",
        "## Hypothetical resolution checks",
        "",
        f"The [registrar rules]({c['policy']}) limit students to two finals per day. When three occur "
        "in distinct periods, the middle one is rescheduled. Common exam conflicts go to the department "
        "running the common exam. A nonstandard period yields to a regular one. For two nonstandard exams, "
        "the lower course number is moved. For two regular exams the lower-number option is conditional on "
        "the published conflict circumstances and available arrangements. The examples route responsibility "
        "and preserve the duration. A routed exam has no automatic permission to move.",
        "",
        "The [design](design.json) enumerates all three-period subsets of occupied windows per day. "
        "It uses the earliest distinct-course CRN combination in sorted order for each subset, including "
        "cases where the printed eligibility rules would need review. These constructed combinations do "
        "not represent real students. Permissions, staffed rooms and available seats are all unverified.",
        "",
        f"- There are {trial['three_period_combinations']} three-period cases across "
        f"{len(trial['represented_dates'])} days. {trial['flagged_examples']} contain an explicit "
        "graduate-related language flag. With no alternatives supplied, every case stays unresolved.",
        "- Separate scenarios assume the first conflict slot, the second or both have been approved for "
        "the routed exam. With both supplied, one move suffices in each isolated case. The examples share "
        "no capacity ledger and cannot run concurrently on this evidence.",
        f"- The first sorted example uses 84584, 87809 and 80367 on December 11. The middle CRN redirects "
        "undergraduates elsewhere. A separate sensitivity example uses 87810 in its place. That change "
        "does not prove eligibility. With both conflict periods hypothetically approved for 87810, the "
        f"earlier alternative reduces peak daily scheduled exam minutes from {before['max_minutes_one_day']} "
        f"to {after['max_minutes_one_day']}. Total scheduled minutes stay {after['scheduled_minutes']}.",
        "- The common versus regular example routes 84144 to the common department. Two common finals at "
        "the same time remain a priority question. No lower-number assumption is applied to that tie.",
        "",
        "The [routing implementation](policy.py) exhausts only supplied alternatives within its small-case "
        "limit. It minimizes moved exams, then summed absolute shifts in start minutes and finally uses a "
        "stable label order. Unknown permissions, unknown priorities and search limits remain distinct. "
        "The policy also requires procedures for nonstandard periods, prior authorization and timely "
        "notification. No approvals, historical recovery, service levels or student success rates are asserted.",
        "",
        "## Reproduction",
        "",
        "The [calendar facts](dates.json) contain normalized periods, source hashes and the earlier delta. "
        "[Syllabus observations](syllabi.json) include direct links, pages, timestamps and document digests. "
        "No original PDFs, personal records or personnel details are redistributed. The public file checks "
        "do not grant a license to republish the source documents.",
        "",
        "```sh",
        "python -m unittest university.provenance.atlanta_exams.test_review",
        "python -m university.provenance.atlanta_exams --out output/dec27/provenance/gt_exams",
        "python -m university.provenance.atlanta_exams.fetch",
        "```",
        "",
        "The first two commands are offline and use the standard library. The optional third uses "
        "PyMuPDF 1.28.2, checks access rules and compares seven original PDF digests. It re-reads matrix cell "
        "coordinates and verifies selected syllabus page markers. The course notes were reviewed manually. "
        "Keep earlier versions if the registrar updates the files again.",
        "",
    ]
    return "\n".join(rows)
