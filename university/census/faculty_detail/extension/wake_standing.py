"""Wake Forest registrar: standing × entry status × time basis. No individual records."""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import re
import time

from ..common import check, digest, get, read as read_detail, source_record
from .audit import cli, progress, read

FILE = "wake_standing.json"
ROOT = "https://prod.wp.cdn.aws.wfu.edu/sites/120/"
BULLETIN = "https://bulletin.wfu.edu/undergraduate/procedures/advising-registration/"
SOURCES = {
    "Fall 2024": ("2024/10/Enrollment-Report-Web-Fall-2024.pdf", "October 1, 2024"),
    "Spring 2025": ("2026/03/Enrollment-Report-Web-Spring-2025rev.pdf", "February 19, 2025"),
    "Fall 2025": ("2025/10/Enrollment-Report-Web-Fall-2025-2.pdf", "September 30, 2025"),
    "Spring 2026": ("2026/03/Enrollment-Report-Web-Spring-2026.pdf", "February 18, 2026"),
    "Fall 2026": ("2026/10/Enrollment-Report-Web-Fall-2026.pdf", "September 30, 2026"),
}
LEVELS = ("First Year", "Sophomores", "Juniors", "Seniors")
BASIS = ("Full Time", "Part Time")
SUPPLEMENT = "Post Baccalaureate"
MISSING = "Unclassified"
DEFAULT = "Fall 2026"
COLUMNS = [*BASIS, "TOTAL", "FTE-FT", "FTE-PT", "FTE-TOTAL"]
POLICY = {"edition": None, "earned_hours_minima": {"Sophomores": 25, "Juniors": 55, "Seniors": 87},
          "semester_credit_hours": {"full_time_min": 12, "normal": 15, "college_business_without_permission_max": 17},
          "part_time_requires_permission": True, "business_outside_major_consent_and_seats": True}


def _extra(term):
    return MISSING if term in ("Fall 2024", "Fall 2025") else SUPPLEMENT


def _rule(raw):
    from bs4 import BeautifulSoup
    s = " ".join(BeautifulSoup(raw, "html.parser").get_text(" ").split())
    for label, hours in (("Sophomore", 25), ("Junior", 55), ("Senior", 87)):
        check(f"{label}—completion of no fewer than {hours} hours toward a degree" in s, "Standing rule")
    for phrase in ("Twelve hours per semester constitute minimum full-time enrollment for undergraduates",
                   "The normal load for a full-time undergraduate student is 15 credit hours per semester",
                   "in the College and in the School of Business without permission is 17",
                   "Non-business or non-accounting majors wishing to take courses in the School of Business",
                   "have permission of the instructor. Enrollment in the course is subject to space availability",
                   "without specific permission from the Office of Academic Advising by the last day to add a class"):
        check(phrase in s, "WFU credit or permission rule")
    return POLICY


def _triplet(s):
    v = list(map(int, s.split()))
    check(len(v) == 9, "Expected three sets of totals")
    for i in range(3):
        check(v[i]+v[i+3] == v[i+6], "Full and part time columns")
    # Only publish original totals, not the demographic columns.
    return v[2::3], [v[i+2] - v[i] - v[i+1] for i in (0, 3, 6)]


