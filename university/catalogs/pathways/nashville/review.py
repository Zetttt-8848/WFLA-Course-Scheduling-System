"""Offline, edition-specific cross-checks for the Vanderbilt undergraduate extracts."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from ...model import digest, packed, read_json
from ...verify import require
from . import records as r, source


def blair_terms(plan=None, *, folder=r.RELEASE):
    """Recompute published totals using main slots only. Preserve supplemental menus."""
    plans = [p for p in r.load_paths(folder) if plan is None or p["id"] == plan]
    require(plans, "unknown undergraduate Blair plan")
    for p in plans:
        for term in p["terms"]:
            slots = term["items"]
            require(all(x["units"] is not None for x in slots), "missing main-slot units")
            lo, hi = (sum(column) for column in zip(*(x["units"] for x in slots), strict=True))
            a, b = term["total"]
            state = ("disjoint" if hi < a or b < lo else
                     "equal" if (lo, hi) == (a, b) else "overlap")
            sequence = None
            if term["year"] == 1:
                expected = {"fall": "MUSL 2100", "spring": "MUSL 2200W"}[term["season"]]
                seen = [c for x in slots for c in x["codes"] if c in {"MUSL 2100", "MUSL 2200W"}]
                sequence = {"page42": expected, "grid": seen,
                            "status": ("consistent" if expected in seen else
                                       "other_semester" if seen else "title_label_review")}
            yield {"plan": p["id"], "program_id": p["program_id"], "year": term["year"],
                   "season": term["season"], "edition": p["edition"], "page": p["page"],
                   "url": p["url"], "computed": [lo, hi], "stated": [a, b], "arithmetic": state,
                   "year_one_music_history": sequence, "main_slots": len(slots),
                   "supplemental_slots": len(term["specific_area"]),
                   "zero_credit_main": sum(x["units"] == [0, 0] for x in slots),
                   "codes_by_slot": [x["codes"] for x in slots], "status": "reference_only"}


def peabody_groups(program=None, *, folder=r.RELEASE):
    """Join each menu to exact headings without selecting options or inventing a semester."""
    programs = [p for p in r.requirements(folder) if program is None or p["key"] == program]
    require(programs, "unknown Peabody program")
    index = {x["code"]: x["heading"] for x in r.catalog(folder) if "peabody" in x["roles"]}
    for p in programs:
        for g in p["groups"]:
            codes = {c for row in g["rows"] for c in row["codes"]}
            yield {"program": p["key"], "program_id": p["program_id"], "major": p["major"],
                   "edition": p["edition"], "url": p["url"], "pages": p["pages"], **g,
                   "unique_codes": len(codes), "no_exact_heading": sorted(c for c in codes if not index[c]),
                   "unresolved": [[x["page"], x["line"]] for x in g["rows"] if not x["codes"]],
                   "status": "reference_only"}


def _hod_context(hod):
    """Additional 2025–26 catalog anchors outside the old menu's page range."""
    return {
        "degree": {"college_bs": {"page": 218, "lines": [9, 10], "hours": 120, "final_gpa": 2.0},
                   "major": hod["major_hours"], "program_printed": hod["degree_min_review"],
                   "program_degree_hours": hod["degree_min_hours"]},
        "weekly": {"page": 229, "lines": [42, 43], "hours": 28, "minimum_in_person_percent": 30,
                   "seminar_hours": 3, "seminar_included_in_hours": None, "daily_placement": None},
        "optional_honors": {"page": 234, "lines": [8, 19], "minimum_gpa": 3.6, "admission_required": True,
                            "seminar_terms": 2, "seminar_credits_total": 6,
                            "max_weekly_research_hours": 10, "required_for_capstone": False},
    }


def hod_window(year, season, *, folder=r.RELEASE):
    """Trace one candidate HOD capstone back to Design, leaving both credit readings visible."""
    hod = next(x for x in r.requirements(folder) if x["key"] == "hod")
    cap = hod["capstone"]
    require(type(year) is int and year in cap["years"], "capstone requires junior or senior standing")
    designs = [d for d, terms in cap["design_seasons_to_capstone"].items() if season in terms]
    require(len(designs) == 1, "unknown capstone term")
    area = next(g for g in hod["groups"] if g["area"] == "design_and_capstone")
    menu = {x["codes"][0]: x for x in area["rows"]}
    entries = {x["code"]: x["heading"] for x in r.catalog(folder) if x["code"] in menu}
    courses = set(cap["coenroll"])
    require(courses == set(menu) - {"HOD 4949"}, "incomplete capstone bundle")
    units = {}
    for c in sorted(courses):
        row, heading = menu[c], entries[c]
        require(heading, "missing capstone heading")
        if "units_by_term" in row:
            units[c] = row["units_by_term"][season]
        else:
            require(row["units"][0] == row["units"][1], "ambiguous corequisite credits")
            units[c] = row["units"][0]
        lo, hi = heading["units"]
        require(lo <= units[c] <= hi, "capstone term credits outside course range")
        clauses = heading["clauses"]
        for timing, expected in (("same", courses - {c}), ("before", set(cap["prior"]))):
            refs = [q["any_of"] for q in clauses if q["timing"] == timing and not q.get("if_structure")]
            require(sorted(refs) == [[k] for k in sorted(expected)], "capstone clause mismatch")
    total = sum(units.values())
    design = {key: {"page": row["page"], "line": row["line"], "units": row["units"],
                    "two_term_units": [total + v for v in row["units"]]}
              for key, row in (("program", menu["HOD 4949"]), ("course", entries["HOD 4949"]))}
    return {"status": "reference_only", "edition": hod["edition"], "url": hod["url"],
            "capstone_year": year, "capstone_season": season, "preceding_design_season": designs[0],
            "design_readings": design, "term_units": total, "units_by_course": units,
            "design_credit_resolved": design["program"]["units"] == design["course"]["units"],
            "approval_required": cap["major_and_office_approval"], "prior": cap["prior"],
            "context": _hod_context(hod),
            "conditional_prior": {"program_before_summer_2023": cap["additional_prior_if_entered_before_summer_2023"],
                                  "catalog_hod_track": [q["any_of"] for q in entries["HOD 4949"]["clauses"]
                                                        if q.get("if_structure") == "hod_track"]},
            "unverified": ["student_record", "approval", "calendar", "sections", "capacity"]}


