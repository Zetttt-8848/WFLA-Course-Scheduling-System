"""Build an accessible, source-linked reference table for review."""

from .review import LABELS, METHODS, OUTCOMES


def markdown(report):
    rows, methods = report["rows"], report["methods"]
    n, k = len(rows), report["outcome_sources"]
    by_id = {r["school_id"]: r for r in rows}
    parts = [
        "# What a course waitlist can tell us", "",
        f"Only {k} of these {n} selected university sources report historical outcomes for requests or waiting "
        "students. One describes placement and offers for MIT communication subjects. The other counts "
        "unsuccessful attempts in selected Berkeley classes. The populations and units differ. "
        "**Campus-wide feasibility remains unmeasured for every school.**", "",
        f"本次为每所目标学校选择一项资料，共 {n} 项。能从中直接核实结果的有 {k} 项。"
        "麻省理工学院按不同人群报告获配或收到邀请的比例，伯克利按班次和学期统计未能注册或进入候补的记录。"
        "候补中的学生可能已持有同门课的其他席位，未能进入候补的请求也可能完全缺失。"
        "现有资料无法识别每人最初提交的全部需求及最终结果，逐校 95% 均尚无法验证。", "",
        "## Measured outcomes", "",
    ]
    for r in rows:
        if r["stage"] in OUTCOMES:
            parts += [f"### [{r['school']}]({r['url']})", "",
                      f"**{r['scope']}** · {r['locator']}", "", r["evidence"] + " " + r["missing"], ""]
    parts += [
        "The [Berkeley reconstruction](../berkeley_demand/) checks course totals and compares published "
        "definitions. No counts are pooled across institutions or terms.", "",
        "## How to read the survey", "",
        f"On {report['checked']} the review used the [project’s ranked cohort](../../baseline/ranking.json) "
        "including ties at the top-40 cutoff. The original publisher list still requires independent confirmation. "
        "The search covered denied and unmet demand, course requests, first-round assignments, waitlists, "
        "eligibility and offers on official university domains. It retains one relevant source per campus. "
        "The selection describes evidence found on specific pages, with no claim that other data are unavailable.", "",
        f"- Checked {methods['official_page']} pages and {methods['official_pdf']} PDFs directly. "
        f"The remaining {methods['indexed_excerpt']} entries use indexed excerpts from official guides. "
        "Full-text verification of those excerpts remains open.",
        f"- {report['atlas_overlap']} links already appear in the [campus source atlas](../ATLAS.md). "
        f"The union contains {report['distinct_urls_with_atlas']} unique URLs by exact match. "
        "A repeated link adds another observation only.",
        "- A staff report can establish that a measure exists without providing any records. No account, "
        "student file or restricted data export was used.",
        "- A queue can omit ineligible applicants and include backups. A system can retry the same request. "
        "A list position, registration cap, eligibility condition or response deadline gives no observed rate.",
        "- Each row has one primary topic. Counts below refer to selected sources. They do not measure "
        "the prevalence of a practice across all departments. Spring 2027 references describe procedures "
        "and remain outside independent evaluation.", "",
        "| Topic | Selected sources |", "| --- | ---: |",
    ]
    for code, label in LABELS.items():
        parts.append(f"| {label} | {report['stages'].get(code, 0)} |")
    parts += [
        "", "## Findings by campus", "",
        "Each link opens the university source. Scope includes the relevant school, process or term when supplied. "
        "A general policy has no assumed semester. Check the university page before applying a rule to a new term.",
        "",
        "| Institution and source | Scope | Published evidence | Unresolved |",
        "| --- | --- | --- | --- |",
    ]
    for r in sorted(rows, key=lambda s: s["school"]):
        label = f"[{r['school']}]({r['url']})<br>{METHODS[r['method']]} · {LABELS[r['stage']]}"
        scope = f"{r['scope']}<br>_{r['locator']}_"
        parts.append(f"| {label} | {scope} | {r['evidence']} | {r['missing']} |")
    parts += [
        "", "## Reading the missing requests", "",
        f"- At [Chicago]({by_id['uchicago.edu']['url']}), a required section can be assigned outside a "
        "student’s bids. At [Princeton](" + by_id["princeton.edu"]["url"] + "), a student who never ranked "
        "seminars may still be assigned one. Counting completed registrations cannot recover first choices.",
        f"- [Vanderbilt]({by_id['vanderbilt.edu']['url']}) can retry the same student and stop at the first "
        f"blocking condition. [Irvine]({by_id['uci.edu']['url']}) can reject a time conflict before queue entry. "
        "Attempt totals and waitlist snapshots miss different parts of the process.",
        f"- [Florida]({by_id['ufl.edu']['url']}) can list a student already enrolled in the same course. "
        f"[Emory]({by_id['emory.edu']['url']}) allows a conditional swap. "
        "Counting registrations plus waitlist entries can count the same need twice.", "",
        "A campus assessment needs the original frozen requests for each eligible student, "
        "substitutes and linked components, unsuccessful transitions and final assignments. "
        "The same term’s verified resources and actual rules are also required.", "",
        "## Data and replay", "",
        "[Source notes](sources.json) are keyed by the project’s university domain. \x60title\x60 is a short "
        "reference label, \x60url\x60 is the university link and \x60locator\x60 identifies a heading, topic or page. "
        "\x60scope\x60 states the reviewed population. \x60stage\x60 is the primary topic shown above. "
        "\x60method\x60 separates direct page or PDF review from an indexed excerpt. \x60checked\x60 is the extraction day. "
        "\x60dated\x60 is an explicit full publication or revision date where recorded. "
        "\x60terms\x60 records semester-specific evidence or an explicitly dated procedure, with null for no "
        "specific term assigned. \x60evidence\x60 and \x60missing\x60 summarize what the page establishes and leaves open. "
        "The notes are original summaries. The university documents remain with their publishers.", "",
        "The offline replay checks a frozen digest of the notes, cohort membership, official hosts and source "
        "overlap. It adds stable source keys, bilingual school names and empty acceptance fields. "
        "Replaying these checks cannot detect later changes to a university page.", "",
        "\x60\x60\x60bash",
        "python -B -m university.provenance.registration_signals",
        "python -B -m unittest university.provenance.registration_signals.test_review",
        "\x60\x60\x60", "",
        "Use \x60--out <folder>\x60 on the first command to write a joined JSON file and this table.", "",
    ]
    return "\n".join(parts)