def _parse(p, q, term):
    date = SOURCES[term][1]
    for s in (p, q):
        check(date in s and term in s and "OFFICIAL COUNTS" in s and
              re.search(r"Auditors are not in(?:cl|lc)uded in counts", s), "Period or scope")
    check("Full Time Part Time TOTAL FTE-FT FTE-PT FTE-TOTAL" in p, "FTE columns")
    check("Men Women TOTAL Men Women TOTAL Men Women TOTAL" in q, "Total placement")
    categories = [*LEVELS, _extra(term), "* UG TOTAL"]
    top = p.split("Graduate", 1)[0]
    bottom = q.split("Graduate", 1)[0]
    a, b = {}, {}
    for label in categories:
        match = re.search(re.escape(label) + r" ((?:\d+ ){3}(?:[\d.]+ ){2}[\d.]+)(?![\d.])", top)
        check(match, "UG FTE " + label)
        values = match[1].split()
        a[label] = [*map(int, values[:3]), *values[3:]]
    rows = {}
    for current, nxt in zip(LEVELS, categories[1:]):
        next_label = "Post Bacalaureate" if nxt == SUPPLEMENT and term == "Spring 2026" else nxt
        block = bottom.split(current+" ", 1)[1].split(" "+next_label, 1)[0].strip()
        entries = re.findall(r"(Continuing/Readmits|Continuing/Returning|New|Transfers|Total) ((?:\d+ ){8}\d+)", block)
        check(len(entries) >= 2 and " ".join(k+" "+s for k, s in entries) == block and
              len(set(k for k, _ in entries)) == len(entries) and entries[-1][0] == "Total", "Entry status")
        rows[current] = {k: _triplet(v)[0] for k, v in entries[:-1]}
        b[current] = _triplet(entries[-1][1])[0]
    label = "Post Bacalaureate" if term == "Spring 2026" else _extra(term)
    m = re.search(label + r" ([\d ]+)\s*\* ?UG (?:College Total|TOTAL) ((?:\d+ ){8}\d+)", bottom)
    check(m, "Post-baccalaureate or unclassified")
    if term == "Spring 2026":
        # Two blank demographic cells in the PDF. The FT, PT and grand totals all explicitly show 0.
        check(m[1].strip().split() == ["0"]*7, "Spring 2026 extra row layout changed")
        b[SUPPLEMENT] = [0, 0, 0]
    else:
        b[label] = _triplet(m[1])[0]
    b["* UG TOTAL"], gaps = _triplet(m[2])
    notes = [re.search(r"College total includes (\d+) (WFU (?:Study )?Abroad) & (\d+) "
                       r"(Affiliate Study Abroad|Non WFU (?:Affiliate Abroad|Abroad Students))", s) for s in (p, q)]
    check(all(notes) and notes[0].groups() == notes[1].groups(), "Study abroad wording or total")
    x = notes[0]
    return {"pages": [1, 2], "date": date, "class_and_fte": a, "p2_class": b,
            "entry_subrows": rows, "p2_ug_total_minus_two_subcolumns": gaps,
            "included_abroad": {x[2]: int(x[1]), x[4]: int(x[3])}}


def collect():
    import pymupdf
    d = {"school_id": "wfu.edu", "columns": COLUMNS, "facts": {}, "sources": {}}
    for term, (path, _) in SOURCES.items():
        if d["facts"]:
            time.sleep(1)
        url = ROOT + path
        raw = get(url)
        check(raw.startswith(b"%PDF-"), "Expected registrar report")
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            check(len(doc) == 2, "Registrar report pages")
            p, q = (" ".join(page.get_text().split()) for page in doc)
        facts = _parse(p, q, term)
        d["facts"][term] = facts
        d["sources"][term] = source_record(url, raw, facts)
    h = get(BULLETIN)
    d["separate_policy"] = _rule(h)
    d["sources"]["bulletin"] = source_record(BULLETIN, h, d["separate_policy"])
    return d


def _controls():
    def report(name):
        return next(r for r in read_detail("../"+name+".json") if r["school_id"] == "wfu.edu")
    ipeds, cds, old = map(report, ("institutions", "cds", "detail"))
    check(ipeds["enrollment_year"] == 2024 and cds["edition"] == "2025–26" and
          old["term"] == "Fall 2025", "Frozen controls")
    return {term: [r["undergraduates"+x] for x in ("_full_time", "_part_time", "")]
            for term, r in (("Fall 2024", ipeds), ("Fall 2025", cds))}, old


def _validate_rows(facts, term):
    a, b, sub = (facts[k] for k in ("class_and_fte", "p2_class", "entry_subrows"))
    extra = _extra(term)
    labels = [*LEVELS, extra]
    check(set(a) == set(b) == {*labels, "* UG TOTAL"} and set(sub) == set(LEVELS), "Level coverage")
    for label, v in a.items():
        check(len(v) == 6 and all(type(n) is int and n >= 0 for n in v[:3]) and
              all(isinstance(n, str) and re.fullmatch(r"\d+(?:\.\d+)?", n) for n in v[3:]), "FTE data type")
        check(v[:3] == b[label] and v[0]+v[1] == v[2], "Headcount by level")
        x, y, total = map(Fraction, v[3:])
        check(x == v[0] and 0 <= y <= v[1] and x+y == total, "FTE sum")
    for i in range(6):
        check(sum(Fraction(a[level][i]) for level in labels) == Fraction(a["* UG TOTAL"][i]), "UG grand total")
    for level, parts in sub.items():
        returning = "Continuing/Readmits" if term.startswith("Fall") else "Continuing/Returning"
        check(returning in parts and set(parts) <= {returning, "New", "Transfers"}, "Published entry rows")
        for v in parts.values():
            check(len(v) == 3 and all(type(n) is int and n >= 0 for n in v) and v[0]+v[1] == v[2], "Entry headcount")
        check([sum(v[i] for v in parts.values()) for i in range(3)] == b[level], "Entry sum")
    check(facts["p2_ug_total_minus_two_subcolumns"] == ([1, 1, 2] if term == "Fall 2024" else [0, 0, 0]),
          "Displayed subcolumns do not fully classify counts")
    check(len(facts["included_abroad"]) == 2 and all(type(n) is int and 0 < n <= b["* UG TOTAL"][2]
          for n in facts["included_abroad"].values()), "Study abroad")
    return a


