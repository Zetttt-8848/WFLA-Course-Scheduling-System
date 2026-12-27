"""Create a compact report using the frozen aggregate displays."""


from .review import CHECKS, INDEX


def markdown(x):
    d = x["scope"]
    s = d["sources"]
    weeks = d["weekly_windows"]
    start, end = x["start_utc"], x["end_utc"]
    m = x["math"]
    a, b = (x["totals"][k] for k in weeks)
    u, h = (x["comparisons"][k] for k in ("all_math", "ug_catalog"))
    first = [row for t, row in u.items() if t.startswith("2026-09")]
    pilot = d["pilot"]["week"]
    lines = [
        "# Georgia Tech · What the Atlanta AV weekly view can establish",
        "",
        f"2026 年秋季，设备目录覆盖 {a['buildings']} 栋楼、{a['inventory']} 间空间。9 月选定周的 AV 周表列出 "
        f"{a['observed']} 间，其中 {a['free_all_day']:,} 个房间日显示全天空闲。按数学系课表的固定周时段合并，"
        f"有 {sum(y.get('short', 0) for y in first)} 个房间日的 Class 分钟不足，另有 "
        f"{sum(y.get('unknown', 0) for y in first)} 个无法对照。不能据此认定房间可用。全校验收指标留空。",
        "",
        f"**Fall 2026 · Atlanta · development evidence only.** Weekly pages retrieved between {start} and {end}. "
        "Each building has its own retrieval time. These historical views can change. "
        "No enrollment totals, student requests, live room permissions or recovered schedules are observed.",
        "",
        "## The two building sweeps",
        "",
        f"The [design](design.json) selects all buildings in the [December inventory](../../policies/ATLANTA.md) "
        "and the same AV Rooms filter for both weeks. A prior look at two September pages and one November "
        "page precludes independent validation. The November row is the Skiles diagnostic only.",
        "",
        "| Week beginning | Buildings | Listed in equipment directory | Visible on weekly page | Exact room matches "
        "| Missing from view | Extra on view | All-day free label | Class days | Any booked days | Unloaded days |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k in [*weeks, pilot]:
        r = x["totals"][k]
        lines.append(f"| {k} | {r['buildings']} | {r['inventory']} | {r['observed']} | {r['matched']} | "
                     f"{r['missing']} | {r['extra']} | {r['free_all_day']:,} | {r['class_days']:,} | "
                     f"{r['booked_days']:,} | {r['unknown']:,} |")
    lines += [
        "",
        "The last four columns count room-days. Class days are a subset of days with some booking. "
        "Unloaded days apply to visible rooms only. Missing directory rooms remain unknown throughout that week. "
        "A match uses the building code and literal room identifier.",
        "",
        "The following building codes had an explicit empty AV Rooms display. "
        + " · ".join(f"{w} — {', '.join(x['empty'].get(w, [])) or 'none'}" for w in weeks) + ".",
        "",
        f"On the [weekly summary]({s['reference']}), historical labels reflect the last refresh. "
        "The AV equipment directory and the weekly AV Rooms filter have different coverage. "
        "A blank booking history, a free label or a difference across weeks cannot establish the timing "
        "of updates, bookable inventory or actual room use. Each loaded local day must sum to 1,440 minutes.",
        "",
        "## Published schedules and duration checks",
        "",
        f"The [Mathematics file]({s['math']}) includes {m['department_rows']} registration numbers, "
        f"including {m['fixed']} with fixed weekly times. {m['literal']} match the equipment directory literally. "
        f"Two section-specific reviews raise this to {m['reviewed']}. "
        f"Of these, {m['catalog_reviewed']} have course numbers listed in the undergraduate catalog. "
        "This broader catalog filter can include co-taught and graduate sections. "
        "Neither population measures undergraduates or students seeking admission.",
        "",
        f"MATH 4107 CG and CU show an asterisk in the departmental room string. "
        f"The [Fall syllabus index]({INDEX}) links [CG]({CHECKS['95000'][1]}) and [CU]({CHECKS['95001'][1]}) "
        "to the same Tuesday and Thursday interval, 14:00–15:15, Engineering Science and Mechanics 202. "
        "The copies can share an underlying document. Treat the two CRNs as one physical time interval. "
        "Directory seating of 36 cannot establish either section limit. All other ambiguous room strings "
        "stay unresolved. The export includes a parallel literal-only calculation.",
        "",
        "For each selected teaching date, project the printed weekday pattern into that date and take "
        "the union of half-open intervals in each room. A room-day is short if its entire displayed Class "
        "duration is below the projected union. A sufficient duration can occur at entirely different times. "
        "Missing rooms and unloaded days remain unknown. The timetable supplies no section date exceptions. "
        "A discrepancy can reflect a stale display, schedule changes, different source categories or "
        "a class that did not meet on the projected date.",
        "",
        "| Date | All MATH room-days | Printed union min | Short Class days | Unknown days | "
        "Long enough by duration | Minimum Class gap min | Minimum gap across all booking types, min "
        "| UG-code short / unknown / projected |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t in d["comparison_days"]:
        r, q = u[t], h[t]
        labels = ("short", "unknown", "long_enough")
        all_days = sum(r.get(k, 0) for k in labels)
        mins = sum(r.get(k + "_printed", 0) for k in labels)
        cat = sum(q.get(k, 0) for k in labels)
        lines.append(f"| {t} | {all_days} | {mins:,} | {r.get('short', 0)} | {r.get('unknown', 0)} | "
                     f"{r.get('long_enough', 0)} | {r.get('class_deficit', 0):,} | {r.get('any_deficit', 0):,} | "
                     f"{q.get('short', 0)} / {q.get('unknown', 0)} / {cat} |")
    lines += [
        "",
        "The gap is the sum across comparable room-days of the positive part of printed union minutes "
        "minus daily source minutes. This is a necessary duration check conditional on the projection "
        "and category interpretation. The second gap credits all displayed booking types. Neither estimates "
        "lost instruction or student conflicts.",
        "",
        f"The September comparison excludes [Labor Day]({s['labor']}). December 7 and 8 are "
        f"[last instructional days]({s['last']}). The [reading period]({s['reading']}) and "
        f"[exam period]({s['finals']}) receive separate rows below, without projecting regular instruction. "
        "The Class label alone cannot identify the activity.",
        "",
        "## Daily public labels",
        "",
        "| Local date | Scope | Room-days | All-day free | Any booking | Unloaded | Class min | EMS min | "
        "LibCal min | Outlook min |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for t, r in x["daily"].items():
        label = ("instruction screen" if t in d["comparison_days"] else
                 "September weekend" if t.startswith("2026-09") else
                 "Skiles pilot" if t < weeks[-1] else
                 "reading" if t == "2026-12-09" else "exam window")
        lines.append(f"| {t} | {label} | {r['room_days']} | {r['free_all_day']} | {r['booked_days']} | "
                     f"{r['unknown']} | {r['Class']:,} | {r['EMS']:,} | {r['LibCal']:,} | {r['Outlook']:,} |")
    lines += [
        "",
        "## Reproduction and limits",
        "",
        "[Aggregate source records](summary.json) include the 99 direct links, UTC times, response hashes, "
        "normalized room-week digests, counts, durations and gaps. The JSON export also includes all observed "
        "weekday and start–end patterns from the [published Mathematics snapshot](../../policies/atlanta-fall/academics.json). "
        "Weekly AV summaries contain no within-day booking intervals.",
        "",
        "Offline checks use the standard library and the repository snapshots. They reconstruct timetable "
        "unions and check that all aggregate counts can be reconciled. They cannot reconstruct the unpublished "
        "room-to-day crosswalk. A fresh public read and a second calculation are optional.",
        "",
        "```sh",
        "python -m unittest university.provenance.atlanta_bookings.test_review",
        "python -m university.provenance.atlanta_bookings --out output/dec27/provenance/gt_bookings",
        "python -m university.provenance.atlanta_bookings.fetch tmp/gt_week_new",
        "python -m university.provenance.atlanta_bookings --cache tmp/gt_week_new",
        "```",
        "",
        "Use an empty local directory for a fresh read. The reader resumes verified records in an existing "
        "directory. A normalized difference stops the replay. Preserve the historical observation. "
        "The reader checks [site rules](" + s["robots"] + "), spaces requests by at least 5.5 seconds, "
        "and reads the public weekly summary only. No API, calendar details, event titles, attendees, "
        "private identities or source HTML are published. "
        f"See [AV site notice]({s['notice']}) and [Georgia Tech privacy information]({s['terms']}). "
        "No redistribution license for the underlying pages is assumed.",
        "",
        f"Frozen summary digest `{x['source_digest']}`.",
        "",
    ]
    return "\n".join(lines)
