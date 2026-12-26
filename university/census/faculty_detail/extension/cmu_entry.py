"""Carnegie Mellon Fall 2026 enrollment stock and distinct admissions flows."""
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "cmu_entry.json"
BASE = "https://www.cmu.edu/ira/CDS/pdf/cds_2026-27/cds_2026_"
URLS = {"B": BASE + "b_updated_enrollment_and_persistence.pdf",
        "C": BASE + "c-first-year-first-time-admission.pdf",
        "D": BASE + "d-transfer_admission.pdf"}
GROUPS = [
    ("Pittsburgh", "first_time_first_year"),
    ("Doha", "first_time_first_year"),
    (None, "other_first_year_degree"),
    (None, "all_other_degree"),
    (None, "other_undergraduate_credit"),
]


def _nums(text, label, n):
    matches = re.findall(re.escape(label) + r" (\d+(?: \d+){" + str(n - 1) + r"})(?! \d)\b", text)
    check(len(matches) == 1, label)
    return list(map(int, matches[0].split()))


def _columns(values):
    return [sum(c) for c in zip(*values, strict=True)]


def _attendance(row):
    return [sum(row[:3]), sum(row[3:])]


def _stock(page, nextpage):
    check("September 15, 2026" in page and "Total Undergraduates" in page and
          "Pittsburgh Campus" in nextpage and "All Campuses All Campuses" in nextpage,
          "B1/B2 fall reporting scope")
    pit, rest = page.split("(Pittsburgh campus)")
    doha, rest = rest.split("(Doha campus)")
    first = "Degree-seeking, first-time first-year"
    detail = [_nums(pit, first, 6), _nums(doha, first, 6),
              _nums(rest, "Other first-year, degree-seeking", 6),
              _nums(rest.split("Total Undergraduates")[0], "All other degree-seeking", 6),
              _nums(rest, "All other undergraduates enrolled", 6)]
    degree = _nums(rest, "Total degree-seeking", 6)
    ug = _nums(rest, "Total Undergraduates", 6)
    grad = _nums(rest, "Total graduate", 6)
    all_students = _nums(rest, "TOTAL ALL STUDENTS", 6)
    check(_columns(detail[:4]) == degree and _columns(detail) == ug and
          _columns([ug, grad]) == all_students, "B1 six-column totals")
    values = {"date": "2026-09-15", "full_part": [_attendance(row) for row in detail],
              "degree": _attendance(degree), "undergraduate": _attendance(ug),
              "graduate": _attendance(grad), "all_students": _attendance(all_students),
              "b1_totals": _nums(rest, "GRAND TOTAL ALL STUDENTS:", 3),
              "b2_totals": _nums(nextpage, "Total", 3)}
    return values, detail[0]


def _flows(c, d, first):
    check("PITTSBURGH CAMPUS" in c and "Fall 2026" in c and
          "degree-seeking transfer students in Fall 2026" in d, "C1/D2 population")
    admission = [_nums(c, k, 4) for k in ("who applied:", "who were admitted:",
                 "full-time, first-time first-year (freshman) who enrolled:",
                 "part-time, first-time first-year (freshman) who enrolled:")]
    check(all(sum(row[:3]) == row[-1] for row in admission), "C1 column totals")
    transfer = _nums(d, "Total", 3)
    check(transfer == _columns([_nums(d, k, 3) for k in ("Men", "Women", "Unreported")]),
          "D2 totals")
    return ({"pittsburgh_counts": [row[-1] for row in admission],
             "b1_c1_components_match": first == admission[2][:3] + admission[3][:3]},
            {"transfer_counts": transfer, "campus": None})


def collect():
    import pymupdf

    pages, sources = {}, {}
    for k, url in URLS.items():
        src = sources[k] = get(url)
        with pymupdf.open(stream=src, filetype="pdf") as pdf:
            page = lambda i: re.sub(r"(?<=\d),(?=\d)", "", " ".join(pdf[i].get_text(sort=True).split()))
            pages[k] = page(0)
            if k == "B":
                pages["B2"] = page(1)
            check("COMMON DATA SET 2026-2027" in pages[k], "Edition")
    b, first = _stock(pages["B"], pages["B2"])
    c, d = _flows(pages["C"], pages["D"], first)
    facts = {"B": b, "C": c, "D": d}
    return {"school_id": "cmu.edu", "term": "Fall 2026", "facts": facts,
            "sources": {k: source_record(url, sources[k], facts[k]) for k, url in URLS.items()}}


def validate(data):
    check((data["school_id"], data["term"]) == ("cmu.edu", "Fall 2026") and
          set(data["facts"]) == set(data["sources"]) == set(URLS), "Scope")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(data["facts"][k]), k)
    b, c, d = [data["facts"][k] for k in "BCD"]
    groups = b["full_part"]
    check(len(groups) == len(GROUPS) and b["date"] == "2026-09-15" and
          all(len(row) == 2 and all(type(x) is int and x >= 0 for x in row) for row in groups),
          "B1 groups")
    check(_columns(groups[:4]) == b["degree"] and _columns(groups) == b["undergraduate"]
          and _columns([b["undergraduate"], b["graduate"]]) == b["all_students"], "Attendance")
    check([sum(b[k]) for k in ["undergraduate", "graduate", "all_students"]] ==
          b["b1_totals"] == [7780, 8622, 16402], "B1 all students")
    check([sum(groups[0]), sum(b["degree"]), sum(b["undergraduate"])] ==
          b["b2_totals"] == [1865, 7714, 7780], "B2 mixed scope")
    check(c["pittsburgh_counts"][2:] == groups[0] and c["b1_c1_components_match"] is False,
          "C1 Pittsburgh totals agree but subtotals differ")
    check(d["transfer_counts"] == [1547, 108, 53] and d["campus"] is None, "D2 separate flow")
    return [{"term": data["term"], "undergraduates": sum(b["undergraduate"]),
             "degree_seeking": sum(b["degree"]), "undergraduate_part_time": b["undergraduate"][1],
             "first_time_first_year_pittsburgh": sum(groups[0]), "first_time_first_year_doha": sum(groups[1]),
             "other_first_year_degree": sum(groups[2]), "other_undergraduate_credit": sum(groups[4]),
             "transfer_enrolled_separate_flow": d["transfer_counts"][2]}]


def rows():
    """Exclusive B1 cells only. None means no campus split provided for this category."""
    data = read(FILE)
    validate(data)
    for (campus, group), pair in zip(GROUPS, data["facts"]["B"]["full_part"], strict=True):
        for intensity, count in zip(("full_time", "part_time"), pair, strict=True):
            yield {"term": data["term"], "campus": campus, "group": group, "attendance": intensity,
                   "headcount": count, "url": URLS["B"], "table": "B1"}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "cmu_entry_2026", FILE,
                        "entry_status_not_year_by_major_no_joint_course_requests_or_workloads")


if __name__ == "__main__":
    cli(FILE, validate, collect)
