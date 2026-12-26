"""Ann Arbor: independent undergraduate/control totals and separate teaching-load reference scopes."""
from __future__ import annotations

from collections import Counter
import csv
import io
import re
from urllib.parse import urlencode

from ..common import check, digest, get, source_record
from . import umich_enrollment as existing
from . import michigan_import as original
from .audit import cli, progress, read

FILE = "umich_audit.json"
URLS = {"card": "https://obp.umich.edu/wp-content/uploads/pubdata/mandatoryreports/Section_241_Report_Card_Fall_2026.pdf",
        "NCFD": existing.BASE + "STUDYFIELD.csv?" + urlencode({existing.ACADEMIC: "NCFD"}),
        "lecturers": "https://lsa.umich.edu/content/dam/lsa-site-assets/Applied%20Liberal%20Arts%20Course%20Workload%20Standards.pdf"}
TERMS = ["2024-fall", "2025-fall", "2026-fall"]
GROUPS = ["Undergraduate", "Graduate", "All"]
ORIGINS = ["In-state", "Out of state", "International", "Total"]
META = {
    "school_id": "umich.edu", "scope": "University of Michigan–Ann Arbor",
    "source": "Section 241a Performance Report Card dated 2026-10-08, pp.1–2. LSA workload standard separately.",
    "terms": TERMS, "counts": "Enrollment; geographic origins use the publisher's own labels, not citizenship.",
    "earlier_reference": existing.FILE,
    "limits": ["student identities", "year of study for NCFD", "major declaration status for study fields",
               "whether every selected row is inside the identical report universe", "faculty assignment or released time",
               "individual eligibility", "single workload standard for all units"],
}
COLUMNS = original.COLUMNS
ROWS_SHA = "d427e473fb06528d3393f10381d469de4b014246da926c7df352c36ad1c74343"
NCFD_SHA = "321aa888fb20c649ef903b2d3d39f6ba37337961cad58a51d6c950058e099745"


def numeric_rows(page):
    # Only three-column count rows with thousands separators. Layout checked against a raster of page 1.
    words = page.get_text("words")
    hits = [w for w in words if re.fullmatch(r"\d{1,2},\d{3}", w[4])]
    lines = []
    for w in sorted(hits, key=lambda r: r[1]):
        if not lines or w[1] - lines[-1][0][1] > 2:
            lines.append([])
        lines[-1].append(w)
    triplets = [sorted(line, key=lambda w: w[0]) for line in lines if len(line) == len(TERMS)]
    check(len(triplets) == 16, "Unexpected count rows")
    # The last row is medical + nonmedical employee counts for three different years.
    triplets = triplets[:-1]
    check(all(abs(line[i][2] - triplets[0][i][2]) < 3 for line in triplets for i in range(3)), "Column alignment")
    return [[int(w[4].replace(",", "")) for w in line] for line in triplets]


def text(page):
    return " ".join(page.get_text().split())


def card(doc):
    check(len(doc) == 2, "Expected two-page Performance Report Card")
    one, two = text(doc[0]), text(doc[1])
    check("10/8/2026" in one and "University of Michigan-Ann Arbor Performance Report Card" in one and
          "(a) Enrollment Fall 2024 Fall 2025 Fall 2026" in one and
          "(e) Geographic origins of students Fall 2024 Fall 2025 Fall 2026" in one and
          all(one.count(k) == 3 for k in ORIGINS[:3]) and
          "Student to faculty ratio Fall 2023 Fall 2024 Fall 2025 11 to 1 11 to 1 11 to 1" in one, "Card headings")
    check("Tenured and tenure-track faculty in most of the U-M Ann Arbor schools and colleges have a nominal 4-course teaching load" in two
          and "universal workload standard" in two and "complicated matter" in two, "Teaching policy")
    values = numeric_rows(doc[0])
    head = dict(zip(GROUPS, values[:3], strict=True))
    origins = {key: dict(zip(ORIGINS, values[3+4*i:7+4*i], strict=True)) for i, key in enumerate(GROUPS)}
    return {"terms": TERMS, "enrollment": head, "origins": origins,
            "student_to_faculty": {"fall_years": [2023, 2024, 2025], "ratios": [[11, 1]]*3},
            "tenured_tenure_track_most_schools": {"nominal_courses": 4, "period_as_stated": None,
                                                  "semester_split": None},
            "campus_wide_lecturer_standard": None}


def lecturers(doc):
    t = text(doc[0])
    check("Applied Liberal Arts/ University Courses Workload Standards" in t and
          "normal 100% teaching load for a Lecturer is six (6) courses per University Year" in t and
          "three (3) each during the fall and winter terms" in t and "does not apply to Term III" in t and
          "coordinating ten (10) or more sections" in t and "effective Fall 2021" in t, "LSA source")
    return {"scope": "LSA Applied Liberal Arts / University Courses, Lecturer, normal 100% load",
            "agreement_effective": "Fall 2021", "university_year": 6, "fall": 3, "winter": 3,
            "term_III": None, "coordination_example_min_sections": 10, "automatic_release": None}


