"""Fall 2026 Vanderbilt reporting boundaries. Never use a reporting transfer as a course seat."""

from __future__ import annotations

from collections import Counter
import re

from ..common import check, digest, get, read as common_read, source_record
from .audit import cli, progress, read

FILE = "vanderbilt_flow.json"
URL = ("https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/299/2026/10/06220636/"
       "2026_Fall_Enrollment_Report.pdf")
TERM = "Fall 2026"
AS, BL, CC, EN, PE = ("Arts and Science", "Blair", "Connected Computing", "Engineering", "Peabody")
DUS = "D.U.S."
SCHOOLS = {
    AS: (14, "College of Arts & Science"), BL: (15, "Blair School of Music"),
    CC: (16, "College of Connected Computing"), EN: (17, "School of Engineering"), PE: (25, "Peabody College")
}
PAGES = (1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 14, 15, 16, 17, 19, 25)
EXCHANGE = "Exchange/Overseas Program"
HOME = (AS, BL, EN, PE)
LEVELS = ("Freshmen New Freshmen*", "Other Freshmen**", "Sophomore", "Junior", "Senior")
D = r"(?:\d{1,3}(?:,\d{3})*)"
TRIPLE = rf"({D}) ({D}) ({D})(?![\d,])"


def _int(s):
    return int(s.replace(",", ""))


def _triple(groups):
    x, y, count = map(_int, groups)
    check(x + y == count, "Aggregate check")
    return count


def _one(s, label):
    hits = re.findall(re.escape(label) + " " + TRIPLE, s)
    check(len(hits) == 1, "Expected one " + label)
    return _triple(hits[0])


def _pair(s, label):
    hits = re.findall(re.escape(label) + " " + TRIPLE + rf" ({D}) -?\d+\.\d+%", s)
    check(len(hits) == 1, "Current and prior " + label)
    return [_triple(hits[0][:3]), _int(hits[0][3])]


def _nine(s):
    v = list(map(_int, s.split()))
    check(len(v) == 9 and all(v[i] + v[i+1] == v[i+2] for i in (0, 3, 6)) and
          all(v[i]+v[i+3] == v[i+6] for i in range(3)), "Two subtotals and total")
    return v[2::3]


def _degree(p):
    check("Non-Duplicated Count by Student School / Degree" in p, "Degree scope")
    degree = {}
    start = p.split("School Men Women Total Men Women Total Men Women Total ", 1)[1]
    # Each degree row in this block has three 3-column groups. Keep only the undergraduate totals.
    pattern = rf"(.+?) ((?:{D} ){{8}}{D})(?: |$)"
    unit = None
    for label, s in re.findall(pattern, start):
        if label == "Total":
            degree["Total"] = _nine(s)[0]
            continue
        v = _nine(s)
        if v[0] == 0:
            continue
        for u in (*SCHOOLS, DUS):
            if label.startswith(u+" "):
                unit = u
                label = label[len(u)+1:]
                break
        check(unit is not None and (label.startswith("B.") or label == "Non-Degree") and
              label not in degree.setdefault(unit, {}), "Undergraduate degree scope")
        degree[unit][label] = v[0]
    return degree


def _parse_load(p, fte):
    check("Full-Time and Part-Time by Academic Load" in p and "Unduplicated Count of Student Load by Primary Career"
          in fte and "Part Time FTE (Equivalent to 1/3)" in fte, "Student load definitions")
    ug = p.split("Men Women Total Men Women Total Men Women Total ", 1)[1].split(" Graduate,", 1)[0]
    labels = [AS, EXCHANGE, BL, EXCHANGE, CC, "D.U.S. DUS Students", EN, EXCHANGE, PE, EXCHANGE, "Total"]
    records = re.findall(rf"(.+?) ((?:{D} ){{8}}{D})(?: |$)", ug)
    check([label for label, counts in records] == labels, "Undergraduate load table")
    study, away = {}, {}
    previous = None
    for label, s in records:
        if label == EXCHANGE:
            away[previous] = _nine(s)
        else:
            previous = DUS if label.startswith(DUS) else label
            study[previous] = _nine(s)
    row = re.search(rf"Undergraduate equivalent enrollment ((?:{D} ){{3}}{D}) Graduate", fte)
    check(row, "Undergraduate FTE")
    return {"academic_load": study, "academic_load_exchange": away, "primary_career": list(map(_int, row[1].split()))}


