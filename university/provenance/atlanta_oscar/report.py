"""Human-readable comparison of departmental and registration-system labels."""

from .public import url


def markdown(x):
    d, a = x["design"], x["listings"]
    c = a["comparison"]
    s = x["checked_sources"]["sources"]
    count = x["course_count"]
    times = x["time_range"]
    phase = ", ".join(a["registration_note_set"])
    lines = [
        "# Georgia Tech · Fall 2026 Mathematics registration evidence",
        "",
        f"数学系本科目录交集有 {count} 门课。两轮公开登记表核对均覆盖这批课，"
        f"原 {a['previously_listed']} 个班号全部匹配，另有 {len(a['listing_only'])} 个。"
        f"共 {a['registration_numbers']} 个班号中，{a['campuses']['atlanta']} 个标为 Atlanta。"
        f"原 {c['paired_role_count']} 个可按班号解析的联选组件中，"
        f"{c['roles']['different']} 个与登记系统的 Lecture 或 Studio 字段相反。"
        "两套角色保留各自含义，零学分组件也不能删除。没有真实个人申请、名单或完整席位记录，全校结果仍无法验证。",
        "",
        "**Scope.** The [department list](" + d["observed_links"][4] + ") contains 438 rows. The "
        f"[original comparison](../../policies/ATLANTA.md) found {a['previously_listed']} with a "
        f"[catalog number listed for undergraduates]({d['observed_links'][5]}). "
        f"Every one of those {count} distinct numbers was requested from the "
        f"[public legacy course lists]({url('2551')}). This excludes course numbers missing from the "
        "department file and those without a match in that catalog. A catalog match establishes neither "
        "undergraduate-only content nor access to a particular section.",
        "",
        f"The first pass ran from {times['basic'][0]} to {times['basic'][1]}. The second ran from "
        f"{times['extended'][0]} to {times['extended'][1]}. "
        f"{x['identical_response_bytes']} of {count} courses returned identical page bytes on both reads. "
        "Agreement over minutes cannot establish the age of the original data. "
        f"The [registrar]({d['observed_links'][1]}) directs users to the "
        f"[current class search]({d['observed_links'][3]}). Treat the legacy pages as historical observations.",
        "",
        "## Accounting",
        "",
        "| Quantity | Count | Interpretation |",
        "|---|---:|---|",
        f"| Public CRNs | {a['registration_numbers']} | One per term registration identifier |",
        f"| Atlanta | {a['campuses']['atlanta']} | Legacy campus field |",
        f"| Lorraine undergraduate programs | {a['campuses']['lorraine_ug']} | Kept apart from Atlanta |",
        f"| Video | {a['campuses']['video']} | No campus access assumed |",
        f"| Other study abroad | {a['campuses']['study_abroad']} | Includes two Barcelona rows |",
        f"| Credit field equal to zero | {a['zero_credit_rows']} | Includes companions that can be required |",
        f"| Meeting rows | {a['meeting_rows']} | {a['registration_numbers']} first rows, "
        f"{a['exams']} Common Exam rows, one extra studio |",
        "",
        "Every meeting row gives August 24 through December 17, 2026. This term envelope cannot establish "
        "active dates, holidays, actual exams or attendance. Registration spans April 13 through August 28 "
        "on 403 CRNs. Two state that dates are unavailable. "
        f"[MATH 1499 R]({url('1499')}) 92839 has a second studio row on Thursday 08:25–09:15 in "
        "addition to Tuesday 11:00–11:50. "
        "The 15 Friday 17:00–18:15 and 21 Wednesday 18:30–19:45 Common Exam rows are assessment windows. "
        "All 36 have unresolved rooms. No weekly recurrence is imputed.",
        "",
        "### Five CRNs outside the frozen department extract",
        "",
        "| Public course | CRN | Section | Campus field | Printed clock |",
        "|---|---|---|---|---|",
    ]
    for item in a["listing_only"]:
        n = item["number"]
        block = item["days"] + " " + "–".join(item["slot"]) if item["slot"] else "Unresolved"
        lines.append(f"| [MATH {n}]({url(n)}) | {item['crn']} | {item['section']} | {item['campus']} | {block} |")
    lines += [
        "",
        "A listing difference alone does not establish which snapshot took precedence. "
        "Every additional CRN has an unknown room. None adds capacity to the original experiment.",
        "",
        "## What a section label can hide",
        "",
        f"The [earlier parser](../../policies/atlanta.py) used the [departmental pairing rule]({s['assignment']}) "
        "to identify a common component and a numbered companion. The legacy Schedule Type is a different field.",
        "",
        "| Compared field on matched CRNs | Agree | Differ | Other states |",
        "|---|---:|---:|---|",
        f"| First weekday and clock | {c['clocks']['match']} | {c['clocks']['different']} | "
        f"{c['clocks']['department_only']} department only, {c['clocks']['both_unknown']} unknown in both |",
        f"| First room after building aliases | {c['places']['match']} | {c['places']['different']} | "
        f"{c['places']['asterisk']} asterisk variants, {c['places']['both_unknown']} unknown in both |",
        f"| Role from section code vs Schedule Type | {c['roles']['match']} | {c['roles']['different']} | "
        f"{c['roles']['unresolved']} unresolved, {c['roles']['not_classified']} outside parser classification |",
        "",
        f"- The role difference occurs on [1551]({url('1551')}) (31 CRNs), [1553]({url('1553')}) (59) "
        f"and [2550]({url('2550')}) (16). OSCAR calls 83 of these zero-credit lectures and 23 two-credit "
        "studios. Do not reverse a linked group's structure based solely on the displayed type.",
        f"- The [Honors guides](../atlanta_honors/README.md) identify 89441 as a lecture and 89442 as its "
        "studio. OSCAR reports the opposite types and assigns two credits to 89441 and zero to 89442. "
        "The guides and the registrar metadata can both be preserved without discarding either required component.",
        f"- [MATH 1553 J]({url('1553')}) 95137 has Monday, Wednesday and Friday in the department file "
        "and Monday and Wednesday on the legacy list. The 14:00–14:50 interval is unchanged.",
        f"- The 1113 and 1554 QHS rows have fixed times only in the department sheet. "
        f"[The 1554 QH/QHS syllabus]({s['qhs']}#page=3) specifies Monday and Wednesday 08:25–09:15 "
        "with recorded sessions and optional studio attendance. A TBA value cannot be treated as free.",
        "- The [20 room aliases](places.json) were checked against the same byte fingerprints. Ten department "
        "Skiles 268 entries appear as ISyE Main 126. Four other CRNs differ by room. Two MATH 4107 rows "
        "support Engineering Science and Mechanics 202, consistent with the "
        "[separate syllabus check](../atlanta_bookings/README.md). Room service and capacity remain unresolved.",
        "",
        "## Eligibility evidence and credit limit",
        "",
        f"All {a['levels_including_ug']} rows have an undergraduate entry in the general Levels field. "
        f"{a['broad_ug_field_and_graduate_label']} also match a graduate-only phrase. "
        f"[MATH 4107]({url('4107')}) 95000 CG directs undergraduates to CU, and 95001 CU directs graduates "
        f"to CG. The [MATH 4801 syllabus]({s['ug']}#page=1) identifies section UG as undergraduate. "
        f"The [course list]({url('4801')}) gives CRN 90787. A last-letter test would misclassify it.",
        "",
        "Phrase matches identify issues to review. Seven rows include an Honors-only phrase. "
        f"Explore reservations occur on [1554]({url('1554')}) 86065 and [2552]({url('2552')}) 86010. "
        "High-school distance restrictions are explicit in 1554 QH and QHS. "
        "No numerical inventory or current access right follows. "
        "Two publicly linked seat-detail examples, 86565 and 89456, returned HTTP 404 on December 27. "
        "No conclusions about untested detail links follow.",
        "",
        f"The [Fall 2551 notes]({url('2551')}) specify a four-credit registration cap for undergraduates "
        f"in Phase I across MATH {phase}. "
        "The explicit 1551 and 1554 combination is an exception. The restriction lifts after all time tickets "
        "are open in Phase II. No release clock is inferred. "
        f"A conservative phrase check finds {a['explicit_phase_group_count']} CRNs matching the list, limit, "
        "exception and release language together.",
        "",
        "The [credit checker](rules.py) reads only a supplied complete registration set. It keeps zero-credit "
        "components, refuses duplicate identifiers and leaves ambiguous transitions or unsupported rules "
        "undetermined. It does not decide section admission, waitlist treatment, linked completeness or degree progress.",
        "",
        "## Reproduce",
        "",
        "The [course ledger](ledger.json) contains two retrieval timestamps and response and normalized digests "
        "per [course URL](design.json), field groups indexed by CRN, and changes against the "
        "[department snapshot](../../policies/atlanta-fall/academics.json). The offline check reconstructs "
        "both passes and validates course IDs, counts, field coverage and all normalized digests. "
        "It cannot reconstruct the original page bytes. Source note flags come from [explicit patterns](public.py). "
        "Dates are local academic dates and R denotes Thursday.",
        "",
        "```sh",
        "python -m unittest university.provenance.atlanta_oscar.test_review",
        "python -m university.provenance.atlanta_oscar --out output/dec27/provenance/gt_oscar",
        "python -m university.provenance.atlanta_oscar.fetch tmp/gt_oscar_fresh --extended",
        "python -m university.provenance.atlanta_oscar --cache tmp/gt_oscar_fresh",
        "python -m university.provenance.atlanta_oscar.places",
        "```",
        "",
        "Only the last three commands involve fresh records. Use a new local folder or resume a partial read. "
        "The weekly AV data are separate. These scripts access public lists only and skip instructor columns. "
        "They check site rules, wait at least six seconds between calls, and reject redirected or changed pages. "
        "The place checker additionally requires byte-identical sources. "
        f"See [Georgia Tech privacy information]({s['privacy']}). No page text, personnel list, credentials, "
        "individual records or original PDFs are distributed. No redistribution license for source pages is assumed.",
        "",
    ]
    return "\n".join(lines)
