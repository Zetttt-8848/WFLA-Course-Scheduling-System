"""Rebuild a source-linked, aggregate comparison with the frozen Fall 2026 CS archive."""

from .review import build, load


def markdown(report=None):
    x = build() if report is None else report
    data, cs, rules, profile = load()
    refs = data["sources"]
    header = [
        "# Brown University · Providence · Fall 2026",
        "",
        "十间教室的关闭影响了 2026 春季排课。学校报告原时段全部保留，同时对许多课程临时限额。"
        "秋季继续停用这十间教室属于校方当时的计划。"
        "复核计算机系 42 个本科或本研混合班次，原模板匹配 31 个，完整时段表匹配 40 个。"
        "匹配仅表示每周上课时段相同。学生需求、个人排课结果及恢复人数均未知。",
        "",
        f"Reviewed {x['checked']} against the {x['archived']} CS archive. Development evidence only. "
        "This comparison preserves every row and excludes this material from independent validation. "
        "No private schedule, faculty role or live booking was accessed.",
        "",
        "## Which rooms were affected?",
        "",
        "The December 23 and January 16 notices identify two Barus & Holley lecture halls individually "
        "and eight classrooms in the inclusive interval 155–165. The Physics directory lists eight rooms "
        "in that interval. Their identities below are inferred from that intersection. No room number "
        "was filled in just because it fell within the interval.",
        "",
        "| Evidence | Room identifiers |",
        "| --- | --- |",
        "| Individually named | " + ", ".join(x["planned_rooms"]["named"]) + " |",
        "| Directory matches | " + ", ".join(x["planned_rooms"]["inferred"]) + " |",
        "",
        "Spring 2026 closure is documented. The February 12 retrospective reports every affected class "
        "relocated at its prior time, with many newly capped. It gives neither the number of classes nor "
        "a student denominator. Continued closure in Fall 2026 and Spring 2027 was a plan. The local "
        "screen withholds these ten candidates pending updated clearance. Any room outside these notices "
        "still requires evidence of availability. No newly converted space was added.",
        "",
        "## Replaying the archived week",
        "",
        "A weekly position is one weekday appearance of a course registration number (CRN). "
        "Weekly counts do not include date exceptions, labs or one-off meetings. The row labels use "
        "course number bands, leaving undergraduate shares of mixed classes unknown.",
        "",
        "| Scope | CRNs | Weekly positions |",
        "| --- | ---: | ---: |",
    ]
    for label, counts in (("Archived classes", x["archive"]),
                          ("0001–0999", x["by_level"]["undergraduate"]),
                          ("1000–1999 mixed", x["by_level"]["mixed"]),
                          ("Graduate only, excluded", x["by_level"]["graduate"]),
                          ("Analysis scope", x["in_scope"]),
                          ("Exact match to original A–K templates", x["original_grid"]),
                          ("Exact match to expanded grid", x["expanded_grid"]),
                          ("Of those, standard", x["by_type"]["standard"]),
                          ("Of those, seminar", x["by_type"]["seminar"]),
                          ("Off grid, retained for review", x["by_type"]["off_grid"])):
        header.append(f"| {label} | {counts['crns']} | {counts['weekly_positions']} |")
    header += [
        "",
        "The February revision and meeting grid effective Fall 2026 add context beyond the original "
        "11 templates. The registrar lists 14 standard blocks (A–L, T, U) and 5 seminars (M–Q). "
        "The separately drawn AB alternative contributes one token in a usage count. "
        f"Observed distinct labels total {x['distinct']['standard']} standard and "
        f"{x['distinct']['seminar']} seminar. The department must use 12 and 3 respectively "
        "before reusing each type in the standard process. A final subset cannot verify proposal "
        "order. Language instruction has its own exceptions, outside this screen.",
        "",
        "Six Fall 2026 details were separately checked against course pages. Times are local. "
        "T means Tuesday and R means Thursday in a weekday string. Overlap means any shared "
        "minute on a common weekday, independent of enrollment, room and instructor.",
        "",
        "| Course | CRN | Days and hours | Block | Published limit | Other overlapping patterns |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for name, r in x["crosschecks"].items():
        d, s, e = r["pattern"]
        header.append(f"| [{name}]({refs[r['source']]['url']}) | {r['crn']} | {d} {s}–{e} "
                      f"| {r['block'].replace('_', ' ')} | {r['max_seats'] or 'unknown'} "
                      f"| {', '.join(r['overlapping_patterns']) or 'none'} |")
    u = x["u_dates"]
    header += [
        "",
        "## Applying the rules",
        "",
        "- T and U use a projected target of at least 40 in the standard block rule. The U introduction "
        "and provost guidance refer to more than 40. A U target of exactly 40 requires clarification. "
        "A lower target requires exception review. The registrar uses three years of post-shopping "
        "enrollment with adjustments for existing courses and departmental estimates for new courses. "
        "A posted limit or a Full flag cannot establish that target. "
        f"{x['labels_missing_limit']} in-scope CRNs have no limit field in the archive. CS explicitly "
        "describes lower pre-registration caps to accommodate incoming students.",
        "- P and U carry a nonvoting faculty label. The U text recommends nonvoting faculty. "
        "Keep the label for review. The published v21 faculty rule separately protects voting members "
        "from required attendance conflicts with regular faculty meetings. A documented conflict blocks "
        "a proposal in this screen. No instructor's voting status was inferred. Verify current rules "
        "and actual dates before operational use.",
        f"- U has {len(u['before_optional_reading'])} potential Tuesdays and Thursdays before the "
        f"optional reading period and {len(u['full_calendar'])} through December 11 if classes continue. "
        "The nominal first Tuesdays in October, November and December are "
        + ", ".join(u["nominal_first_tuesdays"]) + ". November 3 is already a calendar exclusion. "
        "Actual meeting dates can shift or be canceled. No replacement date or conflict was assumed.",
        "- Off-grid and timing exception proposals require departmentally controlled space, a verified "
        "approved limit within physical capacity and enforcement of that limit. A university-controlled "
        "room fails this route. Registration overrides do not increase the seating capacity of a room. "
        "No record here establishes exception approval, verified room control or a live reservation.",
        "",
        "## Room evidence linked to classes",
        "",
        "| Course | Room | Listed capacity | Published limit | Difference |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for name, r in x["room_comparisons"].items():
        header.append(f"| {name} | {r['room']} | {r['capacity']} | {r['posted']} "
                      f"| {r['capacity_minus_posted']} |")
    header += [
        "",
        f"Only {len(x['room_comparisons'])} class-to-room links were checked. "
        f"{x['known_matches']} match the planned closure and {x['room_missing']} classes have no "
        "verified room link in this review. Differences are arithmetic only. Open seats and affected "
        "people remain unknown. The directory's spring restriction for CIT 368 gives no fall availability.",
        "",
        "CSCI1250 also requires an application and first-class attendance. Its posted November "
        "conference adds 30 minutes outside the weekly clock with no verified appointment here. "
        "The archived CSCI0111-E rules retain selection and a separate lab. A pattern match alone "
        "says nothing about individual access.",
        "",
        "## Sources and replay",
        "",
    ]
    for key in ("brownrooms2", "brownrooms", "bhphysics", "brownspring", "ov0", "brownrule",
                "browngrid", "bhvote", "faculty", "reg", "cs1250site", "c1250i", "citrooms"):
        header.append(f"- [{refs[key]['locator']}]({refs[key]['url']})")
    header += [
        f"- [Archived CS grid source]({cs['source']}) and [numbering guide]({rules['level_source']})",
        f"- [CSCI0111-E syllabus]({rules['courses']['CSCI0111-E']['source']}) and "
        f"[calendar]({profile['sources']['s1']['url']}) from the previous archive",
        "",
        "The offline check reads [three pinned prior policy inputs](../../policies/) including only "
        "the Brown entry from the shared profiles file. [Evidence](evidence.json) contains dates, "
        "source locators, selected checks and normalized digests. No web session is needed.",
        "",
        "~~~sh",
        "python -B -S -m university.provenance.brown_blocks --out output/dec27/provenance/brown_blocks",
        "python -B -S -m unittest university.provenance.brown_blocks.test_review",
        "~~~",
        "",
    ]
    return "\n".join(header)
