"""Recompute anonymous per-school counts from the 2024 author PDF in memory."""

from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re

from .access_check import obtain
from ..relocations.review import require

PAPER = "https://zacharybleemer.com/wp-content/uploads/Working-Papers/Restrictions_Paper.pdf"
SHA = "021b925e705a6328a59435d1c3d3f865632635ee3bdda7563c22319ce89b8457"
# These labels locate the project schools in the two source tables.
SCHOOLS = {
    "2019": {
        "cornell": "Cornell†", "ucla": "UCLA", "berkeley": "UC Berkeley",
        "virginia": "Virginia", "umich": "Michigan", "unc": "UNC – Chapel Hill",
        "uci": "UC Irvine", "gatech": "Georgia Tech", "ufl": "Florida", "ucdavis": "UC Davis",
        "ucsd": "UC San Diego", "illinois": "UI – Urbana-Champ.", "utexas": "UT – Austin",
        "wisc": "UW – Madison",
    },
    "2022": {
        "princeton": "Princeton", "columbia": "Columbia", "harvard": "Harvard",
        "mit": "MIT", "yale": "Yale", "stanford": "Stanford", "uchicago": "Chicago",
        "upenn": "UPenn", "caltech": "CalTech", "duke": "Duke", "jhu": "Johns Hopkins",
        "northwestern": "Northwestern", "dartmouth": "Dartmouth", "brown": "Brown",
        "vanderbilt": "Vanderbilt", "wustl": "Washington in St. Louis", "rice": "Rice",
        "nd": "Notre Dame", "emory": "Emory", "georgetown": "Georgetown",
        "cmu": "Carnegie Mellon", "usc": "USC", "nyu": "NYU", "tufts": "Tufts",
        "wfu": "Wake Forest",
    },
}
FIELDS = ["unavailable", "unmarked", "grade", "application", "grade_plus_application", "direct"]
NUMBER = r"(?:[1-9]\d?,)?\d{3}"
CELL = r"(\*|-|A|HS|\d\.\d{1,2}(?:; A)?)"


def classify(v):
    require(re.fullmatch(CELL, v), "Unrecognized source symbol")
    return {"*": 0, "-": 1, "A": 3, "HS": 5}.get(v, 4 if ";" in v else 2)


def parse_block(year, text):
    """Summarize by campus and field, retaining neither thresholds nor individual cells."""
    body = text.split(" Nursing ", 1)[1].split(" Note:", 1)[0]
    total = 26 if year == "2019" else 25
    require(len(re.findall(r" " + NUMBER + r" ", body)) == total, "Missing source institutions")
    out, field = {}, [[0] * len(FIELDS) for _ in range(5)]
    for school, name in SCHOOLS[year].items():
        m = re.findall(r"(?<!\S)" + re.escape(name) + " " + NUMBER + (" " + CELL) * 5
                       + r"(?= [A-Z]|$)", body)
        require(len(m) == 1, f"Unexpected label or cell order for {school}")
        counts = [0] * len(FIELDS)
        for idx, cell in enumerate(m[0]):
            j = classify(cell)
            counts[j] += 1
            field[idx][j] += 1
        out[school + ".edu"] = counts
    return {"campuses": out, "fields": field}


def extract(raw):
    import pymupdf

    require(sha256(raw).hexdigest() == SHA, "Author PDF changed, review the version first")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        def page(n):
            return " ".join(doc[n-1].get_text().split())

        require(len(doc) == 116 and "Working Paper 33269" in page(1)
                and "December 2024" in page(1), "Wrong paper edition")
        panels = {y: parse_block(y, page(p)) for y, p in (("2019", 41), ("2022", 112))}
        series = re.findall(r"[\d,]+", page(44).split("Sample Size Events ")[1].split(" Note:")[0])
        values = [int(v.replace(",", "")) for v in series]
        require(len(values) == 15, "Unknown observation table")
        obs = list(zip(values[:5], values[5:10], values[10:]))
        require("1975-2016" in page(13) and "1980-2018" in page(13)
                and page(13).count("1986-2018") == 2, "Cohort windows changed")
        require("withdraw from the course" in page(60), "Enrollment scope changed")
        return {"panels": panels, "study": [list(r) for r in obs]}


if __name__ == "__main__":
    from .eligibility import load

    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--fetch", action="store_true")
    group.add_argument("--paper", type=Path)
    args = p.parse_args()
    result = extract(obtain(PAPER, SHA) if args.fetch else args.paper.read_bytes())
    require(result == load()["results"], "Recomputed aggregates differ")
    print("Author PDF, school and discipline totals and four-campus observations verified.")
