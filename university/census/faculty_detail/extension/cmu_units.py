"""Fall 2024 CMU degree levels, accreditation locations and entering cohorts."""
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "cmu_units.json"
URL = "https://www.cmu.edu/ira/university-information/factbook/2024-info-at-a-glance1.pdf"
COLS = ["Total", "Undergrad", "Master's", "PhD", "Other"]
UNITS = {1: "Carnegie Mellon University", 3: "College of Fine Arts", 4: "College of Engineering",
         5: "Dietrich College of Humanities & Social Sciences", 6: "Heinz College",
         7: "Interdisciplinary", 8: "Mellon College of Science", 9: "School of Computer Science",
         10: "Tepper School of Business", 11: "CMU - Qatar", 12: "CMU - Silicon Valley"}
ENTRANTS = {14: ("Pittsburgh", ["CFA", "CIT", "CMU", "DC", "MCS", "SCS", "TSB"]),
            17: ("Qatar", ["QBS", "QBA", "QCS", "QIS"])}


def _unit(txt, pg):
    check(UNITS[pg] in txt and "Fall 2024" in txt and "Enrollment by Degree Level" in txt, pg)
    cols = ["Total"] + txt.split("Total ")[1].split()
    check(cols == [key for key in COLS if key in cols], (pg, cols))
    right = txt.rsplit("Total ", 1)[1].split(" Information as of")[0]
    values = [int(t) for t in right.split()]
    check(len(values) == 2 * len(cols), pg)
    return {"unit": UNITS[pg], "page": pg, **dict(zip(cols, values[:len(cols)], strict=True))}


def _location(txt):
    check(txt.startswith(" ".join(COLS) + " ") and "University Enrollment by Location" in txt,
          "Accreditation view")
    part = txt[len(" ".join(COLS)):].strip().split(" Enrollment as of")[0]
    part = part.replace("Additional locations: ", "").replace("Other instructional sites: ", "")
    result = []
    for record in re.finditer(r"([^0-9]+?) ((?:\d+ ){4}\d+)(?: |$)", part):
        result.append({"unit": record[1].strip(), "page": 2,
                       **dict(zip(COLS, map(int, record[2].split()), strict=True))})
    check(len(result) == 21 and result[-1]["unit"] == "Total", "Locations")
    return result


def _cohort(txt, pg):
    campus, labels = ENTRANTS[pg]
    check(txt.startswith(" ".join(labels) + " Total ") and
          f"First-year, First-time, Full-time Enrollment by Race/Citizenship: {campus} Campus" in txt,
          pg)
    # Only retain the final row, excluding demographic information.
    nums = txt.rsplit("Total ", 1)[1].split()[:len(labels) + 1]
    return {"campus": campus, "page": pg, "counts": dict(zip(labels, map(int, nums[:-1]), strict=True)),
            "published_total": int(nums[-1])}


def collect():
    import pymupdf

    raw = get(URL)
    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        pages = {}
        for pg in (*UNITS, 2, 14, 15, 17):
            txt = " ".join(pdf[pg-1].get_text().split()).replace("‐", "-")
            check("September 16, 2024" in txt, pg)
            pages[pg] = re.sub(r"(?<=\d),(?=\d)", "", txt)
    units = [_unit(pages[i], i) for i in UNITS]
    cohorts = [_cohort(pages[i], i) for i in ENTRANTS]
    # p.15 lists Pittsburgh codes down the left instead of across columns.
    pit = cohorts[0]
    for code, n in pit["counts"].items():
        check(f" {code} {n} " in pages[15], "p15 check " + code)
    check(f"TOTAL {pit['published_total']} " in pages[15], "p15 check total")
    facts = {"term": "Fall 2024", "date": "2024-09-16", "units": units[1:],
             "institution": units[0], "locations": _location(pages[2]), "cohorts": cohorts}
    return {"school_id": "cmu.edu", "facts": facts, "sources": {"profile": source_record(URL, raw, facts)}}


def validate(data):
    f, s = data["facts"], data["sources"]["profile"]
    check((data["school_id"], f["term"], f["date"]) == ("cmu.edu", "Fall 2024", "2024-09-16") and
          s["url"] == URL and digest(f) == s["selected_sha256"], "Profile")
    u, loc, ctl = f["units"], f["locations"], f["institution"]
    check([(v["page"], v["unit"]) for v in [ctl] + u] == list(UNITS.items()), "Units")
    check(len({r["unit"] for r in loc}) == len(loc) == 21 and loc[-1]["unit"] == "Total", "Locations")
    for v in u + loc + [ctl]:
        values = [v[k] for k in COLS[1:] if k in v]
        check(all(type(x) is int and x >= 0 for x in values) and sum(values) == v["Total"], v["unit"])
    check([ctl[k] for k in COLS] == [16676, 7744, 6408, 2271, 253], "Institution")
    for col, delta in zip(COLS, [80, 0, 0, 0, 80], strict=True):
        check(ctl[col] == loc[-1][col] == sum(v[col] for v in loc[:-1]), ("p2", col))
        check(ctl[col] - sum(v[col] for v in u if col in v) == delta, ("unit residual", col))
    check({v["unit"]: v["Undergrad"] for v in loc[:-1] if v["Undergrad"]} ==
          {"Pittsburgh, PA": 7289, "Doha, Qatar": 440, "Washington Semester, Washington, DC": 15},
          "Accreditation locations")
    check([v["Undergrad"] for v in u if "Undergrad" in v] ==
          [918, 1946, 1142, 524, 905, 1073, 784, 452], "Unit undergraduates")
    for row, (pg, (campus, labels)), total in zip(f["cohorts"], ENTRANTS.items(), (1807, 118), strict=True):
        check(row["campus"] == campus and row["page"] == pg and set(row["counts"]) == set(labels)
              and all(type(n) is int and n >= 0 for n in row["counts"].values())
              and sum(row["counts"].values()) == row["published_total"] == total, "New cohort")
    return [{"term": f["term"], "undergrad": ctl["Undergrad"], "undergrad_units": 8,
             "locations": len(loc) - 1, "doha_geographic_undergrad": 440, "cmu_qatar_unit_undergrad": 452,
             "pittsburgh_full_time_firsts": 1807, "qatar_full_time_firsts": 118,
             "other_level_residual": ctl["Other"] - sum(v["Other"] for v in u if "Other" in v)}]


def rows(view):
    """One view at a time. Never stack geographic, administrative and entering counts."""
    data = read(FILE)
    validate(data)
    f = data["facts"]
    if view == "first_time_first_year_full_time":
        cells = ((v["page"], code, v["campus"], n) for v in f["cohorts"] for code, n in v["counts"].items())
    elif view in ("units", "locations"):
        selected = f["units"] if view == "units" else f["locations"][:-1]
        cells = ((v["page"], v["unit"], None, v.get("Undergrad")) for v in selected)
    else:
        raise ValueError("Select an explicit enrollment view")
    for page, group, campus, count in cells:
        yield {"term": f["term"], "view": view, "group": group, "campus": campus,
               "count": count, "page": page, "url": URL}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "cmu_2024_units_and_firsts", FILE,
                        "administrative_units_not_locations_no_year_by_major_or_joint_registration")


if __name__ == "__main__":
    cli(FILE, validate, collect)