def _admit(p, category):
    check("New "+category in p and "who entered in the summer as well as the fall" in p, "Admit scope")
    title = "Total New Freshman" if category == "Freshman Class" else "Total New Transfers"
    left, right = p.split("Recapitulation by Admit Term")
    check(_one(left, title) == _one(right, title), "Admit totals")
    expected = HOME if category != "Intra-University Transfers" else (AS, CC, EN, PE)
    by_school = {u: _one(left, u) for u in expected}
    terms = {}
    current = None
    names = "|".join(map(re.escape, expected))
    section = right.split("Men Women Total ", 1)[1].split(" "+title)[0]
    pattern = rf"(?:(?P<school>{names}) )?(Summer|Fall|Spring) {TRIPLE}(?: |$)"
    while section:
        item = re.match(pattern, section)
        check(item, "Admit rows")
        if item[1] is not None:
            current = item[1]
        check(current and item[2] not in terms.setdefault(current, {}), "Unresolved school or repeated season")
        terms[current][item[2]] = _triple(item.groups()[2:])
        section = section[item.end():]
    return {"by_school": by_school, "by_admit_term": terms, "total": _one(left, title)}


def _extract(p):
    for n in PAGES:
        check(f"Vanderbilt University Page {n} Office" in p[n] and
              "Term: 2026-2027 Year; 2026 Fall Report Date: 09/23/2026" in p[n], "Period or page")
    a, t = p[1].split("Recapitulation by Academic Time Status", 1)
    summary = {u: _pair(a, full.replace("&", "and")+" Undergraduate") for u, (_, full) in SCHOOLS.items()}
    summary[DUS] = _pair(a, "DUS Students")
    summary["undergraduate"] = _pair(t.split("Recapitulation by Career")[1], "Undergraduate")
    transient = {u: _pair(a.split(SCHOOLS[u][1].replace("&", "and")+" Undergraduate ", 1)[1].split(
        {AS: "Blair School", EN: "College of Connected"}[u], 1)[0], "Transient Students") for u in (AS, EN)}
    total = t.split("Recapitulation by Campus")[1]
    all_headcounts = {"reported": _one(total, "Total"), "unduplicated": _one(a, "Unduplicated Total")}
    teaching, recap = p[2].split("Career Enrollment Category", 1)
    check("reflect redistribution by teaching school" in recap and "Non-Duplicated Count by Teaching" in teaching,
          "Teaching school attribution")
    ordinary = {u: _one(teaching, u+" Undergraduate") for u in SCHOOLS}
    ordinary[DUS] = _one(teaching, "D.U.S. DUS Students")
    teaching_block = teaching.split(AS+" Undergraduate", 1)[1].split(BL+" Undergraduate", 1)[0]
    check(teaching.count(EXCHANGE) == 1, "Multiple exchange receiving units")
    attributed = {AS: _one(teaching_block, EXCHANGE)}
    classified = recap.split("Graduate Graduate Students", 1)[0]
    careers = {k: _one(classified, k) for k in ("Undergraduate Undergraduate", EXCHANGE, "DUS Students", "Total")}
    abroad = p[10]
    check("A&S BLR ENG GPC Total" in abroad and "Unduplicated Headcounts" in abroad, "Exchange order")
    v = [int(x) for x in abroad.rsplit(" Total ", 1)[1].split()]
    check(len(v) == 5, "Exchange table")
    away = {u: _pair(p[SCHOOLS[u][0]], EXCHANGE) for u in HOME}
    school_rows = {}
    for unit, (page, full) in SCHOOLS.items():
        text = p[page]
        check(full + " Enrollment Report" in text and "previously enrolled undergraduates" in text, "School page")
        selected = ("Sophomore", "Junior") if unit == CC else LEVELS
        school_rows[unit] = {k: _pair(text, k) for k in selected}
    extra = {
        "full_time_others": _one(p[19], "Full-Time Others"),
        "part_time_pre_freshmen": _one(p[19], "Part-Time Pre-Freshmen"),
        "part_time_transients": _one(p[19], "Transients"),
        "part_time_others": _one(p[19].split("Transients")[1], "Others"),
        "total": _one(p[19], "Grand Total"),
    }
    nyc = {u: _pair(p[9], u)[0] for u in HOME}
    nyc["Total"] = _pair(p[9], "Total")[0]
    return {"pages": list(PAGES), "date": "2026-09-23", "school_summary": summary, "transient": transient,
            "all_career_counts": all_headcounts, "academic_class": school_rows, "unclassified_studies": extra,
            "ordinary_by_teaching_school": ordinary, "exchange_by_teaching_school": attributed,
            "nonduplicated_career": careers, "degrees": _degree(p[3]),
            **_parse_load(p[4], p[5]), "exchange_by_enrollment_school": away,
            "exchange_unduplicated": dict(zip((*HOME, "Total"), v)), "nyc_separate": nyc,
            "new_freshmen": _admit(p[11], "Freshman Class"),
            "external_transfers": _admit(p[12], "Extra-University Transfers"),
            "internal_transfers": _admit(p[13], "Intra-University Transfers")}


