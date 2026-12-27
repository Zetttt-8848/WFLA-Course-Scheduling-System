"""Present historical clocks and current catalog checks without inferring course identities."""

from .review import build, load


def markdown(result=None):
    x = build() if result is None else result
    a = x["observations"]["2019-fall"]
    b = x["observations"]["2026-fall"]
    s = load()["sources"]
    lines = [
        "# Cornell · Ithaca · What the public clocks can establish",
        "",
        "2019 秋与 2026 秋均按校方公开排课记录核对。表中只保留主校区、地点为 Ithaca、"
        "学籍类别为 UG 的课程记录。2018 年政策的时间与星期只能作历史参考。"
        "它规定分阶段实施，本轮无法核实 2019–20 年目录全文。匿名选课数据与公开课表没有可靠公共连接键，"
        "二者严格分开。时间符合、时间偏离或缺少时段，都不能推出选课成败。",
        "",
        f"Reviewed {x['checked']}. The FA19 API returned {x['historical_subjects']} advertised subject "
        "codes. The Fall 2026 comparison reads the prior frozen extraction. The analyses use the "
        "published career, campus and location codes UG, MAIN and ITH. Other locations and courses "
        "carrying other career codes may also serve undergraduates. Counts describe the printed "
        "roster. A section with no listed meeting still contributes a placeholder record.",
        "",
        "**Separate sources** · The [anonymized enrollment study](../cornell_enrollment/) combines "
        "cross-listed and co-meeting courses. This review counts distinct published section numbers and "
        "their meeting records. It makes no attempt to identify anonymous nodes, infer hidden "
        "enrollments or match a student to a time. No institutional approvals were inspected.",
        "",
        "## Published scope",
        "",
        "| Measure | Fall 2019 | Fall 2026 |",
        "| --- | ---: | ---: |",
    ]
    for key, caption in (("all_rows", "Listed records across careers and locations"),
                         ("ug_rows", "UG records across locations"), ("ithaca_rows", "UG / MAIN / ITH records"),
                         ("repeated", "Repeated occurrences of identical records"),
                         ("records", "Unique in-scope meeting records including placeholders"),
                         ("fixed", "With a fixed weekday and clock"),
                         ("no_fixed_clock", "Without a fixed weekday and clock"),
                         ("sections", "Distinct section numbers"),
                         ("all_clocks", "Sections with fixed clocks on every record"),
                         ("partial_clocks", "Sections with mixed clock coverage"),
                         ("no_clocks", "Sections with no fixed clock")):
        lines.append(f"| {caption} | {a[key]:,} | {b[key]:,} |")
    lines += [
        "",
        "Identical records collapse once using section number, meeting number and the retained scope, "
        "time and session fields. A conflicting duplicate identifier stops the replay. A date-limited "
        "record counts once regardless of how many teaching days it contains. Class rosters changed "
        "catalog systems starting with Fall 2025. These figures do not measure enrollment growth.",
        "",
        "## What changed in the rules?",
        "",
        f"- **Historical reference** · The 2018 policy lists {x['archived_clocks']} start–end pairs "
        "with weekday restrictions. It calls for a three-year phase-in. The 2019–20 archive entry "
        "was verified, but the linked annual PDF was unavailable to this audit. The check compares "
        "times and allowed weekdays only. The 75-minute rows at 10:10, 11:40 and 13:25 have only "
        "Tuesday and Thursday marked. The lab grid includes 145-minute windows.",
        f"- **Modern reference** · The catalog gives {x['catalog_patterns']} unambiguous weekly "
        f"patterns by day combination, compared with {x['profile_patterns']} in the original profile. "
        "The extra four are Monday or Wednesday evening 150- and 180-minute meetings. The profile "
        "and source extractions remain unchanged. Evening use has separate conditions.",
        f"- **Noon ambiguity** · The catalog displays a 75-minute period starting at 11:40 PM and "
        "ending at 12:55 PM. CALS shows 11:40 AM for that row and independently mistypes the end of "
        f"the 10:10 AM row as PM. Keep {x['ambiguous_patterns']} possible noon patterns separate "
        "from the base grid even when they occur on the public schedule.",
        f"- **Protected time** · Regular undergraduate free time begins at 16:25 Monday through Friday, "
        "continues to 19:30 Monday through Thursday and lasts through Friday evening. Saturday after "
        "12:05 and Sunday are protected. Tuesday and Thursday evenings are reserved for exams. "
        f"The 14:00–16:30 row in the 150-minute catalog table touches five protected minutes in "
        f"{x['catalog_patterns_touching_free_time']} weekday patterns. Review these separately.",
        "",
        "The two comparisons have different tests. Both retain deviations for review. A printed "
        "deviation may reflect an approved exception, a component of a longer pattern or a one-off meeting.",
        "",
        "| Term | Test | Fixed records |",
        "| --- | --- | ---: |",
    ]
    for d in (a, b):
        for key, v in d["pattern_review"].items():
            lines.append(f"| {d['term']} | {key.replace('_', ' ')} | {v:,} |")
    lines += [
        "",
        f"In Fall 2026 the earlier template set matches {b['flags']['existing_template']:,} fixed "
        f"records. The additional evening rows account for "
        f"{b['pattern_review']['listed'] - b['flags']['existing_template']:,} more. "
        f"{b['flags']['listed_and_protected']:,} listed records also overlap protected time.",
        "",
        "| Signal, may overlap | Fall 2019 | Fall 2026 |",
        "| --- | ---: | ---: |",
    ]
    for k, label in (("noon", "11:40–12:55 matching an ambiguous current pattern"),
                     ("morning_75", "10:10–11:25"), ("afternoon_150", "14:00–16:30"),
                     ("protected", "Any protected interval"),
                     ("evening", "Extends past 19:30"),
                     ("exam_evening", "Tuesday or Thursday past 19:30"),
                     ("single_date", "Fixed clock with identical first and last date")):
        lines.append(f"| {label} | {a['flags'].get(k, 0):,} | {b['flags'].get(k, 0):,} |")
    lines += ["", "## Duration and frequency",
              "", "| Minutes per listed meeting | Fall 2019 | Fall 2026 |", "| --- | ---: | ---: |"]
    for k in a["durations"]:
        lines.append(f"| {k} | {a['durations'][k]:,} | {b['durations'][k]:,} |")
    lines += ["", "| Weekday string | Fall 2019 | Fall 2026 |", "| --- | ---: | ---: |"]
    for k in a["weekdays"]:
        lines.append(f"| {k} | {a['weekdays'][k]:,} | {b['weekdays'][k]:,} |")
    lines += [
        "",
        "R means Thursday. Both tables use fixed records. Each record can repeat across dates. "
        "Room allocation and contact hours require the full calendar.",
        "",
        "## Session dates and actual listed windows",
        "",
        "| Term | Session | Administrative range | Most common dated meeting range | Records in that range / fixed |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for d in (a, b):
        for k, v in d["sessions"].items():
            modal = " to ".join(v["modal_meeting_span"]) if v["modal_meeting_span"] else "unknown"
            lines.append(f"| {d['term']} | {k} | {' to '.join(v['session_window'])} | {modal} "
                         f"| {v['modal_records']:,} / {v['fixed']:,} |")
    overlaps = x["short_session_overlap_days"]["2026-fall"]
    lines += [
        "",
        f"In 2026 the two administrative seven-week ranges overlap by {overlaps['session_window']} "
        f"inclusive calendar days. Their most common teaching windows overlap by "
        f"{overlaps['modal_meeting_span']} days and agree with the archived calendar. "
        "In 2019 the modal second-session meeting window starts October 21, two days before "
        "the session start shown in the same API. A modal range describes records only. "
        "Neither a modal range nor a session label overrides a section's dates.",
        "",
        "The 2019 [AEM 3249](" + s["aem3249"]["url"] + ") lecture has four records, including "
        "two single days in November. [AEM 4532](" + s["aem4532"]["url"] + ") has three Monday "
        "records and an additional Tuesday evening meeting on December 3. One section can therefore "
        "need several rules. The original approval path for individual cases remains unknown.",
        "",
        "## Exceptions, priorities and approvals",
        "",
        "- The 2018 rules cover daytime undergraduate instruction in Ithaca and co-meeting and "
        "cross-listed combinations. Some professional classes outside their own spaces are covered. "
        "The 2023 policy expands the daytime scope to graduate nonprofessional classes. A career "
        "code alone cannot fully determine eligibility or exemption.",
        "- The policies require local resolution efforts, a written request and unit review. "
        "The 2018 rules and posted faculty handbook direct final review to the vice provost for "
        "undergraduate education. The 2023 document names the registrar. Verify the current workflow "
        "and term-specific approval. Prior approvals do not establish future permission.",
        "- The four daytime enrollment distribution objectives are at least 20%, at most 30%, at "
        "most 30% and at least 20%. Labs and studios are exempt. These targets use enrollment "
        "shares. Counting sections cannot establish compliance. The 2023 third time range uses an "
        "ambiguous connector between 12:00 and 13:59, so the code's contiguous bin is diagnostic.",
        "- Both policies prioritize classes with projected enrollment of at least 300, then remaining "
        "gateway classes. Further placement depends on enrollment and meeting frequency, with "
        "approved nonstandard cases also listed last. The roster does not prove expected size "
        "or gateway status. The 2023 policy also releases rooms for zero-enrollment sections after "
        "the add period. Missing enrollment is distinct from zero.",
        "",
        "## Institutional evidence",
        "",
    ]
    for ref in s.values():
        lines.append(f"- [{ref['edition']} · {ref['locator']}]({ref['url']})")
    lines += [
        "",
        "## Reproduction",
        "",
        "The default replay verifies the frozen historical [aggregate](clocks.json) and "
        "[per-subject manifest](manifest.json) and reconstructs the Fall 2026 analysis from the "
        "existing [archive](../../policies/rosters/cornell.edu/). A full FA19 replay needs the "
        "public API. The optional fetch runs serially with at least 1.2 seconds between requests "
        "and stores only selected scheduling fields in a local cache. Public checksums distinguish "
        "raw responses from normalized extracted fields. Names, rooms, descriptions and links to "
        "individuals are excluded from the cache.",
        "",
        "~~~sh",
        "python -B -S -m unittest university.provenance.cornell_clocks.test_review",
        "python -B -S -m university.provenance.cornell_clocks --out output/dec27/provenance/cornell_times",
        "python -B -S -m university.provenance.cornell_clocks.fetch tmp/dec27/provenance/cornell_fa19",
        "python -B -S -m university.provenance.cornell_clocks --historical-cache tmp/dec27/provenance/cornell_fa19",
        "~~~",
        "",
    ]
    return "\n".join(lines)
