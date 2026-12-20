"""Checks for reviewed first-party counts, including sources without a locked file."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from .cds import fetch
from .detail import check, lines
from .source import read

# Integrity of the *transcription*. This does not certify the primary document.
REVIEW_SHA256 = "b767bc94481bb959b56a592e9af1cba91eac35c6d896eb68a00c841e3271c33d"


def key(row):
    return (row["school_id"], row["subject"], row["series"])


def verify(reports):
    seen, buckets, references = set(), {}, {}
    schools = {r["school_id"] for r in read("crosswalk.json")}
    for obs in reports:
        school, topic, series = key(obs)
        link = urlsplit(obs["url"])
        domain = "northcarolina.edu" if series == "UNC System" else school
        check(link.scheme == "https" and (link.hostname == domain or link.hostname.endswith("."+domain)),
              "review source host")
        check(key(obs) not in seen and school in schools and obs["fall_year"] in (2025, 2026), school)
        check(bool(obs["raw_sha256"]) == obs["via"].endswith("_local"), obs["via"])
        seen.add(key(obs))
        for panel in obs["panels"]:
            name, rows = panel["name"], panel["rows"]
            check(rows and panel["locator"] and panel["note"], name)
            check((school, name) not in buckets, (school, name))
            buckets[school, name] = rows
            for label, nums in rows.items():
                check(label and len(nums) == len(panel["columns"]), label)
                check(all(x is None or (type(x) in (int, float) and x >= 0 and
                                       (type(x) is int or panel["metric"] == "FTE")) for x in nums),
                      label)
                if name == "B1":
                    check(nums[0]+nums[1] == nums[2] and nums[2]+nums[3] == nums[4], school)
                elif name in ("Students", "Employees", "Enrollment", "On Grounds", "I1",
                              "By degree", "Headcount", "HC", "FTE"):
                    check(sum(nums[:-1]) == nums[-1], label)
            if name in ("HC", "FTE", "Faculty Headcount", "Faculty FTE"):
                total = "Total" if school == "unc.edu" else "University Total"
                parts = [v for unit, v in rows.items() if unit != total]
                check([round(sum(col), 2) for col in zip(*parts)] == rows[total], name)
        references[obs["url"]] = obs["raw_sha256"]

    check(len(references) == 14, "number of reports")
    # Contrasts are indicators of scope, not extra students or demand.
    bc = buckets["bc.edu", "Schools"]
    day, graduates, students = buckets["bc.edu", "Overview"]["校级"]
    check(sum(bc[k][0] for k in ("Morrissey", "Carroll", "Lynch", "Connell")) == day, "BC day")
    check(sum(r[0] for r in bc.values() if r[0] is not None) + graduates == students, "BC total")
    gap = sum(r[1] for r in bc.values() if r[1] is not None) - graduates
    check(gap == 43, "BC unpublished adjustment")
    unc = buckets["unc.edu", "B1"]["CDS 报告单位"]
    check(unc[2] == buckets["unc.edu", "HC"]["Total"][-1], "UNC undergraduate")
    check(unc[4] == buckets["unc.edu", "UNC-CH"]["UNC-CH"][0], "UNC all")
    brown = buckets["brown.edu", "B1 breakdown"]
    check([sum(col) for col in zip(*brown.values())] == buckets["brown.edu", "B1"]["CDS 报告单位"][:2],
          "Brown")
    mit, = [r["primary"] for r in read("mit_enrollment.json") if r["term"] == "Fall 2025"]
    check([mit["total"], mit["graduates"], mit["students_total"]] ==
          buckets["mit.edu", "B1"]["CDS 报告单位"][2:], "MIT registrar and CDS")
    check(buckets["harvard.edu", "Headcount"]["College"] ==
          buckets["harvard.edu", "By degree"]["College AB, SB"], "Harvard College")

    digest = sha256(json.dumps(reports, sort_keys=True, ensure_ascii=False,
                               separators=(",", ":")).encode()).hexdigest()
    check(digest == REVIEW_SHA256, "review snapshot")
    return gap


def inspect_local(report, cache):
    """Three direct document checks. Other sources require manual inspection."""
    school = report["school_id"]
    ext = "html" if report["via"] == "official_html_local" else "pdf"
    path = cache / f"{school}.{ext}"
    raw = fetch(path, report["url"])
    tables = [p["rows"] for p in report["panels"]]
    pinned = sha256(raw).hexdigest() == report["raw_sha256"]
    if ext == "html":
        # A CMS may refresh unrelated banner, analytics or assets.
        body = " ".join(re.sub("<[^>]+>", " ", raw.decode()).split())
        numbers = []
        for label in ("Undergraduate", "Graduate", "Total"):
            matches = re.findall(r"([\d,]+) " + label + r" students \(Fall 2025\)", body)
            check(len(matches) == 1, label)
            numbers.append(int(matches[0].replace(",", "")))
        check(numbers == tables[0]["Tandon"], school)
        if not pinned:
            print("NYU page changed. All three reported values were checked by label and year.")
    else:
        import pymupdf
        check(pinned, school)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            page = lines(doc, 1)
            if school == "unc.edu":
                line, = [r for r in page if r.startswith("UNC-CH ")]
                check("2025 (PRELIMINARY)" in page[1] and int(line.split()[2].replace(",", "")) ==
                      tables[0]["UNC-CH"][0], school)
            elif school == "bc.edu":
                def ints(s):
                    return [int(v.replace(",", "")) for v in re.findall(r"\d[\d,]*", s)]

                check("Fall 2026" in page[0], school)
                for i, values in zip([7, 8, 9, 11, 13, 14, 15, 17, 18], tables[0].values(), strict=True):
                    values = [x for x in values if x is not None]
                    nums = ints(page[i])
                    start = {14: 2, 15: 1}.get(i, 0)
                    check(nums[start:start+len(values)] == values, i)
                total, fte, day = ints(page[1])[:3]
                check(tables[1]["校级"] == [day, ints(page[15])[0], total], "Boston College totals")
                check(tables[2]["校级"] == [fte], "BC FTE")
                for i, (label, count) in zip([22, 23, 24, 25, 27, 29, 30, 31, 32, 34],
                                              tables[3].items(), strict=True):
                    check(ints(page[i])[0] == count[0] and label in page[i], label)
            else:
                raise ValueError(school)
    if not path.exists():
        path.write_bytes(raw)


def progress_rows():
    reports = read("review.json")
    gap = verify(reports)
    for row in reports:
        meta = dict(series=row["series"], source_access=row["via"], panels=len(row["panels"]),
                    locked_original=row["raw_sha256"] is not None)
        if row["school_id"] == "bc.edu":
            meta["school_graduate_rows_minus_reported"] = gap
        scenario = {"UNC OIRA Table 4": "residency", "UNC System": "state_system",
                    "NYU Tandon": "engineering_school"}.get(row["series"], row["subject"])
        yield dict(school_id=row["school_id"], term=str(row["fall_year"])+"-fall",
                   scenario_id="campus_"+scenario, run_id="official-review-v1",
                   evidence_type="real_partial", coverage=meta, status="reference_only",
                   blocker="public_aggregates_without_individual_requests_and_loads",
                   artifact_path="university/census/review.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check", "check-direct"))
    parser.add_argument("--cache", default=Path("tmp/census/verified"), type=Path)
    args = parser.parse_args()
    records = read("review.json")
    verify(records)
    if args.mode == "check-direct":
        args.cache.mkdir(parents=True, exist_ok=True)
        for record in records:
            if record["raw_sha256"]:
                inspect_local(record, args.cache)
        print("Checked 3 direct downloads. 11 other sources require human review.")
    print("OK: reviewed aggregate values")


if __name__ == "__main__":
    main()