def validate(d):
    check(d["school_id"] == "wfu.edu" and d["columns"] == COLUMNS and set(d["facts"]) == set(SOURCES) and
          set(d["sources"]) == {*SOURCES, "bulletin"}, "Terms")
    s = d["sources"]["bulletin"]
    check(d["separate_policy"] == POLICY and s["url"] == BULLETIN and
          s["selected_sha256"] == digest(POLICY), "Separate standing bulletin")
    totals, old = _controls()
    out = []
    for term, (path, date) in SOURCES.items():
        f, s = d["facts"][term], d["sources"][term]
        check(f["pages"] == [1, 2] and f["date"] == date and s["url"] == ROOT + path and
              s["selected_sha256"] == digest(f), "Wake Forest source " + term)
        a = _validate_rows(f, term)
        ug = a["* UG TOTAL"]
        if term == "Fall 2025":
            prior = old["panels"]["class"]
            check(ug[:3] == prior["total"] and {k: a[k][:3] for k in (*LEVELS, _extra(term))} == prior["rows"],
                  "Prior class panel")
        delta = [ug[i]-totals[term][i] for i in range(3)] if term in totals else None
        expected = {"Fall 2024": [-1, 1, 0], "Fall 2025": [0, 0, 0]}.get(term)
        check(delta == expected, "Independent control discrepancy")
        sub = f["entry_subrows"]
        out.append({"term": term, "ug_report_total": ug[2], "ug_report_fte": ug[5],
                    "four_standings": sum(a[level][2] for level in LEVELS), "extra_label": _extra(term),
                    "extra_count": a[_extra(term)][2], "entry_groups_in_four_standings": sum(map(len, sub.values())),
                    "reported_new_in_four_standings": sum(v["New"][2] for v in sub.values() if "New" in v),
                    "reported_transfers_in_four_standings": sum(v["Transfers"][2] for v in sub.values() if "Transfers" in v),
                    "registrar_minus_ipeds_or_cds_ft_pt_all": delta, "local_course_demand": None})
    return out

def _load(term):
    check(term in SOURCES, "No registrar report for term")
    d = read(FILE)
    validate(d)
    return d["facts"][term]


def rows(term=DEFAULT):
    """(standing_or_extra, entry_or_None, time_basis, headcount), including explicit zeros."""
    f = _load(term)
    records = [(level, k, basis, v[i]) for level in LEVELS for k, v in f["entry_subrows"][level].items()
               for i, basis in enumerate(BASIS)]
    extra = _extra(term)
    return records + [(extra, None, basis, f["class_and_fte"][extra][i]) for i, basis in enumerate(BASIS)]


def details(term=DEFAULT):
    """Independent FTE margins and notes. Overseas programs have no standing cross-tab."""
    f = _load(term)
    return {"date": f["date"], "columns": list(COLUMNS), "class_and_fte": f["class_and_fte"],
            "included_abroad": f["included_abroad"], "abroad_by_standing": None,
            "separate_bulletin": read(FILE)["separate_policy"]}


def compare(histogram, term=DEFAULT):
    """Retain the post-baccalaureate or unclassified bucket. None for a missing model label."""
    reference = {(level, k, basis): n for level, k, basis, n in rows(term)}
    entry_types = {key[1] for key in reference}
    observed = Counter()
    for level, k, basis, n in histogram:
        check(level in (*LEVELS, _extra(term), None) and basis in (*BASIS, None) and
              k in entry_types, "Labels")
        key = (level, k, basis)
        check(key not in observed and type(n) is int and n >= 0, "Repeated or invalid count")
        observed[key] = n
    den, size = sum(reference.values()), sum(observed.values())
    check(size > 0, "Missing simulated population")
    distance = sum(abs(Fraction(reference.get(j, 0), den) - Fraction(observed[j], size))
                   for j in set(reference) | set(observed)) / 2
    return {"term": term, "observed": size, "registrar": den,
            "missing_standing": sum(n for (l, _, _), n in observed.items() if l is None),
            "outside_four_levels": sum(n for (l, _, _), n in observed.items() if l not in LEVELS),
            "mass_on_unlisted_combinations": sum(n for j, n in observed.items() if j not in reference),
            "total_variation": str(distance), "course_feasibility": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "wake_registrar_standing_entry_time", FILE,
                        "post_baccalaureate_or_unclassified_kept_abroad_not_located_local_demand_unknown")


if __name__ == "__main__":
    cli(FILE, validate, collect)
