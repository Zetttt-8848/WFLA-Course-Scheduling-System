"""A public explanation based on aggregates and dated controls."""

from .review import load

RULES = "https://econ.berkeley.edu/courses/course-enrollment-policies"
REGISTRAR = "https://registrar.berkeley.edu/registration/enrollment/"
POLICY = "https://security.berkeley.edu/campus-online-activities-policy"


def markdown(r):
    d = load()
    lecture, discussion, status = r["lecture"], r["discussion"], d["status"]
    classes, components, tiers = d["lectures"], d["department"]["components"], d["at_least"]
    label = {"no_queue": "No queue", "queue_no_opening": "Queue without posted space",
             "queue_and_opening": "Queue with posted space"}
    pages = ", ".join(f"[page {i}]({url})" for i, url in enumerate(d["department"]["urls"], 1))
    lines = [
        "# Why open lecture seats can coexist with waiting lists", "",
        "**UC Berkeley Economics · Spring 2027 · Development observation only**", "",
        f"The {lecture['rows']} undergraduate lectures showed {lecture['open']} nominal open seats "
        f"and {lecture['waitlisted']} waitlist entries in total. "
        f"Of the open seats, {classes['no_queue']['open']} belonged to lectures without a queue. "
        "Keeping every existing enrollment and every request in its recorded lecture, at most "
        f"**{r['lecture_ceiling']} entries** could fit the posted lecture capacities. "
        "Eligible placements could be lower. The readings were taken at different times.", "",
        f"这次观察覆盖经济系本科课程清单中的全部 {lecture['rows']} 个讲授班。每个候补只在原讲授班考虑。"
        f"把每页登记人数与上限固定，按讲授可容纳的新增候补最多为 {r['lecture_ceiling']} 人次。"
        f"若另满足同一时点、每人只对应一个所选讨论班且不换班等条件，"
        f"在总数相符的 {status['equal_totals']} 组中联动核算，其余仍只看讲授，上限可降到 {r['mixed_ceiling']} 人次。"
        "课程标签不能确认学生专业、年级或学籍层次。这些数据只用于开发观察，不计入独立验收。", "",
        "## Scope and timing", "",
        f"The departmental listing ({pages}) contained {d['department']['all_rows']} rows across levels. "
        f"Of the {r['undergraduate_catalog_rows']} undergraduate rows, {components['Lecture']} were lectures, "
        f"{components['Discussion']} discussions, {components['Group Study']} group studies and "
        f"{components['Independent Study']} independent study. The last two types are counted only in the inventory. "
        "The listing describes courses. It does not identify each registrant’s major, year, degree level, "
        "primary requirements or alternative choices. Students in other majors may occupy these places.", "",
        f"Public page requests ran from {d['start_utc']} to {d['end_utc']}. The first pass ended "
        f"{d['initial']['end_utc']} with {d['initial']['lectures']} lecture pages and "
        f"{d['initial']['panels']} discussion panels. Later attempts filled gaps while keeping earlier readings. "
        f"The longest interval from starting a lecture request to finishing its panel was {d['max_pair_seconds']:,} "
        "seconds. A shared effective time was unavailable. Counts can change during registration.", "",
        "## Posted counts", "",
        "| Lectures | Classes | Published limits | Enrollments | Open seats | Waitlist entries |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, item in [*classes.items(), ("total", lecture)]:
        lines.append(f"| {label.get(name, 'All lectures')} | {item['rows']} | {item['limit']:,} | "
                     f"{item['enrolled']:,} | {item['open']:,} | {item['waitlisted']:,} |")
    lines += [
        "", f"Class Search linked {r['panels']} discussion panels. They showed {discussion['rows']} distinct "
        f"discussion numbers including every departmental discussion and "
        f"{d['discussions']['only_in_panel']['rows']} additional numbers. The panels showed "
        f"{discussion['enrolled']:,} enrollments and {discussion['waitlisted']} waitlist entries. "
        "Lecture and discussion counts can describe the same enrollment. One person can appear across "
        "lists or hold another seat. Summing the two components would double count.", "",
        f"Across {d['web_pages']} successful pages, {d['targeted_rechecks']} targeted discussion detail checks "
        "matched the earlier panel figures. The checks cover all extra listings and discussions with a queue "
        "under lectures showing openings, as well as any arithmetic or negative-opening exceptions. "
        "They use the same university system. No lecture supplied a numerical reserved-open-seat field. "
        "The quantity and timing of reserved inventory therefore remain unknown.", "",
        "## What the conditional limits mean", "",
        "1. For each lecture, the upper bound on immediate additions is the smaller of its queue and its "
        "nonnegative remaining capacity. This fixes registered students, posted capacities and the lecture "
        "chosen by each waiting entry. It assumes no withdrawals, switches or later releases. "
        f"At least {r['lecture_min_remaining']} entries remain under this arithmetic.",
        f"2. The [department’s policy]({RULES}) requires both a lecture and the chosen discussion when linked. "
        f"For {status['equal_totals']} lectures, the discussion totals separately match lecture registration "
        "and queue totals. Equal totals cannot establish the same identities. If each lecture waitlist entry "
        "belongs to exactly one associated discussion, nobody changes discussion and all posted counts hold "
        "simultaneously, the additional limit is the sum of the discussion-specific minima. Take the smaller "
        "of that sum and the original lecture ceiling.",
        f"3. A panel differed in its queue total. Another {status['no_panel']} lectures lacked a panel link. "
        "The calculation keeps their lecture ceilings. A missing link gives no evidence about an actual "
        "discussion requirement. No spare place is moved between courses.", "",
        "The table counts lectures whose ceiling reaches at least the indicated number of additions. "
        "Adding the threshold frequencies counts each lecture once for each attainable unit of its "
        "arithmetic ceiling. All three columns use the same thresholds.", "",
        "| Threshold | All lectures | Matching subset before linkage | Same subset after linkage |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for i, count in enumerate(tiers["all_lecture"]):
        before, after = tiers["matched_lecture"], tiers["matched_lecture_and_discussion"]
        lines.append(f"| {i + 1} | {count} | {before[i] if i < len(before) else 0} | "
                     f"{after[i] if i < len(after) else 0} |")
    lines += [
        f"| **Sum** | **{r['lecture_ceiling']}** | **{r['matched_lecture_ceiling']}** | "
        f"**{r['matched_linked_ceiling']}** |", "",
        f"The second limit removes {r['reduction']} potential additions in the matched subset. "
        f"Retaining the other lectures’ upper bound of {r['other_lecture_ceiling']} gives at most "
        f"{r['mixed_ceiling']} additions and at least {r['mixed_min_remaining']} entries remaining under the "
        "stated assumptions. These are bounds on entries in a fixed observation. No student-level outcome "
        f"is predicted. The [registrar]({REGISTRAR}) and department describe additional restrictions, "
        "including enrollment phases and unit limits. Students may change lists and lose their position.", "",
        "**No formal result.** The study lacks linked requests, individual eligibility, "
        "verified reserved seats and aligned timestamps. Neither campus nor department success rates are "
        "computed. This Spring 2027 observation is excluded from independent evaluation.", "",
        "## Provenance and replay", "",
        "The [aggregate file](aggregate.json) includes page links, collection times, counts and threshold "
        "frequencies, plus fingerprints of the initial and expanded observations. "
        "The class number was the matching key within school and term. Posted limits, enrolled seats, "
        "open seats and waitlisted entries were reconciled separately. Class identifiers, individual course "
        "rows, HTML and personal records are outside this release. No redistribution license for the source "
        f"listings was confirmed. [University online activities policy]({POLICY})", "",
        "\x60\x60\x60bash",
        "python -B -m university.provenance.berkeley_linkage",
        "python -B -m unittest university.provenance.berkeley_linkage.test_review",
        "\x60\x60\x60", "",
        "The offline replay checks the grouped totals, time controls and threshold arithmetic. "
        "Use \x60--out <folder>\x60 for a JSON summary. A separate \x60--snapshot <file>\x60 check independently reduces "
        "the exact original local observation and compares it with the release. That file is withheld, "
        "so the public replay cannot repeat the row-level check. Live pages may now differ.", "",
    ]
    return "\n".join(lines)
