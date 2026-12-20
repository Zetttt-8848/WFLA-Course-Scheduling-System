"""Ann Arbor faculty, new November 2026 HR snapshot and publication controls."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "umich_staff.json"
ROOT = "https://obp.umich.edu/wp-content/uploads/pubdata/factsfigures/"
URLS = {"detail": ROOT + "facstaffdetail_umaa_Nov2026.pdf", "summary": ROOT + "facstaffsumm_umaa_Nov2026.pdf"}
PAGE = "https://obp.umich.edu/campus-statistics/faculty-staff/"
TERMS = [str(x) for x in range(2017, 2027)]
SUMMARY = [
    "Tenured and Tenure-Track Faculty", "Regular Instructional Not on Track (1)", "Lecturer",
    "Regular Clinical Instructional Faculty", "Research Faculty/Librarian/Curator/Archivist (2)",
    "Supplemental Instructional Faculty", "Supplemental Primary Faculty", "Emeritus/a Faculty",
    "Subtotal Faculty",
]
DETAIL = [
    "Professor (Tenured/Tenure-Track)", "Associate Professor (Tenured/Tenure-Track)",
    "Assistant Professor (Tenured/Tenure-Track)", "Instructor (Tenured/Tenure-Track)",
    "Total Tenured/Tenure-Track Faculty", "Regular Instructional Not on Tenure-Track",
    "Lecturer (excludes Adjunct)", "Regular Clinical Instructional Faculty",
    "Total Regular Instructional Faculty", "Research Faculty", "Librarian/Curator/Archivist",
    "Total Regular Faculty", "Supplemental Instructional Faculty",
    "Supplemental Research Faculty/Librarian/Curator/Archivist", "Emeritus/a Faculty", "Total Faculty",
]


def counts(text):
    return [int(v.replace(",", "")) for v in text.split()]


def extract(raw, table):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        def page(i):
            return " ".join(doc[i].get_text().split())

        check("11/30/2026" in page(0) and "ANN ARBOR" in page(0), "Michigan publication")
        if table == "summary":
            check("counted only once" in page(1) and "paid and unpaid appointments" in page(1),
                  "Michigan denominator")
            data = page(0).split("Ann Arbor Campus (Excluding Hospital) Faculty")[1].split("Staff Regular Staff")[0]
            rows = {}
            for name in SUMMARY:
                values = re.findall(re.escape(name) + r" ((?:[\d,]+ ){9}[\d,]+)", data)
                check(len(values) == 1, name)
                rows[name] = counts(values[0])
            return rows
        output = {}
        for i, name in enumerate(DETAIL):
            data = page(i)
            check("Ann Arbor Campus Faculty" in data and "2024 2025 2026 " + name in data, name)
            values = re.findall(r"Total ((?:[\d,]+ ){5,10})% Minority", data)
            check(len(values) == 1, name)
            seq = counts(values[0])
            # Newly separate table from 2022. Prior years are not zeros.
            check(len(seq) == (5 if i == 10 else 10), name)
            output[name] = [None] * (10 - len(seq)) + seq
        return output


def reconcile(tables):
    for key, labels in (("summary", SUMMARY), ("detail", DETAIL)):
        check(set(tables[key]) == set(labels), key)
        for label in labels:
            series = tables[key][label]
            check(len(series) == len(TERMS) and all(type(v) is int and v >= 0 for v in series
                  if v is not None), label)
            check([j for j, n in enumerate(series) if n is None] ==
                  (list(range(5)) if label == DETAIL[10] else []), label)
    deltas = {}
    for i, year in enumerate(TERMS):
        summary = [tables["summary"][label][i] for label in SUMMARY]
        detail = [tables["detail"][label][i] for label in DETAIL]
        check(sum(summary[:-1]) == summary[-1], f"Michigan summary {year}")
        for start, end in ((0, 4), (4, 8), (8, 11), (11, 15)):
            check(sum(n for n in detail[start:end] if n is not None) == detail[end],
                  f"Michigan detail {year} {end}")
        research = sum(n for n in detail[9:11] if n is not None)
        mapped = [*detail[4:8], research, *detail[12:16]]
        deltas[year] = [a - b for a, b in zip(mapped, summary, strict=True)]
    return deltas


def collect():
    facts, sources = {}, {}
    for k, url in URLS.items():
        raw = get(url)
        values = facts[k] = extract(raw, k)
        sources[k] = source_record(url, raw, values)
    data = {"school_id": "umich.edu", "landing": PAGE, "as_of": "November 1", "years": TERMS,
            "unit": "faculty headcount, paid and some unpaid appointments",
            "sources": sources, "facts": facts, "detail_pages_in_order": DETAIL,
            "difference_columns": SUMMARY, "detail_minus_summary": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(data["school_id"] == "umich.edu" and data["landing"] == PAGE and data["years"] == TERMS
          and data["as_of"] == "November 1" and data["detail_pages_in_order"] == DETAIL
          and data["difference_columns"] == SUMMARY, "Michigan metadata")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and digest(data["facts"][k]) == src["selected_sha256"], k)
    check(data["detail_minus_summary"] == reconcile(data["facts"]), "Michigan differences")
    latest = data["facts"]["detail"]
    return [{"term": "2026-11", "regular_instructional": latest[DETAIL[8]][-1],
             "faculty_total": latest[DETAIL[-1]][-1], "faculty_categories_including_totals": len(DETAIL),
             "november_2026_difference": data["detail_minus_summary"]["2026"][-1],
             "control_years": len(TERMS), "includes_unpaid_appointments": True}]


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "november_faculty_headcount", FILE,
                        "instructional_category_without_actual_course_roster")


if __name__ == "__main__":
    cli(FILE, validate, collect)
