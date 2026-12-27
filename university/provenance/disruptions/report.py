"""Create a readable incident index with source-linked measurements."""

PREFIX = {"exact": "", "greater_than": "more than ", "at_most": "at most ", "at_least": "at least ",
          "about": "about ", "maximum": "up to ", "threshold": "threshold of ", "subset": ""}
DATE_TAGS = {"planned": "planned", "superseded": "withdrawn plan", "confirmed_by": "confirmed by",
             "reported": "reported", "conditional": "conditional"}


def _measurement(item):
    value, q = item["value"], item["qualifier"]
    if isinstance(value, int):
        return f"{PREFIX.get(q, '')}{value:,} {item['unit']}" + (" (conditional)" if q == "conditional" else "")
    return f"{DATE_TAGS[q]} {value}"


def markdown(report):
    n = len(report["matrix"])
    cases = report["cases"]
    c = report["contrasts"]
    by_key = {s["case_id"]: s for s in cases}
    lines = [
        "# How universities changed scheduled instruction during disruptions", "",
        f"Across {report['selected_urls']} official sources, this review records "
        f"{report['measurements']} dated or quantified observations from {len(cases)} episodes at "
        f"{report['selected_campuses']} universities. The [room-level review](../relocations/) adds "
        "three days of published classroom movements at two institutions, one of which appears here too. "
        f"Together these reviews cover {report['campuses_including_movements']} of the {n} campuses screened.", "",
        "**No reported change establishes student recovery.** The required denominator is the fixed group "
        "whose verified, complete timetables became invalid when the event occurred. The numerator requires "
        "complete reassignment of those same students by the deadline. These sources lack that link.", "",
        "下表区分课堂搬迁、课程临时取消、恢复计划和事后确认。班次数、教室数、受影响地区居住人数不能直接作为"
        "失去完整课表的学生人数。原先没有受损、后来因重排失去课程的学生也须另计。所有正式验收指标均留空。", "",
        "## What changed", "",
    ]
    for key, note in [
        ("duke_west", f"{c['duke_east_to_west_classes']} of {c['duke_relocated_classes']} relocated classes "
         f"crossed campuses ({c['duke_share_basis_points'] / 100:g}%). The student travel impact is unknown."),
        ("bc_snow", f"A replacement timetable moved {c['bc_original_to_replacement_calendar_days']} calendar "
         "days and displaced the classes originally assigned to that day. A repair can cause a new loss."),
        ("weaver", f"The replacement restart date was {c['weaver_announced_restart_shift_calendar_days']} calendar "
         "days later than the withdrawn date. Treat each bulletin as a dated revision."),
        ("eaton", f"{c['caltech_first_cancellation_to_mixed_return_calendar_days']} calendar days separated "
         "the first cancellation and the reported return with remote options. This interval includes a weekend."),
        ("madison_ecb", f"The return of affected classes was confirmed "
         f"{c['madison_notice_to_confirmation_calendar_days']} calendar days after the first closure notice. "
         "This interval measures reporting dates. The return could have occurred earlier."),
    ]:
        r = by_key[key]
        lines.append(f"- **[{r['school']}]({r['sources'][-1]['url']})** · {note}")
    lines += [
        "", "## Event evidence", "",
        "Each entry preserves its own time, unit and population. A departmental transition, a mixed-use building "
        "and a campus closure have different scopes. Numeric evidence on a broader population is retained as "
        "operational context only. It cannot be attributed to undergraduates alone.", "",
    ]
    for item in sorted(cases, key=lambda s: (s["school"], s["term"])):
        title = item["event"]
        lines += [f"### {item['school']} · {item['term']}", "",
                  f"**{title}** · {item['school_scope']}", "", item["observed"], "",
                  "| Indicator | Value and unit | University source |", "| --- | --- | --- |"]
        for m in item["measures"]:
            src = item["sources"][m["source"]]
            name = m["field"].replace("_", " ").capitalize()
            lines.append(f"| {name} | {_measurement(m)} | [{src['dated']} · {src['locator']}]({src['url']}) |")
        unused = [s for i, s in enumerate(item["sources"]) if all(x["source"] != i for x in item["measures"])]
        for src in unused:
            lines += ["", f"Additional context from [{src['dated']} · {src['locator']}]({src['url']})."]
        lines += ["", item["limitation"], ""]
    lines += [
        "## Search coverage", "",
        f"On {report['checked']}, the review searched the official domains in the "
        "[project ranking file](../../baseline/ranking.json), including ties. Publisher verification remains "
        "open. Each domain was searched for relocated classes, flooding, fire, building or water damage, "
        "rescheduling and reassignment. Follow-up searches targeted named weather events, power failures "
        "and return dates. The [source notes](event_notes.json) preserve the common queries, screened domains "
        "and selected evidence. The search was selective. A dash means no case retained in this release. "
        "It says nothing about whether an institution experienced disruptions.", "",
        "| Institution | Context episodes | Meeting-level review |",
        "| --- | ---: | --- |",
    ]
    for r in sorted(report["matrix"], key=lambda s: s["school"]):
        extra = "[Room moves](../relocations/)" if r["room_movement_evidence"] else "—"
        lines.append(f"| {r['school']} | {len(r['contexts']) or '—'} | {extra} |")
    lines += [
        "", "## Reproduction and use", "",
        "Each case contains its school, term, operating scope, official sources, limitations and measurements. "
        "The zero-based \x60source\x60 index links each measurement to a dated page or publication season and locator. "
        "Qualifiers retain bounds, estimates, provisional dates and retractions. "
        "A source reporting all classes does not imply any count unless the source gives one.", "",
        "These cases can inform a future stress-test design. They give no licensed student-level observations, "
        "instructor absences, delay distribution, measured surge in new requests or solver runtime. "
        "No historical result is used to alter the existing scenarios or classify them as passed. "
        "The offline check verifies the saved notes and arithmetic. Recheck the linked notices to audit "
        "their interpretation or assess later revisions.", "",
        "\x60\x60\x60bash",
        "python -B -m university.provenance.disruptions",
        "python -B -m unittest university.provenance.disruptions.test_review",
        "\x60\x60\x60", "",
        "Add \x60--out <folder>\x60 to the first command to generate the JSON report and source-linked index.", "",
    ]
    return "\n".join(lines)
