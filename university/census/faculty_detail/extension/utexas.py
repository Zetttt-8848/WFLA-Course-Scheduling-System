"""UT Austin public Trends in Faculty Data. Do not recover masked cells."""
from __future__ import annotations

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "utexas.json"
PAGE = "https://reports.utexas.edu/spotlight-data/faculty"
URL = ("https://iq-analytics.austin.utexas.edu/views/Stathandbookfacultydemographics/"
       "Facultydemographics.pdf?:showVizHome=no")
YEARS = [str(y) for y in range(2017, 2027)]
COLLEGES = [
    "Architecture", "Business Administration", "Civic Leadership", "Communication", "Education",
    "Engineering", "Fine Arts", "Geosciences", "Information", "Intercollegial Programs", "Law",
    "Liberal Arts", "Natural Sciences", "Nursing", "Pharmacy", "Public Affairs", "Social Work",
    "Undergraduate Studies", "Other",
]


def extract(raw):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        text = " ".join(doc[0].get_text().split())
        words = [(x, y, w) for x, y, _, _, w, *_ in doc[0].get_text("words")]
    for label in ("Select second column Primary college", "Number of faculty", "Exclude medical school",
                  "Cell sizes fewer than 5 have been masked", "Fall 2026"):
        check(label in text, "Faculty dashboard definition changed")
    columns = sorted((x, v) for x, y, v in words if 110 < y < 115)
    check([v for _, v in columns] == YEARS, "UT periods changed")
    matrix = {y: {} for y in YEARS}
    data = [(x, y, v) for x, y, v in words if 118 < y < 296]
    for i, (x, y, _) in enumerate(sorted((w for w in data if 118 < w[0] < 122), key=lambda w: w[1])):
        line = sorted((a, v) for a, b, v in data if abs(y - b) < 2)
        college = " ".join(v for a, v in line if a < 202)
        check(i < len(COLLEGES) and college == COLLEGES[i], college)
        for col_x, year in columns:
            cells = [v for a, v in line if abs(a - col_x - 15) < 6]
            check(len(cells) <= 1 and all(v.isdigit() and int(v) >= 5 for v in cells), "UT masked data")
            matrix[year][college] = int(cells[0]) if cells else None
    # Alternative order in this PDF's text stream: latest year down the table first.
    raw_table = text.split("Undergraduate Studies Other ")[1].split(" Select first column")[0]
    sequence = [int(n) for n in raw_table.split()]
    visible = [v for year in reversed(YEARS) for v in reversed(list(matrix[year].values())) if v is not None]
    check(sequence == visible, "UT column order differs from text extraction")
    return matrix


def collect():
    raw = get(URL)
    selection = extract(raw)
    data = {"school_id": "utexas.edu", "landing": PAGE, "measure": "Number of faculty by Primary college",
            "include_medical_school": False, "mask_under": 5, "published_total": None,
            "facts": selection, "sources": {"dashboard": source_record(URL, raw, selection)}}
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "utexas.edu" and data["landing"] == PAGE
          and data["measure"] == "Number of faculty by Primary college" and data["mask_under"] == 5
          and data["include_medical_school"] is False and data["published_total"] is None, "UT scope")
    facts, source = data["facts"], data["sources"]["dashboard"]
    check(set(facts) == set(YEARS) and source["url"] == URL and
          source["selected_sha256"] == digest(facts), "UT archive mismatch")
    result = []
    for year in YEARS:
        row = facts[year]
        check(set(row) == set(COLLEGES) and all(n is None or type(n) is int and n >= 5
                                                for n in row.values()), "UT masking")
        result.append({"term": year + "-fall", "reported_colleges": sum(n is not None for n in row.values()),
                       "blank_positions": sum(n is None for n in row.values()), "campus_total": None,
                       "medical_excluded": True})
    return result


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "primary_college_faculty", FILE,
                        "masked_cells_no_grand_total_or_teaching_load")


if __name__ == "__main__":
    cli(FILE, validate, collect)
