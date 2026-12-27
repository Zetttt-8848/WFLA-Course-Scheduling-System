"""Generate the guide comparison without copying course descriptions or biographies."""


def markdown(x):
    c, m = x["claims"], x["math"]
    last = x["editions"][-1]
    rows = [
        "# Georgia Tech · Honors registration pairs and seat labels",
        "",
        f"三份 2026 秋季荣誉项目指南共出现 {x['distinct_crns']} 个不同班号，三版共有 {x['common_crns']} 个。"
        f"每版均有 {last['paired_labels']} 组要求同时登记的课程，合计 {last['paired_label_sum']} 个公布名额。"
        f"其中三门数学课共标 {m['labels_sum']} 个，讲课与小班重复相加会多算同等数量。"
        "这些数字只反映指南印出的项目名额，无法验证真实余位、学生申请或全校获配率。",
        "",
        f"**Fall 2026 · John H. Martinson Honors Program · development evidence.** "
        f"The [program]({c['authority_url']}) identifies the [official schedule]({c['index_url']}) as definitive. "
        "These three located files describe proposed offerings. Last-Modified response headers order the "
        "observations and do not establish a complete edition history.",
        "",
        "## Version checks",
        "",
        "| Last-Modified UTC | PDF pages | Distinct CRNs | Shared with prior | New | Absent | "
        "Seat labels | Sum of labels | GT 2030 table rows |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for e in x["editions"]:
        shared = e["common_with_previous"] if e["common_with_previous"] is not None else "—"
        added = len(e["added"]) if e["added"] is not None else "—"
        removed = len(e["dropped"]) if e["dropped"] is not None else "—"
        rows.append(f"| [{e['last_modified'][:10]}]({e['url']}) | {e['pages']} | {e['unique_crns']} | "
                    f"{shared} | {added} | {removed} | {e['printed_labels']} | {e['label_sum']} | "
                    f"{e['multiple_section_rows']} |")
    url = last["url"]
    rows += [
        "",
        "Each five-digit course registration number (CRN) is counted once within a guide. "
        "The label sum adds the printed HP seat number once per course block, independent of the number "
        "of listed components. It cannot identify distinct students, total section capacity, actual seats "
        "reserved in the registration system or filled seats. The three editions overlap.",
        "",
        f"- [GT 2030, p. 28]({url}#page=28) has one 30-seat label. The April 21 file describes five sections "
        "and lists six CRNs. The fourth row changes from Tuesday and Thursday to Monday and Wednesday at "
        "15:30. The guide does not resolve how the label applies across sections. No per-section multiplier is used.",
        "- The first file omits the INTA 3230 CRN. Later copies show 94619. LMC 3318 and LMC 3308 have "
        "different codes and CRNs despite the same listed start and room. Their identity is kept separate.",
        f"- [HTS 2016, pp. 30–31]({url}#page=30) splits the CRN from the seat label in the later two files. "
        "The only page join links 94034 back to p. 30.",
        f"- [The April 21 ML entry, p. 41]({url}#page=41) lists 94869 and ten seats without a numeric course "
        "code in its heading. The subject alone cannot establish catalog eligibility.",
        "",
        "## Required component pairs",
        "",
        f"All ten pages state that both components must be registered. [The program note]({url}#page=5) "
        "distinguishes a software-enforced pair from a manual obligation. BIOS 1107 requires both entries "
        "for credit even though the registration system does not enforce the pair. Unspecified means the "
        "guide does not establish software enforcement for that pair.",
        "",
        "| Course | Lecture CRN | Companion | HP label | Enforcement in program note | Latest page |",
        "|---|---:|---|---:|---|---|",
    ]
    for pair in c["pairs"]:
        a, b = pair["refs"]
        p = pair["pages"][-1]
        rows.append(f"| {pair['course']} | {a} | {pair['companion']} {b} | {pair['guide_seats']} | "
                    f"{pair['mechanism']} | [{p}]({url}#page={p}) |")
    rows += [
        "",
        "These paired course blocks carry 244 printed places per edition. Adding the same labels for "
        "both CRNs would produce 488, an overcount of 244. Keep one program label per pair. "
        "A solver still needs independently authorized capacities for both sections.",
        "",
        f"[PHYS 2212, p. 44]({url}#page=44) names a PHYS 2211 HP1 laboratory in the heading and uses HPL "
        "in the CRN table. Keep that identification unresolved. The guide explicitly marks the CS 1301 "
        "lecture asynchronous and its recitation synchronous. A missing time by itself cannot imply either mode.",
        "",
        "## Mathematics comparison",
        "",
        f"The [Fall department list]({c['schedule_url']}) and guide share these CRNs. "
        f"The [earlier parser](../../policies/ATLANTA.md) left {m['prior_unresolved']} nonstandard component "
        f"labels unresolved. The guides identify {m['additional_roles']} roles by direct CRN. "
        "The original source and parser are preserved.",
        "",
        "| Course | CRN | Guide weekdays and start | Department interval | Room agrees |",
        "|---|---:|---|---|---|",
    ]
    for r in m["records"]:
        rows.append(f"| {r['course']} {r['section']} | {r['ref']} | {r['guide_days']} {r['guide_start']} | "
                    f"{r['department_days']} {r['department_start']}–{r['department_end']} | "
                    f"{'Yes' if r['same_room'] else 'Check'} |")
    rows += [
        "",
        "R denotes Thursday. All three guides omit the Friday meeting shown for MATH 1554 HP in the "
        "departmental list. No guide end time is imputed. MATH 4803 carries a separate single 15-seat "
        "label. The materials do not resolve seat sharing with other CRNs.",
        "",
        "## Reproduction",
        "",
        "The [page-level observations](labels.json) store document links, hashes, retrieval times, CRNs, "
        "the single printed HP label per block and the explicit registration-note flag. "
        "[Reviewed claims](claims.json) retain page locations and exceptions. Dates and times use the "
        "source conventions. Program verification still needs final eligibility, reservation history, "
        "roster-level requests and approved capacities.",
        "",
        "```sh",
        "python -m unittest university.provenance.atlanta_honors.test_review",
        "python -m university.provenance.atlanta_honors --out output/dec27/provenance/gt_honors",
        "python -m university.provenance.atlanta_honors.fetch",
        "```",
        "",
        "The first two commands work offline with the standard library. The optional last command uses "
        "PyMuPDF 1.28.2 and reads only the three pinned official guides after checking site rules. "
        "It compares page counts, original byte hashes, numeric labels, course IDs, registration flags "
        "and the highlighted MATH starts and rooms. Interpretive notes still require human review. "
        f"See [Georgia Tech privacy information]({c['rights_url']}). No underlying PDFs, biographies, "
        "names or contact details are redistributed. No redistribution license for the documents is assumed.",
        "",
    ]
    return "\n".join(rows)
