"""Render the historical admissions evidence with separate scope and source dates."""

from .eligibility import HERE, load, population, study_subset, summarize

DOC = HERE / "ELIGIBILITY.md"
LABELS = ["Computer science", "Economics", "Finance or proxy", "Mechanical engineering", "Nursing"]
GROUPS = {"2019": "2019 · Table 1", "2022": "2022 · Table A-1"}


def report(x):
    y, study = x["results"]["panels"], x["results"]["study"]
    records, policies = x["register_sources"], x["policy_sources"]
    schools = {s["domain"]: s["en"] for s in population()}
    lines = [
        "# Who can declare a major?",
        "",
        f"Evidence checked {x['checked']}. A published rule can identify a question to ask about "
        "eligibility. Applying a rule requires a matching cohort and program, a date of effect "
        "and an individual decision or the facts supporting it. This review changes no course "
        "constraints and yields no university feasibility percentage.",
        "",
        "## Historical comparison across 39 project schools",
        "",
        f"The [December 2024 working paper]({x['author_pdf']}) *College Major Restrictions and "
        "Student Stratification* compares two groups. Table 1 on PDF page 41 covers the authors’ "
        "25 public universities plus Cornell. Fourteen match the project. Table A-1 on page 112 "
        "covers 25 private universities, all in the project. Matching uses names and campus "
        "identifiers against the project's own population. The surveys differ in composition "
        "and date. Comparing them cannot establish a time trend or a causal difference between sectors.",
        "",
        "| Source | Matched schools | Fields offered / screened | Marked / offered | "
        "Grade | Application | Both | Direct entry | Schools with a mark |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for year, panel in y.items():
        s = summarize(panel)
        lines.append(f"| {GROUPS[year]} | {s['campuses']} | {s['offered']} / {s['slots']} | "
                     f"{s['marked']} / {s['offered']} | {s['grade']} | {s['application']} | "
                     f"{s['both']} | {s['direct']} | {s['any_mark']} |")
    lines += [
        "",
        "The unit is a school–field pair. Grade and application columns include their overlap. "
        "Subtract Both once and add direct entry to recover Marked. A mark indicates a specified "
        "course-grade threshold, a successful internal application or a high-school admission route. "
        "An unmarked field may still have requirements. Both tables omit lower thresholds and "
        "permit business-related substitutes where the finance field is unavailable.",
        "",
        "| Field | 2019 marked / offered | 2022 marked / offered |",
        "|---|---:|---:|",
    ]
    for i, field in enumerate(LABELS):
        cells = []
        for yr in ("2019", "2022"):
            v = y[yr]["fields"][i]
            cells.append(f"{sum(v[2:])} / {sum(v[1:])}")
        lines.append("| " + " | ".join([field] + cells) + " |")
    lines += [
        "",
        "## What was observed in the underlying UC study?",
        "",
        "The same paper describes four separate freshman-entry cohort series on PDF pages "
        "12–13 and 60–61. The administrative histories include enrolled courses and grades. "
        "Some later withdrawals remain visible. Early failed attempts and all requests were "
        "not established by those histories. In some campus-years, the study approximated "
        "transfer status from age. This does not supply an individual eligibility decision.",
        "",
        "Table 4 on PDF page 44 gives the following audit. Its note imposes at least 20 "
        "freshman students per major-year in the estimation sample. The note refers to major-year "
        "observations while the prose discusses students and a much smaller count of cohort pairs. "
        "The table’s observation label is preserved without treating its counts as distinct people. "
        "Events are introductions of restrictions.",
        "",
        "| Campus | Cohorts | In project | Events | Reported observations | Retained | Difference |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for school, years, row in zip(x["study_order"][1:], x["cohorts"], study[1:]):
        events, n, retained = row
        mark = "Yes" if school in schools else "No"
        lines.append(f"| {school} | {years[0]}–{years[1]} | {mark} | {events} | "
                     f"{n:,} | {retained:,} | {n-retained:,} |")
    for label, (events, n, retained) in (("Published total", study[0]),
                                         ("Project subset", study_subset(x))):
        lines.append(f"| **{label}** | | | **{events}** | **{n:,}** | "
                     f"**{retained:,}** | **{n-retained:,}** |")
    bc, bu = policies["bc.edu"], policies["bu.edu"]
    lines += [
        "",
        "Use the published event counts directly. The longitudinal description on page 13 "
        "excludes thresholds at or below 2.5 while the Table 3 note on page 43 says below 2.5 "
        "and the table shows some 2.5 rules. This discrepancy prevents an unambiguous "
        "reconstruction from the numerical cutoff alone.",
        "",
        f"Berkeley’s [project page]({records['project']}) distinguishes public and restricted "
        f"collections. Its [public register inventory]({records['registers']}) ends in 1946 "
        "for both Berkeley and Davis. Their study cohorts start in 1975 and 1980. "
        f"The [catalog inventory]({records['catalogs']}) extends through 2011 and 2016 for "
        "those schools respectively. Historical offerings and descriptions cannot recover "
        "the student histories, rejected requests or available room and instructor alternatives. "
        "Only collection descriptions were inspected. No individual registers were retrieved.",
        "",
        "## Two additional schools outside those comparison tables",
        "",
        "The following official pages address internal school transfers. They are excluded "
        "from every historical table total and carry the review date above.",
        "",
        f"- **Boston College.** The [Carroll FAQ]({bc['url']}) describes one opportunity by "
        "May 1 of freshman year for entry the following fall. A minimum GPA of "
        f"{bc['gpa_hundredths']/100:.1f}, economics coursework and no academic deficiencies "
        f"are required. A lottery admits at most {bc['cap_per_class']} per class year. "
        "That cap cannot be used as a course limit or a count of accepted students.",
        f"- **Boston University.** The [Questrom policy]({bu['url']}) applies to entrants from "
        f"fall 2025 onward. It calls for an information session, {bu['course_groups']} course "
        f"groups with at least {bu['minimum_c_count']} grades of C or higher and a floor of "
        f"C− on the remaining grade, GPA of at least {bu['gpa_hundredths']/100:.2f}, resolved "
        "incompletes and an application. A non-Questrom student needs a completed full-time "
        "term before taking SM 131. This sequencing rule illustrates why a target degree "
        "alone cannot establish access in a particular term.",
        "",
        "## Campus audit",
        "",
        "Each row below summarizes five historical fields. Grade only, apply only, both "
        "and direct are mutually exclusive here. A dash in the source is counted as unmarked. "
        "The paper’s 2019 and 2022 observations provide no evidence about later policy revisions.",
        "",
        "| School | Source year | Unavailable | Unmarked | Grade only | Apply only | Both | Direct |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for year, panel in y.items():
        for key, vals in sorted(panel["campuses"].items(), key=lambda kv: schools[kv[0]]):
            lines.append(f"| {schools[key]} | {year} | " + " | ".join(map(str, vals)) + " |")
    lines += [
        "",
        "## Reproduction",
        "",
        "The local audit checks the project roster, all row and column totals, and the study "
        "subtotal. The last command optionally retrieves the pinned author paper, checks its "
        "hash and regenerates all counts using PyMuPDF. The two transfer policies and collection "
        "descriptions were reviewed manually at the linked sources.",
        "",
        "~~~sh",
        "python -m university.provenance.empirical_requests.eligibility_report",
        "python -m pytest -q university/provenance/empirical_requests/test_eligibility.py",
        "python -m university.provenance.empirical_requests.eligibility_check --fetch",
        "~~~",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    DOC.write_text(report(load()), encoding="utf8", newline="\n")
