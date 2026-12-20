"""Georgia Tech IR disclosure and Fact Book are separately reconciled."""
from html.parser import HTMLParser

from .common import check, digest, get, numeric, read, source_record

URL = "https://irp.gatech.edu/disclosures/faculty-demographics"
RANKS = ["Regents Professor", "Professor", "Associate Professor", "Assistant Professor"]
TOTAL = "Institute Total"


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = self.cell = False
        self.tables = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
            self.active = True
        elif self.active and tag == "tr":
            self.tables[-1].append([])
        elif self.active and tag in ("td", "th"):
            self.cell = True
            self.buffer = []

    def handle_data(self, data):
        if self.cell:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag == "table":
            self.active = False
        elif self.active and tag in ("td", "th"):
            self.tables[-1][-1].append(" ".join(" ".join(self.buffer).split()))
            self.cell = False


def _table(table, title):
    check(table[0] == [title + " as of Fall 2025"] and table[1][0] == "College", title)
    check(table[1][-1] in (TOTAL, TOTAL + "s") and table[-1][0] == TOTAL, "Missing totals")
    rows = {}
    for cells in table[2:]:
        unit = cells[0].removesuffix(" Total") if cells[0] == "Ivan Allen College Total" else cells[0]
        check(unit not in rows and len(cells) == len(table[1]), unit)
        row = [int(s.replace(",", "")) if s else None for s in cells[1:]]
        check(numeric(row[:-1]) == row[-1], (unit, row[-1]))
        rows[unit] = row
    total = rows[TOTAL]
    for i, n in enumerate(total):
        check(numeric(x[i] for unit, x in rows.items() if unit != TOTAL) == n, (title, i))
    return rows


def extract(raw):
    parser = Tables()
    parser.feed(raw.decode("utf8"))
    a, b, c = parser.tables
    first, second = _table(a, "Faculty by Gender"), _table(b, "Faculty* by Race/Ethnicity")
    headcount = {unit: x[-1] for unit, x in first.items()}
    check(headcount == {unit: x[-1] for unit, x in second.items()}, "Different faculty totals")
    check(c[1][1:-1] == RANKS, "Rank columns changed")
    ranks = _table(c, "Tenured/Tenure-Track Faculty")
    return {"faculty": headcount, "tenured_or_track": ranks}


def compare(data):
    old, = [r for r in read("../gatech.json") if r["term"] == "Fall 2025"]
    faculty = {k: v["total"] for k, v in old["faculty"]["units"].items()}
    faculty[TOTAL] = old["faculty"]["total"]
    tenure = {**old["tenure"]["units"], TOTAL: old["tenure"]["totals"]}
    check(set(faculty) == set(data["faculty"]) and set(tenure) == set(data["tenured_or_track"]),
          "College sets do not agree")
    difference = {}
    for k, vals in data["tenured_or_track"].items():
        prior = [tenure[k][label] for label in [*RANKS, "total"]]
        difference[k] = [None if x is None or y is None else x - y
                         for x, y in zip(vals, prior, strict=True)]
    return {
        "faculty": {k: data["faculty"][k] - n for k, n in faculty.items()},
        "tenured_or_track": difference, "reference": old["url"], "pdf_pages": old["pdf_pages"],
    }


def validate(data):
    check(data["school_id"] == "gatech.edu" and data["term"] == "2025-fall", "GT coverage")
    facts = data["facts"]
    check(digest(facts) == data["source"]["selected_sha256"], "GT values changed")
    check(data["disclosure_minus_factbook"] == compare(facts), "Comparison changed")
    check(sum(n for k, n in facts["faculty"].items() if k != TOTAL) == facts["faculty"][TOTAL],
          "Faculty count")
    ranks = facts["tenured_or_track"]
    for key, row in ranks.items():
        check(len(row) == 5 and numeric(row[:-1]) == row[-1], key)
    for i, value in enumerate(ranks[TOTAL]):
        check(numeric(row[i] for k, row in ranks.items() if k != TOTAL) == value, i)
    return [{"term": data["term"], "units": len(facts["faculty"]) - 1,
             "ranked_units": len(ranks) - 1, "reference_agrees": False}]


def collect():
    raw = get(URL)
    facts = extract(raw)
    result = {
        "school_id": "gatech.edu", "term": "2025-fall",
        "source": source_record(URL, raw, facts),
        "locator": "Faculty Demographics, Fall 2025, tables 1–2 final columns and table 3",
        "measure": "Academic Faculty, headcount as published",
        "columns": [*RANKS, TOTAL], "facts": facts,
        "disclosure_minus_factbook": compare(facts), "usable_as_calibration_target": False,
        "limits": "校方两份同季资料不一致。各自内部核对，不混用、不推定修订原因。无本科实际任教人数或工作量。",
    }
    validate(result)
    return result
