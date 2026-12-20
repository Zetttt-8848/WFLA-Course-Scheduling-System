"""Seal inputs independently of execution. No real-school certification path."""
from __future__ import annotations

import json
from pathlib import Path

from ..campus.protocol import digest, freeze, seal
from . import SCENARIOS, STUDY, build
from .cohort import read


def variant(name):
    return "development" if name in STUDY["development_only"] else STUDY["variant"]


def entry(doc):
    name = doc["evidence"]["scenario"]
    frozen = freeze(doc, variant=variant(name))
    return {
        "scenario": name, "manifest_hash": digest(frozen),
        **{k: frozen[k] for k in ("variant", "limits", "seed", "input_hash", "demand_hash", "N")},
        "requests": doc["evidence"]["request_groups"],
        "section_count": len(doc["sections"]), "course_count": len(doc["courses"]),
        "rooms": len(doc["rooms"]), "options": len(doc["patterns"]),
        "modeled_credit_hours": doc["evidence"]["included_credit_hours"],
        "sample_credit_hours": doc["evidence"]["sample_credit_hours"],
        "upper_bound_complete": doc["evidence"]["model_bounds"]["upper_bound_complete"],
    }


def registration():
    """Call only to prepare a NEW registration for separate review before any runs."""
    return {"id": STUDY["id"], "study_hash": digest(STUDY),
            "units": {name: entry(build(name)) for name in SCENARIOS}}


def checked(name):
    doc = build(name)
    registry = read("registry.json")
    if (registry["id"] != STUDY["id"] or registry["study_hash"] != digest(STUDY)
            or registry["units"].get(name) != entry(doc)):
        raise ValueError("Inputs or limits changed since registration")
    return doc


def write(path, obj):
    with Path(path).open("x", encoding="utf8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=2)
        f.write("\n")


def generate(name, out):
    doc = checked(name)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    seal(doc, out / "manifest.json", variant(name))
    write(out / "instance.json", doc)
    write(out / "coverage.json", doc["evidence"])
    return entry(doc)


def run(name, mode, out):
    from ..campus.runner import write_run
    if mode not in STUDY["modes"]:
        raise ValueError("Unregistered Illinois mode")
    doc = checked(name)
    write_run(out, doc, variant=variant(name), mode=mode)
    return replay(out)


def replay(out):
    from ..campus.runner import read as unique_json, verify_run
    out = Path(out)
    doc = unique_json(out / "instance.json")
    name = doc["evidence"]["scenario"]
    frozen = unique_json(out / "manifest.json")
    if (digest(doc) != digest(checked(name)) or
            digest(frozen) != digest(freeze(doc, variant=variant(name)))):
        raise ValueError("Different inputs or registration")
    result = unique_json(out / "run.json")
    raw = result["solver"]
    mode = raw["mode"]
    if mode not in STUDY["modes"]:
        raise ValueError("Mode outside this study")
    if (raw["seed"] != frozen["seed"] or
            any(raw[k] != value for k, value in frozen["limits"].items())):
        raise ValueError("Solver configuration differs from the registered limits")
    summary = verify_run(out)
    count = summary.get("K")
    if summary.get("pass_95") is not None:
        raise ValueError("Simulation must never certify an institution")
    if count is not None and count > doc["evidence"]["model_bounds"]["upper_bound_complete"]:
        raise ValueError("Candidate exceeds a necessary component bound")
    shifts = None
    if (out / "timetable.json").exists():
        plan = unique_json(out / "timetable.json")
        shifts = sorted(s for s, option in plan["open"].items() if option == "hypothetical")
        if mode == "published" and shifts:
            raise ValueError("Published arm used an assumed retiming")
    return {"scenario": name, "mode": mode, "evidence_type": doc["evidence_type"],
            "solver_status": raw["status"], "assumed_retimings": shifts, **summary}
