"""Documented declared-major cohort at entry to the second year, no regression to enrolled totals."""
from ..common import check, digest, get, source_record
from . import tandon
from .audit import cli, progress, read

FILE = "tandon_cohort.json"
URL = "https://opendata.nyu.edu/t/Guest/views/ABETRetentionandGraduation/ABET2ndyrretention.pdf?:showVizHome=no"
PROGRAMS = [*tandon.PROGRAMS[:3], "BS Electrical & Computer E..", *tandon.PROGRAMS[4:]]
YEARS = [2018, 2019, 2020, 2021, 2022]
PANEL_SUMS = [229, 211, 228, 218, 231]


def _extract(pdf):
    import pymupdf

    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        check(len(doc) == 1, "Unexpected page count")
        p = doc[0]
        text = " ".join(p.get_text().split())
        words = [((x+u)/2, y, w) for x, y, u, _, w, *_ in p.get_text("words")]
        bars = [item["rect"] for item in p.get_drawings() if item["fill"] is not None
                and 11 < item["rect"].width < 14 and 366 < item["rect"].y1 < 369]
    check(all(marker in text for marker in
              ("Entering cohort semester Multiple values", "2nd year academic program All",
               "Entering 2nd year declared major headcount", "first-time, full-time freshman",
               "summer are included", "Fall 2014 cohort", "Fall 2015 into an ABET program")), "Cohort definition")
    years = sorted((x, int(w)) for x, y, w in words if 376 < y < 379 and w.isdigit())
    seasons = sorted(x for x, y, w in words if 368 < y < 372 and w == "Fall")
    # Ignore retention percentages. Do not back out counts or recover unlabeled percentages.
    counts = [(x, int(w)) for x, y, w in words if x > 70 and 139 < y < 368 and w.isdigit()]
    ticks = {int(w): y for x, y, w in words if x < 69 and 137 < y < 340 and w.isdigit()}
    check([v for _, v in years] == YEARS * len(PROGRAMS) and len(years) == len(seasons) == len(bars) == len(counts)
          and set(ticks) == set(range(20, 141, 20)), "Dashboard axes")
    scale = (ticks[20] - ticks[140])/120
    values = {}
    for i, label in enumerate(PROGRAMS):
        cols = years[5*i:5*i+5]
        header = " ".join(w for x, y, w in sorted(words)
                          if 119 < y < 124 and cols[0][0] - 8 < x < cols[-1][0] + 8)
        check(header == label, header)
        row = []
        for j, (x, year) in enumerate(cols):
            check(abs(x - seasons[5*i+j]) < 1, "Season")
            items = [v for a, v in counts if abs(a - x) < 1]
            ref = [r for r in bars if abs((r.x0+r.x1)/2 - x) < 1]
            check(len(items) == len(ref) == 1 and abs(scale*items[0] - ref[0].height) < .45, "Cohort label")
            row.append(items[0])
        values[label] = row
    return {"entering_fall": YEARS, "program_headcounts_at_second_year": values,
            "includes_summer_firsts": True, "entry_scope": "first_time_full_time_freshmen",
            "requires_abet_major_by_second_year": True, "all_enrolled_second_year": None,
            "first_time_undeclared_by_second_year": None, "transfers": None}


def collect():
    from bs4 import BeautifulSoup

    raw = get(tandon.PAGE)
    frames = [i["src"].split("?")[0] for i in BeautifulSoup(raw, "html.parser").select("iframe[src]")]
    check(URL.split(".pdf")[0] in frames, "Review dashboard link")
    link = {"dashboard": URL.split(".pdf")[0]}
    pdf = get(URL)
    facts = _extract(pdf)
    return {"school_id": "nyu.edu", "facts": facts, "landing": link,
            "sources": {"landing": source_record(tandon.PAGE, raw, link), "dashboard": source_record(URL, pdf, facts)}}


def validate(data):
    check(data["school_id"] == "nyu.edu" and data["landing"] == {"dashboard": URL.split(".pdf")[0]}, "Scope")
    facts, sources = data["facts"], data["sources"]
    for name, url, obj in (("landing", tandon.PAGE, data["landing"]), ("dashboard", URL, facts)):
        check(sources[name]["url"] == url and sources[name]["selected_sha256"] == digest(obj), name)
    check(facts["entering_fall"] == YEARS and facts["entry_scope"] == "first_time_full_time_freshmen"
          and facts["includes_summer_firsts"] is facts["requires_abet_major_by_second_year"] is True
          and facts["all_enrolled_second_year"] is facts["first_time_undeclared_by_second_year"]
          is facts["transfers"] is None, "No additional cohorts")
    values = facts["program_headcounts_at_second_year"]
    check(set(values) == set(PROGRAMS) and all(len(v) == len(YEARS) and all(type(n) is int and n > 0 for n in v)
                                               for v in values.values()), "Cohort series")
    check(values["BS Electrical Engineering"] == [16, 7, 20, 19, 19], "Read labels by position, not text order")
    rows = []
    for j, year in enumerate(YEARS):
        subtotal = sum(seq[j] for seq in values.values())
        check(subtotal == PANEL_SUMS[j], "Panel totals")
        rows.append({"term": f"Entering Fall {year}", "program_panels": len(values),
                     "second_year_panel_sum": subtotal, "deduplicated_total": None})
    return rows


def second_year_rows():
    """Admission term is the axis. Follow-up term is derived from the documented year+1 example."""
    data = read(FILE)
    validate(data)
    for program in PROGRAMS:
        for year, n in zip(YEARS, data["facts"]["program_headcounts_at_second_year"][program], strict=True):
            yield {"school_id": "nyu.edu", "campus_unit": "Tandon", "entering_fall": year,
                   "second_fall_by_definition": year + 1, "program_label": program, "truncated": program.endswith(".."),
                   "entry_scope": data["facts"]["entry_scope"], "includes_summer_firsts": True,
                   "headcount": n, "transfers": None, "requests": None, "url": URL}


def matched_census_rows():
    """Only identical, complete labels and matching terms. Preserve denominators without imputing residuals."""
    full = {(v["term"], v["program_label"]): v["headcount"] for v in tandon.census_rows() if not v["truncated"]}
    for row in second_year_rows():
        term = "Fall " + str(row["second_fall_by_definition"])
        n = full.get((term, row["program_label"]))
        status = "truncated_label" if row["truncated"] else "no_census_term" if n is None else "exact_label"
        check(n is None or n >= row["headcount"], "Check census coverage")
        yield {**row, "match": status, "program_census": n, "census_url": tandon.URL if n is not None else None}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "tandon_abet_second_year_declared_cohorts", FILE,
                        "first_time_full_time_entrants_declared_by_year_two_no_transfer_or_undeclared_totals")


if __name__ == "__main__":
    cli(FILE, validate, collect)