def collect():
    import pymupdf
    raw = get(URL)
    check(raw.startswith(b"%PDF-"), "Expected registrar PDF")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        facts = _extract({n: " ".join(doc[n-1].get_text().split()) for n in PAGES})
    return {"school_id": "vanderbilt.edu", "facts": facts, "sources": {"report": source_record(URL, raw, facts)}}

def _validate_current(f):
    totals = f["school_summary"]
    check(set(totals) == {*SCHOOLS, DUS, "undergraduate"} and set(f["academic_class"]) == set(SCHOOLS),
          "School list")
    check(f["all_career_counts"] == {"reported": 13893, "unduplicated": 13813}, "University totals")
    x = f["exchange_unduplicated"]
    check(set(x) == {*HOME, "Total"} and sum(x[u] for u in HOME) == x["Total"] == 69 and
          f["exchange_by_teaching_school"] == {AS: x["Total"]}, "Exchange reassignment")
    check(set(f["exchange_by_enrollment_school"]) == set(f["academic_load_exchange"]) == set(HOME),
          "Exchange schools")
    check(set(f["degrees"]) == set(f["academic_load"]) == {*SCHOOLS, DUS, "Total"}
          and set(f["ordinary_by_teaching_school"]) == {*SCHOOLS, DUS}, "Publication dimensions")
    for u in (*SCHOOLS, DUS):
        n = totals[u][0]
        if u in HOME:
            check(x[u] == f["exchange_by_enrollment_school"][u][0] == f["academic_load_exchange"][u][2],
                  "Exchange by school")
        if u in SCHOOLS:
            g = f["academic_class"][u]
            check(set(g) == ({"Junior", "Sophomore"} if u == CC else set(LEVELS)) and
                  [sum(v[i] for v in g.values()) for i in (0, 1)] == totals[u], "Academic classification")
        check(n == f["ordinary_by_teaching_school"][u] == f["academic_load"][u][2], "Teaching school")
        check(n + x.get(u, 0) == sum(f["degrees"][u].values()), "Degree vs. school plus exchange")
    a = f["unclassified_studies"]
    check([a["full_time_others"], a["part_time_pre_freshmen"] + a["part_time_transients"] + a["part_time_others"],
           a["total"]] == f["academic_load"][DUS], "DUS full/part-time totals")
    main, total = sum(totals[u][0] for u in SCHOOLS), totals["undergraduate"][0]
    c = f["nonduplicated_career"]
    check(main == c["Undergraduate Undergraduate"] == 7440 and c["DUS Students"] == a["total"] == 7
          and c[EXCHANGE] == x["Total"] and main + x["Total"] + a["total"] == c["Total"] ==
          f["degrees"]["Total"] == total == 7516, "Unduplicated undergraduate boundary")
    loads = list(f["academic_load_exchange"].values()) + [f["academic_load"][u] for u in (*SCHOOLS, DUS)]
    check(all(n + m == count for n, m, count in loads) and
          [sum(v[i] for v in loads) for i in (0, 1, 2)] == f["academic_load"]["Total"] == [7435, 81, total],
          "Academic load full/part time")
    ft, pt, pt_equiv, fte = f["primary_career"]
    check(ft + pt == total and (pt + 1)//3 == pt_equiv and ft + pt_equiv == fte == 7485
          and ft - f["academic_load"]["Total"][0] == 34, "Primary career vs. academic load")
    check(sum(f["nyc_separate"][u] for u in HOME) == f["nyc_separate"]["Total"] == 87, "NYC separate")
    for key, expected in (("new_freshmen", 1655), ("external_transfers", 440), ("internal_transfers", 266)):
        r = f[key]
        check({u: sum(v.values()) for u, v in r["by_admit_term"].items()} == r["by_school"] and
              sum(r["by_school"].values()) == r["total"] == expected, "Admit totals")
    check({u: f["academic_class"][u][LEVELS[0]][0] for u in HOME} == f["new_freshmen"]["by_school"],
          "New freshmen")
    check(f["internal_transfers"]["by_admit_term"][PE].get("Spring") == 4,
          "Printed Spring row conflicts with heading")


