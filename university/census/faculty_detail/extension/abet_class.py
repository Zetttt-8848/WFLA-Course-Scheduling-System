"""Undergraduate entry levels from three engineering schools, keeping source status explicit."""
from copy import deepcopy

from ..common import check, digest, get, source_record
from .audit import progress, read

FILE = "abet_class.json"
DATES = "2026-12-26"
PAGES = {
    "caltech_me": ("caltech.edu", "Mechanical Engineering",
                   "https://mce.caltech.edu/academics/ugrad/abet"),
    "princeton_cbe": ("princeton.edu", "Chemical Engineering",
                      "https://cbe.princeton.edu/about/accreditation"),
    "princeton_ece": ("princeton.edu", "Electrical Engineering",
                      "https://ece.princeton.edu/academics/undergraduate/accreditation"),
    "columbia_cheme": ("columbia.edu", "Chemical Engineering",
                       "https://www.cheme.columbia.edu/chemical-engineering/academics/bs"),
    "columbia_ee": ("columbia.edu", "Electrical Engineering",
                    "https://www.ee.columbia.edu/content/objectives-and-stats"),
}
# The last column follows each page's layout. Never use awards as a class-year group.
INDEX = {
    "princeton_cbe": [
        ["2021-22", 44, 29, 33, 33],
        ["2022-23", 35, 32, 24, 23],
        ["2023-24", 34, 30, 31, 29],
        ["2024-25", 26, 25, 32, 32],
        ["2025-26", 41, 26, 25, 25],
        ["2026-27", 51, 38, 25, None],
    ],
    "princeton_ece": [
        ["2019-20", 52, 38, 20, 21],
        ["2020-21", 38, 40, 33, 32],
        ["2021-22", 53, 43, 40, 39],
        ["2022-23", 57, 50, 39, 37],
        ["2023-24", 84, 58, 55, 50],
        ["2024-25", 88, 91, 62, 59],
    ],
    "columbia_cheme": [
        ["2018-19", 19, 38, 31, 88],
        ["2019-20", 15, 30, 37, 82],
        ["2020-21", 12, 23, 30, 65],
        ["2021-22", 13, 18, 23, 54],
        ["2022-23", 19, 17, 19, 55],
        ["2023-24", 25, 22, 16, 63],
        ["2024-25", 16, 33, 22, 71],
        ["2025-26", 27, 25, 33, 85],
    ],
    "columbia_ee": [
        ["2018", 9, 30, 30, 69],
        ["2019", 10, 23, 36, 69],
        ["2020", 18, 25, 23, 66],
        ["2021", 16, 32, 30, 78],
        ["2022", 21, 24, 32, 77],
        ["2023", 11, 31, 23, 65],
        ["2024", 39, 22, 28, 89],
        ["2025", 41, 62, 19, 122],
        ["2026", None, 73, 60, 133],
    ],
}


def _parse(raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    check("mechanical engineering undergraduate option" in " ".join(soup.stripped_strings).lower(),
          "Program changed")
    header = ["Academic Year", "SO", "JR", "SR (graduates)", "Total"]
    for table in soup.select("table"):
        matrix = [[" ".join(c.stripped_strings) for c in tr.select("td, th")] for tr in table.select("tr")]
        if matrix and matrix[0] == header:
            return sorted([[r[0], *map(int, r[1:])] for r in matrix[1:]])
    raise ValueError("Missing SO/JR/SR table")


def collect():
    raw = get(PAGES["caltech_me"][2])
    facts = {"caltech_me": _parse(raw), **deepcopy(INDEX)}
    sources = {"caltech_me": {**source_record(PAGES["caltech_me"][2], raw, facts["caltech_me"]),
                              "kind": "official_html"}}
    for key in INDEX:
        sources[key] = {"kind": "official_page_in_search_index", "url": PAGES[key][2],
                        "accessed_utc": DATES, "observed_sha256": None, "bytes": None,
                        "selected_sha256": digest(facts[key]), "direct_read": "HTTP 403"}
    return {"facts": facts, "sources": sources}


def _row(key, values, source):
    year, so, jr, sr, last = values
    school, program, url = PAGES[key]
    caltech = key == "caltech_me"
    princeton = key.startswith("princeton_")
    return {"school_id": school, "program": program, "year_label": year,
            "term": ("AY " if "-" in year else "Year ") + year,
            "reported_at_start_of_year": True if key == "columbia_cheme" else None,
            "first_year": None, "sophomores": so, "juniors": jr, "seniors": None if caltech else sr,
            "sr_graduates": sr if caltech else None, "degrees_awarded": last if princeton else None,
            "reported_total": None if princeton else last,
            "known_standing_sum": so + jr + sr if not caltech and so is not None else None,
            "evidence": source["kind"], "url": url, "series": key}


def validate(data):
    check(set(data["sources"]) == set(data["facts"]) == set(PAGES), "Source list")
    output = []
    for key, (school, program, url) in PAGES.items():
        s, series = data["sources"][key], data["facts"][key]
        check(s["url"] == url and s["selected_sha256"] == digest(series), key)
        if key in INDEX:
            check(series == INDEX[key] and s["observed_sha256"] is None and
                  s["kind"] == "official_page_in_search_index" and s["direct_read"] == "HTTP 403" and
                  s["accessed_utc"] == DATES, "Index is a manual reading only")
        else:
            check(s["kind"] == "official_html" and len(s["observed_sha256"]) == 64 and
                  len(series) == 16 and series[-1] == ["2024-25", 44, 36, 40, 120], "Caltech series")
        check(len({v[0] for v in series}) == len(series), "Repeated program year")
        for record in series:
            yr, so, jr, sr, last = record
            values = [v for v in (so, jr, sr) if v is not None]
            check(all(type(v) is int and v >= 0 for v in values), "Invalid count")
            if not key.startswith("princeton_"):
                check(sum(values) == last, (key, yr, "reported groups vs total"))
            if key == "caltech_me":
                check(len(values) == 3, "Incomplete Caltech row")
            row = _row(key, record, s)
            output.append({"term": row["term"], "series": key,
                           **{k: row[k] for k in ("sophomores", "juniors", "seniors", "sr_graduates",
                                                  "reported_total", "known_standing_sum", "evidence")}})
    return output


def rows():
    data = read(FILE)
    validate(data)
    for key, series in data["facts"].items():
        for row in series:
            yield _row(key, row, data["sources"][key])


def progress_rows():
    for stat in validate(read(FILE)):
        key = stat.pop("series")
        yield from progress({"school_id": PAGES[key][0]}, [stat], key + "_annual_ug_standing",
                            FILE, "annual_program_snapshot_missing_year1_or_other_levels_no_joint_demands")


def main():
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay"])
    args = p.parse_args()
    saved = read(FILE)
    stats = validate(saved)
    if args.mode == "replay":
        live = collect()
        check(validate(live) == stats and digest(saved["facts"]) == digest(live["facts"]),
              "Published selection changed")
    print({"mode": args.mode, "program_years": len(stats), "direct_html": ["caltech_me"],
           "manual_index_only": list(INDEX)})


if __name__ == "__main__":
    main()
