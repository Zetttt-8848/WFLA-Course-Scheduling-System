"""Compare current USC Marshall sample Fall columns to the 2026 campus release."""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..dornsife_fall import screen
from ..marshall import records as mar, source
from ..westwood.proof import seal
from . import search

RELEASE = Path(__file__).parent / "data"
SEAL = "0dbacf90a7521cef68be5e390a1714a0d57f2e9eb03db1cab2ee4e2a6875a590"
VERSION = "usc-marshall-fall-v1"
SCHOOL = "usc.edu"
TERM = "2026-fall"
REVIEW = "2026-12-26"
ALTERNATES = {"ECON 351x": "ECON 351", "ECON 352x": "ECON 352"}
SUFFIX = {"url": "https://arr.usc.edu/registration-services/", "line": 224,
          "meaning": "restricted_course_review_description", "method": "public_index_review",
          "source_sha256": None, "reviewed": REVIEW}
GAPS = (0, 15)


def inputs():
    """Course and one-of positions only. Show all removed positions and do not supply unobserved components."""
    for p in mar.load_paths():
        if p["scope"] != source.CURRENT:
            continue
        for t in p["terms"]:
            if t["season"] != "fall":
                continue
            open_rows = [s for s in t["items"] if s["kind"] not in mar.NOT_COURSE]
            accepted, outside = [], []
            for s in open_rows:
                if s["kind"] in mar.ELIGIBLE and "optional" not in s["flags"]:
                    require(s["units"] and s["units"][0] == s["units"][1], "review non-scalar slot")
                    accepted.append({"slot": s["slot"], "labels": s["codes"],
                                     "units": [s["units"][0]], "flags": s["flags"]})
                else:
                    outside.append([s["slot"], s["kind"], s["flags"]])
            sid = p["id"] + "-y" + str(t["year"])
            yield {"id": sid, "path": p["id"], "program_id": p["program_id"], "tag": p["tag"], "url": p["url"],
                   "year": t["year"], "column": t["column"], "entry_column": t["column"] == 1,
                   "transfer": p["variant"] == "transfer", "accepted": accepted, "outside": outside,
                   "internship_warning": any("CTPR 410" in x["labels"] for x in accepted)}


def scenarios(case):
    codes = {c for i in case["accepted"] for c in i["labels"]}
    modes = ["literal"]
    if codes.intersection(ALTERNATES):
        modes.append("x_suffix_review")
    if case["internship_warning"]:
        modes.append("exclude_disputed_internship")
    for mode in modes:
        slots = {}
        for slot in case["accepted"]:
            labels = slot["labels"]
            if mode == "x_suffix_review":
                labels = [ALTERNATES.get(c, c) for c in labels]
            if mode == "exclude_disputed_internship" and labels == ["CTPR 410"]:
                continue
            slots[slot["slot"]] = {**slot, "labels": labels}
        for gap in GAPS:
            yield mode, gap, slots


def _models():
    index, groups = screen.load_index()
    observed = {}
    sections = {code: {s["section"]: s for s in rows} for code, rows in groups.items()}

    @lru_cache(maxsize=300)
    def candidates(label, units, gap):
        meta, opts = screen.candidate_set(index, groups, label, units, gap)
        require(not opts or meta["match"] == "exact", "review more aliases")
        observed[label, units, gap] = {**meta, "gap": gap, "request_units": units}
        return opts

    results, patterns = [], {}
    for case in inputs():
        for mode, gap, slots in scenarios(case):
            allowed = {k: [x for code in v["labels"] for x in candidates(code, v["units"][0], gap)]
                       for k, v in slots.items()}
            row = {"id": case["id"], "mode": mode, "gap": gap, "sizes": [[k, len(v)] for k, v in allowed.items()],
                   "status": "unrepresented", "trial": None}
            if allowed and all(allowed.values()):
                key = (gap, tuple((i, tuple(o["labels"]), o["units"][0]) for i, o in slots.items()))
                if key not in patterns:
                    patterns[key] = search.enumerate_times(allowed, sections, gap)
                result = patterns[key]
                row.update(status="nonoverlap" if result["without_overlap"] else "clock_conflict", trial=result)
                for point in result["frontier"]:
                    search.verify_result(point, groups, index, slots, gap)
            elif not allowed:
                row["status"] = "no_named_requirement"
            results.append(row)
    return results, [observed[k] for k in sorted(observed)]


def cases(folder=RELEASE):
    return read_rows(folder / "cases.jsonl")


def panels(folder=RELEASE):
    return read_rows(folder / "panels.jsonl")