def _validate_prior(f):
    old = next(t for t in common_read("../detail.json") if t["school_id"] == "vanderbilt.edu")
    check(old["term"] == "Fall 2025", "Prior report year")
    panels = old["panels"]
    totals = f["school_summary"]
    for unit in HOME:
        panel = panels[SCHOOLS[unit][1]]
        check(panel["rows"] == {k: [v[1]] for k, v in f["academic_class"][unit].items()}
              and panel["total"] == [totals[unit][1]], "Previous-year table")
    check(totals[CC][1] == 0 and set(f["transient"]) == {AS, EN}
          and sum(v[0] for v in f["transient"].values()) == 0, "Changed school and transient scope")
    other = panels["summary"]["rows"]
    check([sum(v[1] for v in f["exchange_by_enrollment_school"].values())] == other[EXCHANGE]
          and [sum(v[1] for v in f["transient"].values())] == other["Transient Students"]
          and [totals[DUS][1]] == other["DUS Students"] and
          [totals["undergraduate"][1]] == panels["summary"]["total"] == [7366], "Prior-year extra groups")


def validate(d):
    f = d["facts"]
    s = d["sources"]["report"]
    check(d["school_id"] == "vanderbilt.edu" and f["date"] == "2026-09-23" and f["pages"] == list(PAGES)
          and s["url"] == URL and s["selected_sha256"] == digest(f), "Vanderbilt source")
    _validate_current(f)
    _validate_prior(f)
    e = f["exchange_unduplicated"]
    return [{"term": TERM, "unduplicated_ug": f["degrees"]["Total"], "five_school_standing": sum(
        f["school_summary"][u][0] for u in SCHOOLS), "exchange_standing_unknown": e["Total"],
        "dus_standing_unknown": f["school_summary"][DUS][0], "reassigned_exchange_attribution": e["Total"]-e[AS],
        "internal_transfers": f["internal_transfers"]["total"], "origin_to_major_pairs": None,
        "course_enrollment_edges": None, "primary_career_fte": f["primary_career"][3],
        "primary_career_ft_minus_academic_load_ft": f["primary_career"][0] - f["academic_load"]["Total"][0]}]


def _load():
    d = read(FILE)
    validate(d)
    return d["facts"]


def rows():
    """(enrollment_school, population, published_standing_or_None, count). Each UG counted once."""
    f = _load()
    records = [(u, "Undergraduate", label, counts[0]) for u in SCHOOLS
               for label, counts in f["academic_class"][u].items()]
    records += [(u, EXCHANGE, None, f["exchange_unduplicated"][u]) for u in HOME]
    return records + [(DUS, "DUS Students", None, f["unclassified_studies"]["total"])]


def exchange_map():
    """The unique school attribution implied by all 69 exchange records being counted under A&S."""
    f = _load()
    return [(u, AS, f["exchange_unduplicated"][u]) for u in HOME]


def admit_rows(category):
    """Admissions table tags are separate, potentially overlapping views of census records."""
    check(category in ("new_freshmen", "external_transfers", "internal_transfers"), "Admit category")
    return [(unit, term, n) for unit, totals in _load()[category]["by_admit_term"].items()
            for term, n in totals.items()]


def compare_exchange(cells):
    """Test only the reporting map, never teaching volume or instruction received."""
    expected = {(u, t): n for u, t, n in exchange_map()}
    observed = Counter()
    for u, t, n in cells:
        check(u in (*SCHOOLS, None) and t in (*SCHOOLS, None) and (u, t) not in observed and
              type(n) is int and n >= 0, "Invalid or duplicate cell")
        observed[u, t] = n
    return {"published": sum(expected.values()), "reported": sum(observed.values()),
            "unknown_unit": sum(n for k, n in observed.items() if None in k),
            "absolute_cell_difference": sum(abs(observed[k] - expected.get(k, 0))
                                            for k in set(observed) | set(expected)),
            "course_feasibility": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "vanderbilt_academic_class_and_exchange_attribution", FILE,
                        "aggregate_teaching_school_reassignment_no_course_pairs_or_transfer_origins")


if __name__ == "__main__":
    cli(FILE, validate, collect)
