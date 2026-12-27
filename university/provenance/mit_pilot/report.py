"""Render observations and conditional bounds without linking people across cohorts."""

from .bounds import MODES, load

DESCRIPTIONS = {"exact": "Exact percentages", "nearest": "Nearest point, ties either way",
                "truncate": "Truncated down"}


def span(values, scale=1):
    lo, hi = values
    if lo == hi:
        return f"{lo / scale:g}"
    return f"{lo / scale:g}–{hi / scale:g}"


def markdown(results):
    data = load()
    sources = data["sources"]
    news, faculty = sources["news"], sources["faculty"]
    notes = data["observations"]
    n, rest = results["distinct_pilot_users"], results["other_or_unspecified_year"]
    pct = {k: v["value"] for k, v in notes.items() if v["unit"] == "percent"}
    nom, band = results["nominal"], results["nearest_envelope"]
    modes = results["if_all_waitlisted_used_pilot"]
    ranges = modes["nearest"]["ranges"]
    parts = [
        "# Who received an offer in MIT’s communication course pilot?", "",
        f"In fall 2014, MIT reported that {pct['offer']}% of waitlisted students received an offer. "
        f"Only {pct['one']}% of waitlisted students joined a single list. "
        f"If both percentages refer to the same group and are exact, {span(nom['multiple_with_offer'], 100)}% "
        "of all waitlisted students joined multiple lists and received at least one offer. "
        f"[MIT News]({news['url']})", "",
        "**This measures one stage of a historical pilot.** A student could decline an offer, hold an alternate "
        "seat or still lack another required class. The number of students with a complete feasible schedule "
        "and the 95% campus result remain unknown.", "",
        f"麻省理工学院 2014 年秋季试点有 {n:,} 名工具用户。校方没有公布其中多少人加入候补，也未给出每人完整的课程需求。"
        "下表分别列出工具用户、志愿填报者、候补学生、登记人次和问卷答复者。"
        "只有在候补统计对应同一组学生且百分比四舍五入到整数时，"
        f"才可推得其中约 {span(band['multiple_with_offer'], 100)}% 同时符合加入多份候补名单和收到邀请两个条件。"
        "这一范围不能用作全校排课可行率。", "",
        "## Published observations", "",
        f"[{faculty['reference']}]({faculty['url']}) describes the undergraduate CI-H pilot, "
        "including the writing-focused CI-HW subset. "
        f"The [same article on PDF page 16]({faculty['mirror']}) confirms the three headcounts and the "
        "first-or-second-choice percentage. These two formats refer to one publication. "
        f"[{news['reference']}]({news['url']}) reports separate outcomes.", "",
        "| Observation | Value | Population or unit | Source location |",
        "| --- | ---: | --- | --- |",
    ]
    for row in notes.values():
        unit = "%" if row["unit"] == "percent" else ""
        link = sources[row["source"]]["url"]
        parts.append(f"| {row['measurement']} | {row['value']:,}{unit} | {row['base']} | "
                     f"[{row['location']}]({link}) |")
    parts += [
        "", f"The residual of {rest:,} tool users is arithmetic only. Their class years are not specified. "
        f"The {pct['first_two']}% and {pct['placed']}% scheduling measures use different choice definitions. "
        f"Neither percentage has a confirmed base of {n:,}. We cannot infer a placement count or estimate "
        "which class year fared better.", "",
        "## Bounds for students on one or more lists", "",
        "Assume the three percentages about waitlisted students cover the same people and time window. "
        "Each student appears once in that denominator. Let A be the share on exactly one list, B on exactly "
        "two and C with at least one offer. No independence assumption is needed.", "",
        "- At least three lists accounts for 1 − A − B. Giving every such person exactly three list entries "
        "minimizes the mean at 3 − 2A − B. These are list memberships across the reporting period. "
        "They need not be simultaneous.",
        "- Offers to people on multiple lists have a lower bound of max(0, C − A). "
        "Even if everyone on a single list received an offer, any excess offers to distinct people "
        "must reach students on multiple lists. The upper bound is min(C, 1 − A).",
        "- The rounding sensitivity permits half a percentage point on either side of each published value. "
        "The university did not specify a rounding convention. Without a common cohort, the three-way "
        "calculation does not apply.", "",
        "| Among all waitlisted students | As printed | Half-point sensitivity |",
        "| --- | ---: | ---: |",
    ]
    for k, label in [("multiple_lists", "Joined multiple lists"), ("three_or_more", "Joined at least three"),
                     ("multiple_with_offer", "Joined multiple lists and received an offer"),
                     ("no_offer", "Received no offer")]:
        parts.append(f"| {label} | {span(nom[k], 100)}% | {span(band[k], 100)}% |")
    parts += [
        f"| Minimum mean list entries per student | {nom['min_memberships_per_10000'] / 10000:g} | "
        f"{band['min_memberships_per_10000'] / 10000:g} |", "",
        f"The nominal {span(nom['three_or_more'], 100)}% for three or more lists coincides numerically with the "
        f"{pct['at_add']}% of add-date enrollments coming through waitlists. The two denominators differ. "
        "Neither percentage identifies an offer acceptance rate.", "",
        "## How many people could these percentages represent?", "",
        "With no upper limit on the group size, a valid table can be replicated any number of times. "
        "The percentages alone therefore imply no finite upper bound. Assuming nearest-point rounding, "
        f"the first compatible group size is {ranges['waiting'][0]}. This is a mathematical minimum under "
        "the assumptions above. The actual number is unknown.", "",
        f"The next table adds an **unverified containment assumption**. Every waitlisted student must be "
        f"among the {n:,} reported tool users. For each denominator from 1 through {n:,}, the code checks "
        "whether integer counts fit each percentage. It records the smallest and largest permitted "
        "counts for each column separately. Intermediate integers may be impossible.", "",
        "| Percentage convention | Compatible denominators | Waitlisted students | Multiple lists with an offer | No offer |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for mode in MODES:
        m = modes[mode]
        r = m["ranges"]
        parts.append(f"| {DESCRIPTIONS[mode]} | {m['compatible_denominators']:,} | {span(r['waiting'])} | "
                     f"{span(r['multiple_with_offer'])} | {span(r['no_offer'])} |")
    parts += [
        "", "At the smallest nearest-point denominator, 25 people on one list, nine on two and 31 offered "
        "produce the three published percentages after rounding. This arithmetic witness is one possible "
        "table. No synthetic records enter any campus assessment.", "",
        "## Reproduce", "",
        f"The source check on {results['checked']} used two university articles. The project distributes "
        "[ten numerical observations](observations.json), original analysis and paragraph fingerprints. "
        f"The articles and photographs remain with their publishers. [MIT News terms]({news['reuse']})", "",
        "Run these offline from the repository root. With \x60--out <folder>\x60 the first command also writes "
        "the bounds as JSON. Percentage intervals in JSON are in basis points, with 100 basis points per "
        "percentage point. Count intervals are in people. A missing bound is null.", "",
        "\x60\x60\x60bash",
        "python -B -m university.provenance.mit_pilot",
        "python -B -m unittest university.provenance.mit_pilot.test_pilot",
        "\x60\x60\x60", "",
        "To check the original HTML, install \x60requirements-dev.txt\x60 and append "
        "\x60--html faculty.html news.html\x60 with the downloaded articles in that order, or use \x60--fetch\x60 "
        "to request both public pages. The optional verification selects six paragraphs by fingerprint "
        "and checks values and units. Changed text requires a new source review.", "",
    ]
    return "\n".join(parts)
