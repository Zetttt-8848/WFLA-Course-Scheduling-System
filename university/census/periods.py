"""Supplemental school counts that retain fiscal and academic years as published."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from university.census.cds import fetch, numbers, selection
from university.census.detail import check, lines
from university.census.source import read


# Protect the reviewed numeric transcription. The two separately pinned PDFs
# have their own byte-level digests in periods.json.
DIGEST = "4b78e05f2d27634a18bd2dfd54c41a9f2fa217921b56b09bb6b253d8baad2b5d"


def period_rows():
    return json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))


def verify(rows):
    panels = {}
    for obs in rows:
        sid = obs["school_id"]
        check(obs["url"].startswith("https://") and
              bool(obs["raw_sha256"]) == obs["via"].endswith("_local"), sid)
        for t in obs["panels"]:
            table = t["table"]
            check((sid, table) not in panels and t["locator"] and t["note"], table)
            panels[sid, table] = t["rows"]
            for label, values in t["rows"].items():
                check(len(t["columns"]) == len(values) and
                      all(type(v) is int and v >= 0 for v in values), label)
                if t["columns"][-1] == "total":
                    check(sum(values[:-1]) == values[-1], label)

    # The 2025 BC school rows include multi-school graduate registrations.
    # Cross-school categories are additive for the published *faculty* panel.
    bc = "bc.edu"
    ug = panels[bc, "Undergraduate"]
    grad = panels[bc, "Graduate & Professional"]
    faculty = panels[bc, "Full-time faculty"]
    total = panels[bc, "University"]["Total"]
    day = [ug[k] for k in ("Arts & Sciences", "Education", "Management", "Nursing")]
    check([sum(v) for v in zip(*day)] == ug["Day Bachelor's"], "BC day")
    undergraduate = [sum(v) for v in zip(ug["Day Bachelor's"], ug["Messina"], ug["Advancing Studies"])]
    check([a+b for a, b in zip(undergraduate, grad["Total"])] == total, "BC enrollment")
    for source, expected in ((grad, [42, 3, 45]), (faculty, [0]*5)):
        gross = [sum(v) for v in zip(*(x for k, x in source.items() if k != "Total"))]
        check([a-b for a, b in zip(gross, source["Total"])] == expected, "BC overlap")

    uv = panels["virginia.edu", "B1"]["UVA"]
    check(uv[0] + uv[1] == uv[2] and uv[2] + uv[3] == uv[4], "UVA B1")
    ipeds, = [r for r in read("institutions.json") if r["school_id"] == "virginia.edu"]
    check(ipeds["enrollment_year"] == 2024, "UVA IPEDS year")
    check([x-ipeds[k] for x, k in zip(uv[2:], ("undergraduates", "graduates", "students_total"))]
          == [16, 45, 61], "UVA scope")

    uc, = [r for r in read("uc.json") if r["school_id"] == "uci.edu" and r["fall_year"] == 2025]
    u, g1, g2, all_students = panels["uci.edu", "Enrollment"]["UCI"]
    check([u-uc["undergraduates"], g1+g2-uc["graduates"], all_students-uc["students_total"]]
          == [-1115, -335, -1450], "Irvine annual versus fall")

    brown, = [r for r in read("review.json") if r["school_id"] == "brown.edu"
              and r["subject"] == "enrollment"]
    head = brown["panels"][0]["rows"]["CDS 报告单位"]
    u, g, m = panels["brown.edu", "Enrollment"]["Brown"]
    check([u, g+m, u+g+m] == head[2:], "Brown FY26 vs Fall 2025")
    digest = sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode())
    check(digest.hexdigest() == DIGEST, "period tables")
    return panels


def check_direct(rows, cache):
    import pymupdf
    cache.mkdir(parents=True, exist_ok=True)
    for site in rows:
        if not site["raw_sha256"]:
            continue
        school = site["school_id"]
        path = cache/(school+".pdf")
        raw = fetch(path, site["url"])
        check(sha256(raw).hexdigest() == site["raw_sha256"], path)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            enrollment, staff = [next(iter(p["rows"].values())) for p in site["panels"]]
            if school == "brown.edu":
                summary = lines(doc, 2)
                check(summary[14] == "STUDENTS FY26 FY25" and summary[28] == "EMPLOYEES FY26 FY25", school)
                check([numbers(summary[i])[-2] for i in (16, 17, 18, 30, 31)] == enrollment + staff, school)
            elif school == "virginia.edu":
                b = lines(doc, 3)
                counts = []
                for label in ("Full", "Part"):
                    parts = selection(b, "^Total undergraduate "+label+"-Time Students")
                    check(len(parts) == 4, school)
                    counts.append(sum(parts))
                for label in ("Total all undergraduates", "Total all graduate", "Grand total all students"):
                    n, = selection(b, "^"+label)
                    counts.append(n)
                check(counts == enrollment, school)
                check(selection(lines(doc, 34), "^A Total number of instructional faculty") == staff, school)
            else:
                raise ValueError(school)
        if not path.exists():
            path.write_bytes(raw)


def progress_rows():
    reports = period_rows()
    verify(reports)
    for r in reports:
        for group in ("enrollment", "staff"):
            tables = [t for t in r["panels"] if t["subject"] == group]
            term, = {t["term"] for t in tables}
            yield dict(school_id=r["school_id"], term=term, scenario_id="campus_"+group,
                       run_id="period-tables-v1", evidence_type="real_partial",
                       coverage=dict(series=r["series"], source_access=r["via"], panels=len(tables),
                                     locked_original=r["raw_sha256"] is not None),
                       status="reference_only", blocker="not_term_requests_or_assignable_hours",
                       artifact_path="university/census/periods.json")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("check", "check-direct"))
    cli.add_argument("--cache", type=Path, default=Path("tmp/census/periods"))
    args = cli.parse_args()
    rows = period_rows()
    verify(rows)
    if args.mode == "check-direct":
        check_direct(rows, args.cache)
        print("Checked two pinned PDFs. Two additional school sites require manual review.")
    print("OK: four school references")


if __name__ == "__main__":
    main()