def _recheck_headings(doc, folder):
    """Reverse lookup at description markers across all pages, including two-line headings."""
    expected = {}
    for row in r.catalog(folder):
        h = row["heading"]
        expected[row["code"].replace(" ", "")] = {(h["page"], h["line"])} if h else set()
    seen = defaultdict(set)
    before = deque(maxlen=2)
    for page, item in enumerate(doc, 1):
        for line, raw in enumerate(item.get_text().splitlines(), 1):
            value = " ".join(raw.split())
            if not value or value.startswith("Page "):
                continue
            if value.startswith("Course Description"):
                for text, location in reversed(before):
                    label = re.split(r"\s+[-–—]|[-–—]\s+", text, maxsplit=1)[0].replace(" ", "")
                    if label in expected:
                        seen[label].add(location)
                        break
            before.append((value, (page, line)))
    for label, points in expected.items():
        require(points == seen[label], f"independent heading lookup differs for {label}")
    return sum(bool(points) for points in seen.values())


def _recheck_context(pdf):
    """Require the numbers and their locators to be present in the original text layer."""
    for page, first, last, fragments in (
        (218, 9, 10, ("120", "2.000")),
        (229, 42, 43, ("28 hours", "30%", "3-hour seminar")),
        (230, 20, 20, ("12 hours",)),
        (234, 8, 19, ("3.6", "two (", "six total hours", "ten hours per week")),
    ):
        text = " ".join(pdf[page - 1].get_text().splitlines()[first - 1:last])
        require(all(f in text for f in fragments), f"unconfirmed HOD context on page {page}")


def replay(raw, *, folder=r.RELEASE):
    """Check all five immutable inputs before parsing, then rebuild without network or persistence."""
    import pymupdf

    r.verify(folder)
    src = r.sources(folder)
    for name, meta in src["inputs"].items():
        contents = source.fetch.load(raw, source.AI) if name == "ai" else (raw / (name + ".pdf")).read_bytes()
        require(digest(contents) == meta["sha256"], f"source revision mismatch for {name}")
        if name != "ai":
            with pymupdf.open(stream=contents, filetype="pdf") as pdf:
                require(len(pdf) == meta["pages"], f"page count mismatch for {name}")
                if name == "catalog25":
                    _recheck_context(pdf)
                    matched = _recheck_headings(pdf, folder)
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "derived"
        seal = r.publish(raw, target, src["reviewed"])
        require(seal == r.SEAL and r.verify(target) == r.verify(folder), "rebuilt release differs")
    return {"sources": len(src["inputs"]), "reverse_heading_matches": matched,
            "rebuilt_files": len(r.FILES) + 1, "seal": seal}


def verify(folder=r.RELEASE):
    summary = r.verify(folder)
    terms = list(blair_terms(folder=folder))
    saved = read_json(folder / "checks.json")["blair"]
    old = [(p["id"], t) for p in saved for t in p["terms"]]
    require([(row["plan"], {k: row[k] for k in t}) for row, (_, t) in zip(terms, old, strict=True)] == old,
            "independent handbook check differs")
    groups = list(peabody_groups(folder=folder))
    codes = {c for g in groups for x in g["rows"] for c in x["codes"]}
    require(codes == {v["code"] for v in r.catalog(folder) if "peabody" in v["roles"]}, "Peabody join")
    windows = [hod_window(y, s, folder=folder) for y in (3, 4) for s in ("fall", "spring", "summer")]
    require(all(not w["design_credit_resolved"] for w in windows), "unexpected design credit resolution")
    return {"status": "reference_only", "blair": dict(Counter(t["arithmetic"] for t in terms)),
            "peabody_groups": len(groups), "unresolved_menu_rows": sum(len(g["unresolved"]) for g in groups),
            "hod_review_windows": len(windows), "coverage": summary["directory"],
            "outside_path_metrics": ["future_ai", "graduate_MEd", "owen", "premed", "historical_rotation"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    options = cli.add_mutually_exclusive_group()
    options.add_argument("--raw", type=Path, help="replay the matching private PDF and HTML cache")
    options.add_argument("--blair", metavar="PLAN")
    options.add_argument("--peabody", metavar="PROGRAM")
    options.add_argument("--hod", nargs=2, metavar=("YEAR", "SEASON"))
    options.add_argument("--courses", nargs="+", metavar="CODE")
    cli.add_argument("--earlier", nargs="*", default=[])
    cli.add_argument("--season", choices=("fall", "spring", "summer"))
    args = cli.parse_args()
    if (args.earlier or args.season) and not args.courses:
        cli.error("--earlier and --season require --courses")
    try:
        result = verify()
        if args.raw:
            result["replay"] = replay(args.raw)
        elif args.blair:
            result = list(blair_terms(args.blair))
        elif args.peabody:
            result = list(peabody_groups(args.peabody))
        elif args.hod:
            result = hod_window(int(args.hod[0]), args.hod[1])
        elif args.courses:
            result = list(r.inspect_term(args.courses, earlier=args.earlier, season=args.season))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(packed(result))


if __name__ == "__main__":
    main()