def compare(folder=RELEASE, *, gap=0, mode="literal"):
    """Literal is the baseline. Each sensitivity replaces the applicable cases only."""
    require(gap in GAPS and mode in {"literal", "x_suffix_review", "exclude_disputed_internship"}, "unknown selector")
    lookup = {(r["id"], r["mode"]): r for r in cases(folder) if r["gap"] == gap}
    for sample in inputs():
        key = sample["id"]
        result = lookup.get((key, mode), lookup[key, "literal"])
        yield {**sample, **result}


def _summary(rows):
    good = [c for c in rows if c["status"] == "nonoverlap"]
    return {"columns": len(rows), "states": dict(Counter(c["status"] for c in rows)),
            "programs_with_a_pattern": len({c["program_id"] for c in good}),
            "no_outside_and_has_a_pattern": sum(not c["outside"] and c["mode"] != "exclude_disputed_internship"
                                                for c in good),
            "with_an_icon_free_pattern": sum(c["trial"]["without_overlap_or_badge"] > 0 for c in good)}


def manifest(folder=RELEASE):
    rows = list(inputs())
    sources = panels(folder)
    trials = cases(folder)
    expected = {(r["id"], mode, gap): slots for r in rows for mode, gap, slots in scenarios(r)}
    require(len(expected) == len(trials) and expected.keys() == {(r["id"], r["mode"], r["gap"]) for r in trials},
            "missing trial")
    for r in trials:
        slot_ids = set(expected[r["id"], r["mode"], r["gap"]])
        require(slot_ids == {k for k, _ in r["sizes"]}, "slot mismatch")
        trial = r["trial"]
        if trial:
            require(trial["product"] >= trial["without_overlap"] >= trial["without_overlap_or_badge"] >= 0,
                    "inconsistent counts")
            costs = [v["cost"] for v in trial["frontier"]]
            require(bool(costs) == bool(trial["without_overlap"]) and costs == search.pareto(costs), "frontier")
            for point in trial["frontier"]:
                require({k for k, _, _ in point["selection"]} == slot_ids and
                        0 <= point["no_badge"] <= point["combinations"], "selection shape")
    by_spec = {}
    for mode in ("literal", "x_suffix_review", "exclude_disputed_internship"):
        for gap in GAPS:
            values = list(compare(folder, gap=gap, mode=mode))
            by_spec[f"{mode}_{gap}"] = {
                "all": _summary(values), "entry": _summary([v for v in values if v["entry_column"]]),
                "freshman": _summary([v for v in values if v["year"] == 1])}
    summary = {"plans": len({v["path"] for v in rows}), "program_ids": len({v["program_id"] for v in rows}),
               "fall_columns": len(rows), "trials": len(trials), "named_slots": sum(len(c["accepted"]) for c in rows),
               "outside_slots": sum(len(c["outside"]) for c in rows),
               "distinct_requested_labels": len({k for v in rows for i in v["accepted"] for k in i["labels"]}),
               "frontier_witnesses": sum(len(r["trial"]["frontier"]) for r in trials if r["trial"]),
               "scopes": by_spec}
    return {"version": VERSION, "school_id": SCHOOL, "term": TERM, "reviewed": REVIEW,
            "status": "partial_model_only", "costs": list(search.COST), "window": search.WINDOW,
            "objective": search.FRONTIER, "files": {p: seal(folder / p) for p in ("cases.jsonl", "panels.jsonl")},
            "suffix_review": SUFFIX, "conditional_aliases": ALTERNATES, "plans_release": mar.SEAL,
            "input_sha256": digest(packed(rows).encode()), "summary": summary}


def publish(folder):
    require(not folder.exists(), "new folder required")
    trials, sources = _models()
    folder.mkdir(parents=True, exist_ok=False)
    write_rows(folder / "cases.jsonl", trials)
    write_rows(folder / "panels.jsonl", sources)
    write_json(folder / "coverage.json", manifest(folder))
    return seal(folder / "coverage.json")


def verify(folder=RELEASE, *, deep=False):
    path = folder / "coverage.json"
    require(seal(path) == SEAL, "release checksum")
    report = read_json(path)
    require(report == manifest(folder), "changed chart or comparison")
    if deep:
        trials, sources = _models()
        require(cases(folder) == trials and panels(folder) == sources, "changed inventory or search")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": TERM, "scenario_id": "usc_marshall_time_frontiers",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "unknown_links_clearance_rooms_other_terms_and_actual_participation",
           "artifact_path": "university/catalogs/pathways/marshall_fall/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--deep", action="store_true")
    args = cli.parse_args()
    print(publish(args.out) if args.out else packed(verify(deep=args.deep)))