def noncandidate(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    check(reader.fieldnames == existing.HEADERS["fields"], "Study-field columns")
    result = {y: {} for y in existing.YEARS}
    for row in reader:
        year, group, field, n = (row[k] for k in (existing.TERM, existing.SCHOOL, existing.FIELD, existing.COUNT))
        if year not in result:
            continue
        check(group.strip() and field.strip() and (group == "All") == (field == "All"), "NCFD field")
        part = result[year].setdefault(group, {})
        check(field not in part and n.isdigit() and int(n) > 0, "NCFD duplicate or invalid count")
        part[field] = int(n)
    return result


def refresh_noncandidate(facts, sources):
    raw = get(URLS["NCFD"], maximum=1_000_000)
    facts["NCFD"] = noncandidate(raw)
    sources["NCFD"] = source_record(URLS["NCFD"], raw, facts["NCFD"])


def collect():
    import pymupdf

    facts, sources = {}, {}
    for name, parse in (("card", card), ("lecturers", lecturers)):
        raw = get(URLS[name])
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            facts[name] = parse(doc)
        sources[name] = source_record(URLS[name], raw, facts[name])
    refresh_noncandidate(facts, sources)
    return {**META, "facts": facts, "sources": sources, "controls": controls(facts)}


def controls(f):
    p, load = f["card"], f["lecturers"]
    check(p["terms"] == TERMS and load["university_year"] == load["fall"] + load["winter"], "Terms or load reconciliation")
    frozen = existing.read(existing.FILE)
    official = {x["term"]: x for x in existing.validate(frozen)}
    out = []
    for j, term in enumerate(TERMS):
        for group in GROUPS:
            base = p["origins"][group]
            check(sum(base[k][j] for k in ORIGINS[:-1]) == base["Total"][j] == p["enrollment"][group][j],
                  "Origin totals " + group)
        for category in ORIGINS:
            u, g, a = (p["origins"][k][category][j] for k in GROUPS)
            check(u + g == a, "Geographic margins " + category)
        all_levels = p["enrollment"]["All"][j]
        check(official[term]["enrollment_all_levels"] == all_levels, "Independent registrar total")
        ug = p["enrollment"]["Undergraduate"][j]
        selected = official[term]["four_levels_sum"]
        year = existing.YEARS[j]
        cross = f["NCFD"][year]
        academic = frozen["facts"][year]["levels"]
        check({g: sum(v.values()) for g, v in cross.items()} == academic["NCFD"], "NCFD unit totals")
        ncfd = academic["NCFD"]["All"]
        check(ug-selected == ncfd and p["enrollment"]["Graduate"][j] ==
              sum(academic[k]["All"] for k in ("MASTER", "DOCTORATE", "GRAD-PROFESSIONAL")),
              "Unexpected undergraduate or graduate remainder")
        out.append({"term": term, "all_levels": all_levels, "undergraduate": ug,
                    "graduate": p["enrollment"]["Graduate"][j], "four_levels": selected,
                    "undergraduate_minus_four_levels": ug-selected, "NCFD": ncfd,
                    "NCFD_field_rows": sum(len(v) for g, v in cross.items() if g != "All"),
                    "NCFD_study_year": None})
    return out


def validate(d):
    f, sources = d["facts"], d["sources"]
    check(set(f) == set(sources) == set(URLS) and all(d[k] == v for k, v in META.items()), "Audit scope")
    for key in URLS:
        check(sources[key]["url"] == URLS[key] and sources[key]["selected_sha256"] == digest(f[key]), "Source " + key)
    summary = controls(f)
    check(summary == d["controls"], "Differences changed")
    return summary


def audited_denominators():
    yield from validate(read(FILE))


def ncfd_rows():
    """Fall 2026 only. Preserve NCFD, including explicit UNKNOWN and UNCLASSIFIED source labels."""
    report = read(FILE)
    validate(report)
    items = tuple(("NCFD", unit, field, value)
                  for unit, fields in sorted(report["facts"]["NCFD"]["FA 2026"].items()) if unit != "All"
                  for field, value in sorted(fields.items()))
    check(digest(items) == NCFD_SHA, "NCFD records changed")
    return items


def audit(records):
    """Independently validate combined fall margins. No degree status or person mapping is inferred."""
    standard, extra = [], []
    for row in records:
        check(type(row) in (list, tuple) and len(row) == 4 and type(row[3]) is int and row[3] > 0
              and all(type(k) is str and k.strip() and k != "All" for k in row[:3]), "Malformed margin")
        (extra if row[0] == "NCFD" else standard).append(tuple(row))
    original.verify(standard)
    extra.sort()
    check(tuple(extra) == ncfd_rows(), "Wrong NCFD composition")
    ranking = {k: i for i, k in enumerate(original.TOTALS)}
    canonical = sorted(standard, key=lambda r: (ranking[r[0]], r[1], r[2])) + extra
    check(digest(canonical) == ROWS_SHA, "Unexpected combined signature")
    by_level = Counter()
    for k, _, _, n in canonical:
        by_level[k] += n
    control = list(audited_denominators())[-1]
    check(sum(by_level.values()) == control["undergraduate"] == 36945, "Wrong aggregate")
    return {**control, "school_id": "umich.edu", "group_rows": len(canonical), "by_level": dict(by_level),
            "canonical_rows_sha256": ROWS_SHA, "joint_course_requests_observed": False}


def verify(records):
    audit(records)
    return True


def rows():
    """Extended FA 2026 marginal calibration. Never add these to the four-level extract a second time."""
    records = original.rows() + ncfd_rows()
    verify(records)
    return records


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "umich_performance_card_enrollment_control", FILE,
                        "aggregate_differences_not_assigned_to_any_academic_level_or_major")


if __name__ == "__main__":
    cli(FILE, validate, collect)
