"""NYU Tandon published ABET student headcounts. Never infer standing from census year."""

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "tandon.json"
PAGE = "https://engineering.nyu.edu/about/assessment-and-institutional-research/abet-graduation-retention-and-enrollment"
URL = "https://opendata.nyu.edu/t/Guest/views/ABETRetentionandGraduation/ABETCensusEnrollment.pdf?:showVizHome=no"
PROGRAMS = ["BS Chem & Bio Engr", "BS Civil Engineering", "BS Computer Engineering",
            "BS Electrical & Computer ..", "BS Electrical Engineering", "BS Mechanical Engineering"]
YEARS = [2020, 2021, 2022, 2023, 2024]
PANEL_SUMS = [1183, 1223, 1240, 1258, 1326]


def _extract(raw):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 1, "Unexpected dashboard length")
        page = doc[0]
        words = [((x+u)/2, y, word) for x, y, u, _, word, *_ in page.get_text("words")]
        text = " ".join(page.get_text().split())
        bars = [item["rect"] for item in page.get_drawings() if item["fill"] is not None
                and 11 < item["rect"].width < 14 and 300 < item["rect"].y1 < 303]
    check(all(s in text for s in ("Data source: NYU Student Information Systems.", "after Tandon census date",
                                  "Headcount counts one individual student",
                                  "Academic .. All IPEDS Rac.. All Legal sex All")), "Census definitions")
    years = sorted((x, int(w)) for x, y, w in words if 310 < y < 313 and w.isdigit())
    seasons = sorted(x for x, y, w in words if 302 < y < 306 and w == "Fall")
    labels = [(x, int(w)) for x, y, w in words if 71 < x < 569 and 120 < y < 300 and w.isdigit()]
    check([v for _, v in years] == YEARS * len(PROGRAMS)
          and len(seasons) == len(bars) == len(labels) == len(years), "Chart series")
    scale_points = {int(w): y for x, y, w in words if x < 69 and 120 < y < 275 and w.isdigit()}
    check(set(scale_points) == {100, 200, 300, 400}, "Headcount scale")
    scale = round((scale_points[100] - scale_points[400]) / 300, 2)
    result = {}
    for i, program in enumerate(PROGRAMS):
        cols = years[5*i:5*i+5]
        header = " ".join(w for x, y, w in sorted(words)
                          if 110 < y < 119 and cols[0][0] - 8 < x < cols[-1][0] + 8)
        check(header == program, "ABET header changed: " + header)
        series = []
        for j, (x, year) in enumerate(cols):
            check(abs(x - seasons[5*i+j]) < 1, "Fall under different column")
            cell = [n for a, n in labels if abs(a-x) < 1]
            reference = [bar for bar in bars if abs((bar.x0+bar.x1)/2-x) < 1]
            check(len(cell) == len(reference) == 1, "Ambiguous or missing count")
            # Confirm scale from 100-400 tick spacing. The label itself is the observed integer.
            check(abs(reference[0].height - scale*cell[0]) < 0.40, "Bar differs from headcount label")
            series.append(cell[0])
        result[program] = series
    return {"years": YEARS, "season": "Fall", "headcount": result, "years_in_program": None,
            "all_tandon_students": None, "cross_panel_deduplication": None}


def collect():
    from bs4 import BeautifulSoup

    raw = get(PAGE)
    frames = [i["src"].split("?")[0] for i in BeautifulSoup(raw, "html.parser").select("iframe[src]")]
    check(URL.split(".pdf")[0] in frames, "Review dashboard link")
    link = {"dashboard": URL.split(".pdf")[0]}
    pdf = get(URL)
    facts = _extract(pdf)
    return {"school_id": "nyu.edu", "facts": facts, "landing": link,
            "sources": {"landing": source_record(PAGE, raw, link), "dashboard": source_record(URL, pdf, facts)}}


def validate(data):
    check(data["school_id"] == "nyu.edu" and data["landing"] == {"dashboard": URL.split(".pdf")[0]},
          "Scope")
    facts, sources = data["facts"], data["sources"]
    for name, url, obj in (("landing", PAGE, data["landing"]), ("dashboard", URL, facts)):
        check(sources[name]["url"] == url and sources[name]["selected_sha256"] == digest(obj), name)
    check(facts["years"] == YEARS and facts["season"] == "Fall" and facts["years_in_program"] is None
          and facts["all_tandon_students"] is None and facts["cross_panel_deduplication"] is None, "No extrapolation")
    series = facts["headcount"]
    check(set(series) == set(PROGRAMS) and all(len(row) == 5 and all(type(n) is int and n > 0 for n in row)
                                               for row in series.values()), "Visible labels")
    result = []
    for j, year in enumerate(YEARS):
        subtotal = sum(row[j] for row in series.values())
        check(subtotal == PANEL_SUMS[j], "Year or panel mismatch")
        result.append({"term": f"Fall {year}", "program_panels": len(series),
                       "sum_of_published_cells": subtotal, "deduplicated_total": None})
    return result


def census_rows():
    """Unexpanded literal labels, one record per census term and published panel."""
    data = read(FILE)
    validate(data)
    for program in PROGRAMS:
        for year, count in zip(YEARS, data["facts"]["headcount"][program], strict=True):
            yield {"school_id": data["school_id"], "campus_unit": "Tandon", "term": f"Fall {year}",
                   "program_label": program, "truncated": program.endswith(".."), "headcount": count,
                   "standing": None, "demand": None, "url": URL}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "tandon_abet_ug_enrollment", FILE,
                        "program_headcount_lacks_standing_cross_panel_deduplication_and_section_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
