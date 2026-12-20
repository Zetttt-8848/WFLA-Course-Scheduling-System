"""MIT Facts historical tables. Parse published table text, never staff names."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from .common import check, digest, read

DIRECT_REPLAY = False
BASE = "https://facts.mit.edu/wp-content/uploads/"
# Keys are the October census year. Each MIT Facts edition reports the previous October.
EDITIONS = {
    2022: ("2024/03/MIT-Facts2023-Accessible-with-Cover-and-Map.pdf", 13),
    2023: ("2025/01/MIT-Facts2024-Accessible-with-Map-and-Cover.pdf", 13),
    2024: ("2025/11/MIT-Facts-2025-Accessible-with-Map-and-Cover.pdf", 15),
}
SCHOOLS = ["School of Engineering", "School of Science",
           "School of Humanities, Arts, and Social Sciences", "Schwarzman College of Computing",
           "Sloan School of Management", "School of Architecture and Planning", "Other"]
STAFF = ["Professors", "Associate professors", "Assistant professors",
         "Senior lecturers, lecturers, and professors emeriti",
         "Instructors (including technical instructors)", "Professors of the practice and adjunct faculty",
         "Total"]
NUM = r"([\d,]+)"


def _num(text, query):
    found = re.findall(query, text)
    check(len(found) == 1, query)
    return int(found[0].replace(",", ""))


def extract(text, year):
    clean = re.sub(r"(?:[|*#]|-{2,})", " ", text)
    clean = " ".join(clean.split())
    start = clean.index("Distribution of Faculty by School/College, October " + str(year))
    title = "Instructional Staff, October " + str(year)
    end = clean.index(title, start)
    units = clean[start:end].replace("One-hundred thirty-nine", "139")
    check("included in both counts" in units and "Schwarzman College of Computing" in units, year)
    roles = clean[end:].split("Postdoctoral Scholars", 1)[0]
    return {
        "school_counts": [_num(units, re.escape(k) + " " + NUM) for k in SCHOOLS],
        "engineering_and_computing_shared": _num(units, NUM + " faculty shared between"),
        "reported_professors": _num(clean[:start], NUM + r" Faculty \(professors of all ranks\)"),
        "instructional_staff": [_num(roles, re.escape(k) + " " + NUM) for k in STAFF],
    }


def assemble(annual):
    sources, facts = {}, {}
    for year, (file, page) in EDITIONS.items():
        term = f"{year}-10"
        facts[term] = extract(annual[year], year)
        sources[term] = {"url": BASE + file, "edition": year + 1, "pdf_page": page,
                         "accessed_utc": "2026-12-20", "observed_sha256": None,
                         "selected_sha256": digest(facts[term])}
    data = {"school_id": "mit.edu", "method": "official PDF table text, Exa and separate web PDF cross-check",
            "sources": sources, "facts": facts, "school_columns": SCHOOLS, "staff_columns": STAFF,
            "locator": "Faculty and Instructional Staff / Distribution of Faculty by School/College and Instructional Staff",
            "limits": "学院归属有交叉。教学人员含荣休等岗位。无法断言特定学期实际本科授课。原件哈希不可得。",
            "unit": "published headcount"}
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "mit.edu" and data["school_columns"] == SCHOOLS
          and data["staff_columns"] == STAFF, "MIT dimensions")
    check(set(data["sources"]) == set(data["facts"]) == {f"{y}-10" for y in EDITIONS},
          "MIT years")
    coverage = []
    for year, (file, page) in EDITIONS.items():
        term = f"{year}-10"
        facts, source = data["facts"][term], data["sources"][term]
        check(digest(facts) == source["selected_sha256"] and source["url"] == BASE + file and
              source["edition"] == year + 1 and source["pdf_page"] == page and
              source["observed_sha256"] is None, term)
        overlap = facts["engineering_and_computing_shared"]
        roles, counts = facts["instructional_staff"], facts["school_counts"]
        check(len(roles) == len(STAFF) and len(counts) == len(SCHOOLS) and
              all(type(v) is int and v >= 0 for v in roles + counts + [overlap, facts["reported_professors"]])
              and overlap <= min(counts[0], counts[3]), "Invalid counts")
        check(sum(counts) - overlap == sum(roles[:3]) == facts["reported_professors"] and
              sum(roles[:-1]) == roles[-1], term)
        coverage.append({"term": term, "units": len(counts), "shared": overlap,
                         "reconciled_professors": sum(roles[:3]), "raw_file_pinned": False})
    return coverage


def replay_text(folder):
    """Read the previous-page headline and both tables exported from each official PDF."""
    current = assemble({y: (Path(folder) / f"{y+1}.txt").read_text("utf-8-sig") for y in EDITIONS})
    check(current == read("mit.edu.json"), "MIT historical facts differ")
    return validate(current)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", help="UTF-8 PDF table text in 2023.txt, 2024.txt and 2025.txt")
    print(replay_text(parser.parse_args().folder))
