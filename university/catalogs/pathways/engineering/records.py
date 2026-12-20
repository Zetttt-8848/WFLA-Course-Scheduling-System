"""Versioned Cornell, Tufts and Vanderbilt engineering evidence. Offline checks use stdlib."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import candidates
from ...verify import require
from ..fetch import CACHE, file, load
from ..records import provenance, seal, unit_names
from . import cornell, vanderbilt as vu
from .collect import PAGES, doc, download, local, text
from .policies import CORNELL, TUFTS, VUSE, POLICIES, cart_cases

HERE = Path(__file__).resolve().parent
RELEASE = HERE / "data"
VERSION = "engineering-1"
SOURCES = {
    CORNELL: ("flowcharts", "handbook", "affiliation"),
    TUFTS: ("tufts", "rules"),
    VUSE: ("sheets", "incoming"),
}
# Freeze the manually reviewed rule sources. Further revisions need a new reading.
REVIEWED = {
    "handbook": "5a012aa019b551c50ed097523291367a223fe6b67ae854714dbbd23e06676b3f",
    "affiliation": "e2569514c19a4b97f3d916ed8fa3f025e3964405f8392f136b77e0ac1fc91322",
    "incoming": "74b8d415be8514a69e0c27e98e8795975d6846d0c30818e9fd5f9c04584e77ab",
    "rules": "95a77a57b8abd547df5b222891502c4ae109c9530da52e7ba26d8837fe746fd2",
}
TERMS = {CORNELL: "entry-fall-2026", TUFTS: "class-of-2026-to-2030", VUSE: "2026-2027"}
SCOPE = {
    CORNELL: "Duffield College of Engineering BS, 2026 linked diagrams, semester labels only",
    TUFTS: "School of Engineering, public sheet index and advising policy only",
    VUSE: "School of Engineering, advising sheets, classes and sample schedules",
}

TUFTS_NAMES = {
    "BSBME": "Biomedical Engineering", "BED": "Biomedical Engineering", "BES": "Biomedical Sciences",
    "BSCHE": "Chemical Engineering", "BIOTECH": "Biotechnology", "BSCE": "Civil Engineering",
    "BSEVE": "Environmental Engineering", "BSE - AS": "Architectural Studies",
    "BSE-EH": "Public Health Engineering", "BSE-PHE": "Public Health Engineering",
    "BSCS": "Computer Science", "BSDS": "Data Science", "BSEE": "Electrical Engineering",
    "BSCPE": "Computer Engineering", "BSEP": "Engineering Physics", "BSME": "Mechanical Engineering",
    "BS - HFE": "Human Factors Engineering", "BSE": None, "BSES": "Engineering Science",
    "BS (No Major)": None,
}


def duffield_programs():
    units = unit_names(CORNELL)
    return [p for p in candidates(CORNELL) if "Duffield College of Engineering" in
            {units[u] for u in p["unit_ids"]}]


def tufts_index(cache):
    programs = {p["name"]: p["program_id"] for p in candidates(TUFTS)}
    page = doc(cache, "tufts")
    require("offers 16 programs of study" in text(page), "Tufts denominator revised")
    for i, a in enumerate(page.xpath("//main//a[@href]"), 1):
        label = text(a)
        if not label.startswith("Class of "):
            continue
        match = re.fullmatch(r"Class of (\d{4}(?: & \d{4})?) (.+?) Degree Sheet\*?", label)
        require(match and match[2] in TUFTS_NAMES, "unrecognized sheet")
        unit = text(a.xpath("preceding::h2[1]")[0])
        degree = text(a.xpath("preceding::h4[1]")[0])
        second = "Second Major" in degree
        context = text(a.xpath("preceding::h3[1]")[0]).rstrip(":") if second else degree
        title = TUFTS_NAMES[match[2]]
        yield {"at": i, "department": unit if unit.startswith("Department") else None,
               "context": context, "role": "second" if second else "primary",
               "class_of": list(map(int, match[1].split(" & "))), "sheet": match[2],
               "label": title, "program_id": programs[title] if title else None}


def asset_records(charts, degrees):
    yield from charts
    for item in degrees:
        for k in ("roadmap", "requisites", "concentrations"):
            if k in item:
                yield item[k]


def build(cache, output, refresh=False, replay=False):
    require(not output.exists() or not any(output.iterdir()), "new output directory required")
    require(not (refresh and replay), "choose refresh or replay")
    if refresh:
        download(cache)
    data = {}
    if replay:
        previous = read_json(RELEASE / "coverage.json")
        data.update({v["url"]: v for v in previous["origins"].values()})
        charts, sheets = [read_rows(RELEASE / f"{s}.jsonl") for s in (CORNELL, VUSE)]
        data.update({x["url"]: x for x in asset_records(charts, sheets)})
    origins = {k: provenance(u, load(cache, u), file(cache, u), data.get(u)) for k, u in PAGES.items()}
    for k, sha in REVIEWED.items():
        require(origins[k]["sha256"] == sha, f"new policy needs human review ({k})")
    result = {CORNELL: list(cornell.chart_pages(cache, duffield_programs())),
              VUSE: vu.extract(cache, candidates(VUSE)), TUFTS: list(tufts_index(cache))}
    for x in asset_records(result[CORNELL], result[VUSE]):
        path = local(cache, x["url"])
        x.update(provenance(x["url"], path.read_bytes(), path, data.get(x["url"])))
    output.mkdir(exist_ok=True, parents=True)
    for school in SOURCES:
        write_rows(output / f"{school}.jsonl", result[school])
    write_json(output / "rules.json", POLICIES)
    report = describe(origins, result, seal(output))
    write_json(output / "coverage.json", report)
    if replay:
        require(report == previous, "snapshot differs")


def tufts_counts(records):
    per_cohort = Counter()
    ids = {p["name"]: p["program_id"] for p in candidates(TUFTS)}
    for p in records:
        title = TUFTS_NAMES[p["sheet"]]
        require(p["label"] == title and p["program_id"] == (ids[title] if title else None), "Tufts join")
        require(p["role"] in ("primary", "second") and p["class_of"], "Tufts role")
        per_cohort.update(str(y) for y in p["class_of"])
    require(len({p["at"] for p in records}) == len(records), "duplicate link positions")
    groups = {role: {p["context"] for p in records if p["role"] == role} for role in ("primary", "second")}
    require(len(groups["primary"]) == 16, "Tufts B.S. context count")
    return {"index_links": len(records), "programs_reported": 16, "primary_contexts": len(groups["primary"]),
            "second_contexts": len(groups["second"]), "sheet_links_by_class": dict(sorted(per_cohort.items())),
            "unmatched_primary_contexts": len({p["context"] for p in records
                                               if p["role"] == "primary" and not p["program_id"]})}


def describe(origins, data, files):
    totals = {}
    for school in SOURCES:
        rows = data[school]
        programs = candidates(school)
        ids = {p["program_id"] for p in rows if p["program_id"] is not None}
        require(ids <= {p["program_id"] for p in programs}, "directory mismatch")
        totals[school] = {
            "scope": SCOPE[school], "sources": list(SOURCES[school]), "period_label": TERMS[school],
            "directory": len(programs), "associated_ids": len(ids),
            "modeled_programs": None, "tested_programs": None,
        }
    totals[CORNELL].update({"sample_plans": len(data[CORNELL]),
                            "directory_duffield": len(duffield_programs()), **cornell.chart_counts(data[CORNELL])})
    totals[TUFTS].update(tufts_counts(data[TUFTS]))
    counts, findings = vu.checks(data[VUSE])
    totals[VUSE].update({"sample_plans": len(data[VUSE]), **counts})
    return {"schema": VERSION, "schools": totals, "origins": origins, "vuse_checks": findings,
            "hypothetical_registration_states": cart_cases(), "files": files}


def verify(folder=RELEASE):
    report = read_json(folder / "coverage.json")
    data = {k: read_rows(folder / f"{k}.jsonl") for k in SOURCES}
    require(read_json(folder / "rules.json") == POLICIES, "published policy cards differ")
    origins = report["origins"]
    require({k: p["url"] for k, p in origins.items()} == PAGES, "wrong source")
    for k, sha in REVIEWED.items():
        require(origins[k]["sha256"] == sha, "unreviewed policy")
    assets = list(asset_records(data[CORNELL], data[VUSE]))
    require(len(set(p["url"] for p in assets)) == len(assets), "duplicate asset")
    for item in [*assets, *origins.values()]:
        date.fromisoformat(item["accessed"])
        require(re.fullmatch("[0-9a-f]{64}", item["sha256"]), "missing source fingerprint")
    for school in (CORNELL, VUSE):
        if school == CORNELL:
            programs = duffield_programs()
            titles = {p["name"].removesuffix(" (" + p["degree"] + ")"): p["program_id"] for p in programs}
            require(len(data[school]) == len(titles) == len(cornell.CHARTS), "Duffield coverage mismatch")
        else:
            titles = {p["name"]: p["program_id"] for p in candidates(school)}
        require(len({p["program_id"] for p in data[school]}) == len(data[school]), "duplicated degree")
        for p in data[school]:
            require(titles[p["title"]] == p["program_id"], "wrong program link")
            if school == CORNELL:
                require(p["year"] is None and p["entry"] == "Fall 2026", "unsupported timeline")
                require(p["url"].startswith("https://www.duffield.cornell.edu/wp-content/uploads/flowcharts/2026/"),
                        "unknown image source")
            else:
                for asset in asset_records([], [p]):
                    require(asset["url"].startswith("https://cdn.vanderbilt.edu/"), "wrong sheet domain")
                if "concentrations" in p:
                    require(p["concentrations"]["sha256"] ==
                            "21d49b13b2fda23caa9a4136b8ce21ab254eeb7faf8f96436bd5c9511b8fde9a",
                            "review the area limits in the revised PDF")
    require(report == describe(origins, data, seal(folder)), "counts differ")
    return report["schools"]


def progress_rows():
    report = read_json(RELEASE / "coverage.json")
    for school in SOURCES:
        yield {"school_id": school, "term": TERMS[school], "scenario_id": "engineering_cohort_evidence",
               "run_id": VERSION, "evidence_type": "real_partial", "coverage": report["schools"][school],
               "status": "reference_only", "blocker": "advising_evidence_only_no_enrollment_confirmation",
               "artifact_path": "university/catalogs/pathways/engineering/data/coverage.json"}


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=CACHE)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--fetch", action="store_true")
    cli.add_argument("--replay", action="store_true")
    args = cli.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch, args.replay)
    elif args.fetch or args.replay:
        cli.error("--out required")
    print(packed(verify(args.out or RELEASE)))


if __name__ == "__main__":
    main()
