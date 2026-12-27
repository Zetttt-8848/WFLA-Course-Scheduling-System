"""Rebuild the source-linked continuity review without contacting campus services."""

from .review import build


def _value(m):
    value = m["value"]
    unit = "" if m["unit"] in ("date", "month") else " " + m["unit"]
    if type(value) is int:
        value = f"{value:,}"
    return f"{m['measure']} {value}{unit}"


def markdown(report=None):
    x = build() if report is None else report
    comp = x["comparisons"]
    d, b = comp["conditional_dartmouth"], comp["conditional_bu"]
    lo, hi = d["original_classes"]
    left, right = d["outside_offered_group"]
    small, large = b["both"]
    lines = [
        "# When classes move, what can a public report verify?",
        "",
        f"Reviewed {x['checked']}. This extension records {x['measurements']} observations from "
        f"{x['distinct_sources']} university sources in {len(x['cases'])} entries across "
        f"{x['additional_campuses']} institutions. The [earlier review](../disruptions/) and "
        f"[room moves](../relocations/) cover {x['previous_campuses']} others. All "
        f"{x['reviewed_campuses']} schools now have some context, including sites where only the "
        "operational scope is known. No source supplies a full loss-and-recovery cohort.",
        "",
        "新增资料区分院系课程、本科学生、临时访学生、已公布的调整和事后确认。跨校表只核对事件，"
        "各校的单位与时间不同。即使全部课程改为线上，也不能推出所有学生恢复了完整课表。"
        "仅凭公开汇总无法确定谁在事件前已有合格课表、谁受损、谁按时恢复以及谁因重排新受损。",
        "",
        "## Cross-checks",
        "",
        f"- Northwestern scheduled a {comp['northwestern_scheduled_closure_hours']}-hour closure. "
        "The reopening notice confirms the announced end. Teaching hours lost remain unknown.",
        f"- Emory announced the plan {comp['emory_notice_to_planned_restart_days']} calendar days "
        "before its scheduled restart. This interval includes spring break.",
        "- WashU Engineering reports three modes covering 254 courses in Fall 2020 and five covering "
        "271 in Spring 2021. Both sums reconcile. Undergraduate participation uses a student base.",
        "- Princeton's Labor Day admissions and the later campus welcome refer to different stages. "
        "The public accounts do not resolve the difference. Cornell's queue, issued IDs and follow-up "
        "account also stay separate.",
        "",
        "## Two conditional bounds",
        "",
        f"**Dartmouth** · If the reported 884 classes are the numerator for the 94% figure and the "
        f"percentage is rounded to the nearest integer with half values rounded up, {lo}–{hi} scheduled "
        f"classes are compatible with it, leaving {left}–{right} outside the offered group. "
        "This follows by solving 93.5% ≤ 884 / scheduled < 94.5%. The exact count remains unknown. "
        "The report includes professional and graduate classes.",
        "",
        f"**Boston University** · Under that rounding convention and assuming all {b['respondents']:,} "
        f"undergraduate respondents answered both questions, {small:,}–{large:,} could have attended "
        "some synchronous online sessions and also had an in-person option. The lower bound subtracts "
        "the respondent count from the sum of the smallest admissible counts. The upper bound uses the "
        "smaller of the two maxima. Availability and attendance are distinct. The public summary "
        "does not establish the common item denominator, and the linked detailed survey documents "
        "were unavailable. No participant count is imputed.",
        "",
        "These retrospective accounts and both sensitivity calculations stay outside independent "
        "acceptance. Travel time, access to equipment, study space, time zones and teaching fatigue "
        "appear in the accounts. The evidence does not identify numerical comfort weights.",
        "",
        "## Campus evidence",
        "",
    ]
    order = ("closure", "visitors", "transition", "delivery", "readiness", "survey", "scope")
    for kind in order:
        title = {"closure": "Closure and reopening", "visitors": "Emergency visiting students",
                 "transition": "Changes in teaching", "delivery": "Subsequent delivery modes",
                 "readiness": "Readiness before launch", "survey": "Reported experience",
                 "scope": "Context only"}[kind]
        lines += [f"### {title}", ""]
        for row in sorted((c for c in x["cases"] if c["kind"] == kind),
                          key=lambda c: (c["school"], c["term"])):
            lines += [f"**{row['school']} · {row['term']}**", "", row["scope"] + ".", "",
                      "| Observation | Value | Source |", "| --- | --- | --- |"]
            for m in row["metrics"]:
                src = row["sources"][m["source"]]
                link = f"[{src['edition']} · {src['locator']}]({src['url']})"
                label = m["field"].replace("_", " ").capitalize().replace("Ids ", "IDs ")
                lines.append(f"| {label} | {_value(m)} | {link} |")
            lines += ["", row["limits"], ""]
    lines += [
        "## Replay",
        "",
        "The standard-library checker validates scope, dates, source attribution, category totals "
        "and conditional intervals against the [frozen manual extraction](evidence.json). "
        "The check does not refresh websites or prove that a reported launch reached every course.",
        "",
        "~~~sh",
        "python -B -S -m university.provenance.continuity --out output/dec27/provenance/continuity",
        "python -B -S -m unittest university.provenance.continuity.test_review",
        "~~~",
        "",
    ]
    return "\n".join(lines)
