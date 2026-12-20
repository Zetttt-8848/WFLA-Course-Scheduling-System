"""Boston University Fact Sheet, Nov payroll, two independent aggregation axes."""
from __future__ import annotations

from .common import check, digest, get, numeric, source_record

URLS = {
    "2024-11": "https://www.bu.edu/asir/files/2025/07/G3b-Fact-Sheet-FY2025.pdf",
    "2025-11": "https://www.bu.edu/asir/files/2026/06/G3b-Fact-Sheet-FY2026.pdf",
}
LABELS = ("BUA CASe CDSg CFA CGS CELOP COM ENG LAW MED MET Questrom SAR SDM SHA SPH SSW STH "
          "Wheelock XRGf OTHERh TOTAL").split()
SCHOOLS = [v[:-1] if v in {"CASe", "CDSg", "XRGf", "OTHERh"} else v for v in LABELS]
METRICS = ["Full-Time", "Part-Time", "Faculty", "FTE"]
CAMPUSES = ["Charles River", "Medical", "Overseas", "TOTAL"]
RANKS = ["Professors", "Associate Professors", "Assistant Professors", "Instructors/Preceptors",
         "Other", "TOTAL"]


def positions(page):
    return sorted((x, y, t) for x, y, _, _, t, *_ in page.get_text("words"))


def number(txt):
    if txt == "-":
        return None
    check(txt.replace(",", "").isdigit(), "Not a count")
    return int(txt.replace(",", ""))


def schools_table(page, year):
    text = " ".join(page.get_text().split())
    check(f"Instructional and Research Faculty {year}/{year+1}" in text
          and f"end-of-November {year} payroll file and exclude overseas faculty" in text
          and "due to rounding" in text and "Bioinformatics" in text, "BU definition changed")
    words = positions(page)
    if year == 2024:
        x, start, end, bands = 97, 140, 433, [335, 402, 455, 505, 560]
    else:
        x, start, end, bands = 55, 114, 317, [220, 270, 305, 340, 375]
    labels = sorted((b, t) for a, b, t in words if abs(a - x) < 1 and start < b < end)
    check([t for _, t in labels] == LABELS, "BU school names changed")
    result = {}
    for name, (y, _) in zip(SCHOOLS, labels):
        row = []
        for left, right in zip(bands, bands[1:]):
            values = [number(t) for a, b, t in words if left < a < right and abs(b - y) < 4]
            check(len(values) == 1 or (not values and year == 2024 and name == "CELOP"
                                       and left in bands[:2]), name)
            row.append(values[0] if values else None)
        result[name] = row
    return result


def campus_tables(page, year):
    words = positions(page)
    if year == 2024:
        bands, start, stop, label_x = [198, 255, 310, 367, 420], 457, 925, 74
    else:
        bands, start, stop, label_x = [157, 193, 232, 272, 306], 340, 653, 69
    high = stop - 5
    data = {}
    for x, y, label in words:
        if start < y < start + (56 if year == 2024 else 38) and label_x - 1 < x < label_x + 18:
            if label in ("Faculty", "Full-Time", "Part-Time", "FTEc"):
                data[label.removesuffix("c")] = y
        if high < y < stop + (80 if year == 2024 else 55) and abs(x - label_x) < 1:
            key = " ".join(t for a, b, t in words if a < bands[0] and abs(y - b) < 2)
            if key in RANKS:
                data[key] = y
    check(set(data) == set(METRICS + RANKS), "BU staff rows changed")
    for anchor in (data["Faculty"], data["Professors"]):
        headings = [t for a, b, t in words if bands[0] < a < bands[-1] and anchor - 21 < b < anchor
                    and t in ("CAMPUS", "CAMPUSb", "OVERSEAS", "TOTAL")]
        check(headings == ["CAMPUS", "CAMPUSb", "OVERSEAS", "TOTAL"], "BU campus labels changed")
    amounts = {}
    for name, y in data.items():
        amounts[name] = []
        for left, right in zip(bands, bands[1:]):
            row = [number(t) for a, b, t in words if left < a < right and abs(y - b) < 3]
            check(len(row) == 1 or (not row and left == bands[2]), "BU campus columns")
            amounts[name].append(row[0] if row else None)
    return {k: amounts[k] for k in METRICS}, {k: amounts[k] for k in RANKS}


def extract(raw, term):
    import pymupdf
    year = int(term[:4])
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 2, "BU source pages")
        by_school = schools_table(doc[0], year)
        status, rank = campus_tables(doc[1], year)
    return {"by_school": by_school, "by_campus": status, "full_time_by_rank": rank}


def reconcile(data):
    schools = data["by_school"]
    status, rank = data["by_campus"], data["full_time_by_rank"]
    check(set(schools) == set(SCHOOLS) and set(status) == set(METRICS) and set(rank) == set(RANKS),
          "BU coverage")
    for row in [*schools.values(), *status.values(), *rank.values()]:
        check(len(row) == 4 and all(v is None or type(v) is int and v >= 0 for v in row), "BU quantity")
    for name, row in schools.items():
        if name in ("BUA", "CELOP", "XRG"):
            check(row == [None] * 4, name)
        else:
            check(None not in row and sum(row[:2]) == row[2], name)
    summed = [numeric(c) for c in zip(*(row for name, row in schools.items() if name != "TOTAL"))]
    totals = schools["TOTAL"]
    check(summed[:3] == totals[:3] and totals == [status[m][-1] for m in METRICS], "BU page totals")
    for name, row in {**status, **rank}.items():
        if name != "FTE":
            check(numeric(row[:3]) == row[3], "BU campus sum")
    for i, label in enumerate(CAMPUSES):
        subtotal = numeric(rank[k][i] for k in RANKS[:-1])
        if label == "Overseas":
            check(subtotal is None and rank["TOTAL"][i] == 0
                  and all(status[k][i] is None for k in METRICS), "Overseas fields")
        else:
            check(subtotal == rank["TOTAL"][i] == status["Full-Time"][i]
                  and status["Full-Time"][i] + status["Part-Time"][i] == status["Faculty"][i],
                  "BU rank or time status total")
    school_delta = summed[-1] - totals[-1]
    campus_delta = numeric(status["FTE"][:3]) - totals[-1]
    check(2 * abs(school_delta) <= 19 and 2 * abs(campus_delta) <= 3, "FTE outside rounding bounds")
    return {"school_fte_sum_minus_reported": school_delta, "campus_fte_sum_minus_reported": campus_delta}


def collect():
    sources, facts, balance = {}, {}, {}
    for term, path in URLS.items():
        raw = get(path)
        values = facts[term] = extract(raw, term)
        balance[term] = reconcile(values)
        sources[term] = source_record(path, raw, values)
    data = {"school_id": "bu.edu", "sources": sources, "facts": facts, "balance": balance,
            "unit": "Instructional and Research Faculty, November payroll, headcount and rounded FTE",
            "by_school_columns": METRICS, "campus_columns": CAMPUSES}
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "bu.edu" and data["by_school_columns"] == METRICS
          and data["campus_columns"] == CAMPUSES and set(data["facts"]) == set(data["sources"]) == set(URLS),
          "BU schema")
    coverage = []
    for term, path in URLS.items():
        obs, src = data["facts"][term], data["sources"][term]
        check(src["url"] == path and src["selected_sha256"] == digest(obs)
              and reconcile(obs) == data["balance"][term], "BU source changed")
        coverage.append({"term": term, "reporting_units": 18, "campus_rank_categories": 5,
                         "instruction_and_research": True, **data["balance"][term]})
    return coverage
