"""Chicago public CS schedule. Parse department data as JSON; never run JavaScript."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from ...model import BASE, clean, digest, packed, read_json, read_rows, write_json, write_rows
from ...plans.collect import AGENT, candidates, read
from ...plans.parse import text
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance
from .policy import INTRO, POLICY, URL

SCHOOL = "uchicago.edu"
VERSION = "chicago-cmsc-2026-27-1"
RELEASE = BASE / "pathways/chicago/data"
SEAL = "11f969b28209cc13f7557198b32fa009d947ed837ca9ad672d4c2066bb59a378"
TERMS = {"Summer 2026": "listing", "Autumn 2026": "listing", "Winter 2027": "preview",
         "Spring 2027": "preview"}
CODE = r"[A-Z]{2,6} [0-9]{5}"
SIGNALS = {"consent": r"\b(consent|permission|approval)\b", "placement": r"\bplace",
           "concurrent": r"\bconcurrent", "or": r"\bor\b", "and": r"\band\b",
           "year": r"\byear\b", "recommend": r"\brecommend"}
TAGS = {"Theory A", "Theory B", "Theory C", "Honors", "Programming Languages and Systems",
        "Core Systems", "Computer Systems", "Computer Security", "Data Science", "Theory",
        "Human-Computer Interaction", "Programming Languages", "Machine Learning"}


def program():
    match, = [p for p in candidates(SCHOOL) if p["name"] == "Computer Science"]
    return match["program_id"]


def groups(raw):
    from lxml import html
    items = []
    for i, group in enumerate(html.fromstring(raw.decode("utf-8")).xpath("//ul"), 1):
        label = text(group.xpath("preceding-sibling::*[self::h2 or self::h3][1]")[0])
        if label.startswith("Programming Languages and Systems (prior"):
            label = "Legacy PL and Systems"
        require(label in {"Legacy PL and Systems", "Honors", "Theory A", "Theory B", "Theory C",
                          "Core Systems", *POLICY["areas"]["specialization_groups"],
                          *POLICY["areas"]["additional_breadth_groups"]}, "unknown area")
        for j, item in enumerate(group.xpath("./li"), 1):
            s = text(item)
            code = re.match(CODE + r"\b", s)
            thesis = s.startswith("Bachelor's thesis") and "approved" in s
            require(code or thesis, "unreviewed list entry")
            items.append({"list": i, "line": j, "area": label, "approved_thesis": thesis,
                          "code": code[0] if code else None, "marked_discontinued": "no longer offered" in s})
    return items


def get_data():
    url = URL["data"]
    host = urlsplit(url).hostname
    robots = RobotFileParser()
    try:
        robots.parse(read("https://" + host + "/robots.txt", host).decode("utf-8").splitlines())
    except HTTPError as exc:
        if exc.code != 404:
            raise
        robots.parse([])
    require(robots.can_fetch(AGENT, url), "robots restriction")
    time.sleep(max(2, robots.crawl_delay(AGENT) or 0))
    return read(url, host)


def room(label):
    s = clean(label)
    require(s in {"TBA", "CSIL 1 and 2 (combined)", "LBQ B"} or
            re.fullmatch(r"[A-Z]{1,5} ?[A-Z]?\d{1,3}", s), "review location before use")
    return s if s != "TBA" else None


def meeting(pattern, location):
    m = re.fullmatch(r"(Su|[MTWRFS]+) (\d{1,2}):(\d\d)-(\d{1,2}):(\d\d)", pattern)
    require(m is not None, "review time format")
    days = "U" if m[1] == "Su" else m[1]
    h, a, k, b = map(int, m.groups()[1:])
    require(len(days) == len(set(days)) and h < 24 and k < 24 and max(a, b) < 60
            and (h, a) < (k, b), "invalid time")
    disposition = "suspect_placeholder" if (h, a, k, b) == (0, 0, 0, 1) else "listed"
    return {"days": days, "start": f"{h:02}:{a:02}", "end": f"{k:02}:{b:02}",
            "room": room(location), "status": disposition}


def mentions(s):
    if s == "None":
        return None
    return {"codes": list(dict.fromkeys(re.findall(r"\b" + CODE + r"\b", clean(s)))),
            "signals": [k for k, regex in SIGNALS.items() if re.search(regex, s, re.I)]}


def number(n):
    if n == "None":
        return None
    require(type(n) is int and n > 0, "expected positive field")
    return n


def tags(s):
    labels = [] if s == "None" else s.split(", ")
    require(all(t.removesuffix(" (required)") in TAGS for t in labels), "review area label")
    return labels


def classify(code):
    # The department expressly defines level for its waitlist, not by academic year.
    if re.fullmatch(r"CMSC [12]\d{4}", code):
        return "undergraduate"
    if re.fullmatch(r"CMSC 3\d{4}", code):
        return "graduate"
    return None


def section(row, index):
    code = f"{row['dept']} {row['num']}"
    require(re.fullmatch(CODE, code) or code in {"CMSC 2xxxx", "CMSC 3xxxx"}, "course id")
    require(row["quarter"] in TERMS and row["sectionID"] == row["sectionID:1"], "section provenance")
    require(row["isGrad"] in (1, "None"), "review isGrad")
    cross = [] if row["crossListings"] == "None" else row["crossListings"].split(", ")
    require(all(re.fullmatch(CODE, c) for c in cross), "cross listing label")
    labs = []
    if row["labs"] != "None":
        for part in row["labs"].split(";"):
            d, tm, r = part.strip().split(maxsplit=2)
            labs.append(meeting(d + " " + tm, r))
    return {"row": index, "term": row["quarter"], "code": code, "sec": number(row["sec"]),
            "offering": number(row["offeringID"]), "section": number(row["sectionID"]),
            "waitlist_level": classify(code), "grad_flag": True if row["isGrad"] == 1 else None,
            "cross_listings": cross, "main": meeting(row["meets"], row["loc"]), "labs": labs,
            "designations": tags(row["designations"]), "specializations": tags(row["specializations"]),
            **{k: number(row[k]) for k in ("limit", "targetLimit", "roomSize")},
            **{k: mentions(row[k]) for k in ("prerequisites", "antiRequisites")}}


def extract(raw):
    prefix = b"var data="
    require(raw.startswith(prefix), "not department data assignment")
    rows = json.loads(raw[len(prefix):])["courses"]
    pq = {"CMSC 14100": "Placement into MATH 15100 or completion of MATH 13100, or by consent.",
          **{b: f"{a} or placement into {b}." for a, b in zip(INTRO, INTRO[1:])}}
    output = [section(row, i) for i, row in enumerate(rows, 1)]
    for rec, orig in zip(output, rows):
        if rec["code"] in pq:
            require(orig["prerequisites"] == pq[rec["code"]], "intro prerequisite changed")
    return output


def metrics(rows):
    timed = [r for r in rows if r["main"]["status"] == "listed"]
    labs = [t for row in rows for t in row["labs"]]
    return {"sections": len(rows), "offerings": len({r["offering"] for r in rows}),
            "numeric_codes": len({r["code"] for r in rows if r["code"][-1].isdigit()}),
            "timed": len(timed), "timed_with_room": sum(r["main"]["room"] is not None for r in timed),
            "lab_rows": sum(bool(r["labs"]) for r in rows), "lab_listings": len(labs),
            "lab_with_room": sum(l["room"] is not None for l in labs),
            "limit_fields": sum(r["limit"] is not None for r in rows),
            "prereq_fields": sum(r["prerequisites"] is not None for r in rows),
            "antireq_fields": sum(r["antiRequisites"] is not None for r in rows),
            "cross_listed_rows": sum(bool(r["cross_listings"]) for r in rows)}


def summary(rows, areas):
    scoped = [r for r in rows if r["waitlist_level"] == "undergraduate"]
    codes = {r["code"] for r in rows}
    links = {x["code"] for x in areas if x["code"]}
    return {"all": metrics(rows), "undergraduate": metrics(scoped),
            "terms": {term: {"all": metrics([r for r in rows if r["term"] == term]),
                             "undergraduate": metrics([r for r in scoped if r["term"] == term])}
                      for term in TERMS}, "is_grad_positive": sum(bool(r["grad_flag"]) for r in rows),
            "waitlist_levels": dict(Counter(r["waitlist_level"] or "unknown" for r in rows)),
            "area_entries": len(areas), "area_codes": len(links), "exact_code_overlap": len(codes & links),
            "limit_above_room_size_sections": [r["section"] for r in rows if r["roomSize"] is not None
                                                and (r["limit"] or 0) > r["roomSize"]]}


def build(path, cache, refresh, data=None):
    from lxml import html
    require(not path.exists(), "choose a new output directory")
    if refresh:
        fetch([u for k, u in URL.items() if k != "data"], cache)
    raw = get_data() if data is None else data.read_bytes()
    sources = {"data": {"url": URL["data"], "sha256": digest(raw), "accessed": date.today().isoformat()}}
    for key, url in URL.items():
        if key != "data":
            sources[key] = provenance(url, load(cache, url), file(cache, url))
    scripts = html.fromstring(load(cache, URL["overview"])).xpath("//script/@src")
    require(URL["data"] in {urljoin(URL["overview"], s) for s in scripts}, "unlinked data")
    out = extract(raw)
    areas = groups(load(cache, URL["areas"]))
    if RELEASE.exists():
        frozen = read_json(RELEASE / "coverage.json")["sources"]
        require(all(sources[k]["sha256"] == frozen[k]["sha256"] for k in URL),
                "new source versions require review")
        sources = frozen
    path.mkdir(parents=True)
    write_rows(path / "sections.jsonl", out)
    write_rows(path / "areas.jsonl", areas)
    write_json(path / "coverage.json", {"schema": VERSION, "school_id": SCHOOL, "program_id": program(),
               "terms": TERMS, "sources": sources, "policy": POLICY, "summary": summary(out, areas)})


def checksum(path):
    return digest(b"".join((path / name).read_bytes().replace(b"\r\n", b"\n") for name in
                           ("coverage.json", "sections.jsonl", "areas.jsonl")))


def verify(path=RELEASE):
    require(checksum(path) == SEAL, "unreviewed snapshot")
    coverage = read_json(path / "coverage.json")
    rows, areas = read_rows(path / "sections.jsonl"), read_rows(path / "areas.jsonl")
    require((coverage["school_id"], coverage["program_id"], coverage["schema"]) ==
            (SCHOOL, program(), VERSION), "directory link")
    require(coverage["policy"] == POLICY and coverage["terms"] == TERMS, "version mismatch")
    require({k: s["url"] for k, s in coverage["sources"].items()} == URL, "source list")
    for s in coverage["sources"].values():
        date.fromisoformat(s["accessed"])
        require(re.fullmatch("[0-9a-f]{64}", s["sha256"]), "source hash")
    ids = {(r["term"], r["code"], r["sec"]) for r in rows}
    require(len(rows) == len({r["section"] for r in rows}) == len(ids), "section key")
    require(set(INTRO) <= {r["code"] for r in rows}, "intro sequence absent")
    for i, row in enumerate(rows, 1):
        require(row["row"] == i and row["term"] in TERMS, "source position")
        require(row["waitlist_level"] == classify(row["code"]), "level assignment")
        for slot in [row["main"], *row["labs"]]:
            d = "Su" if slot["days"] == "U" else slot["days"]
            require(meeting(f"{d} {slot['start']}-{slot['end']}", slot["room"] or "TBA") == slot, "slot")
    for area in areas:
        require(area["approved_thesis"] == (area["code"] is None), "area key")
    result = summary(rows, areas)
    require(result == coverage["summary"], "counts")
    return result


def progress_rows():
    for term, subset in read_json(RELEASE / "coverage.json")["summary"]["terms"].items():
        yield {"school_id": SCHOOL, "term": term, "scenario_id": "department_cmsc_offerings",
               "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
               "coverage": {"department_rows": subset["all"]["sections"], "scope": TERMS[term],
                            "modeled_programs": None, "tested_programs": None,
                            **{"ug_" + k: v for k, v in subset["undergraduate"].items()}},
               "blocker": "department_schedule_not_live_registration_or_access",
               "artifact_path": "university/catalogs/pathways/chicago/data/coverage.json"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path)
    p.add_argument("--cache", type=Path, default=CACHE)
    p.add_argument("--fetch", action="store_true")
    args = p.parse_args()
    if args.out:
        build(args.out, args.cache, args.fetch)
    elif args.fetch:
        p.error("--out required")
    print(packed(verify(args.out or RELEASE)))
