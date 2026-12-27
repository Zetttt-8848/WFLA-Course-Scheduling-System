"""Reconstruct a prospective study from a frozen campus file and explicit incidents."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path
import re
from subprocess import CalledProcessError, check_output

from ..baseline.replay import population
from ..campus.protocol import SPEC, PROOFS, digest, freeze, scenarios, verified_scope
from ..campus.runner import ROOT, environment, read
from ..campus.schema import check, day, number, token, tokens, validate

HERE = Path(__file__).resolve().parent
RULES = read(HERE / "protocol.json")
EXPOSURES = read(HERE / "exposures.json")
EXTREME = SPEC["extreme"]["id"]
UNITS = (*scenarios(), EXTREME)
ACTIONS = ("published", "coverage", "balanced", "balanced-2-1", "balanced-1-2")
REPAIRS = tuple(SPEC["repairs"])
TRIGGERS = {
    "instructor_absence": "teachers", "lab_closure": "rooms",
    "building_closure": "buildings", "section_cancelled": "sections",
    "travel_delay": "minutes", "demand_surge": "new_students",
}
EFFECTS = tuple(TRIGGERS.values())
PURPOSE = {"rehearsal": "synthetic", "confirmation": "real_full"}
ENGINE = ("__init__.py", "__main__.py", "custody.py", "registration.py", "service.py",
          "trial.py", "replay.py", "rehearsal.py", "../coordination/fixtures.py")


def instant(timestamp):
    check(isinstance(timestamp, str) and timestamp.endswith("Z"), "UTC time ending Z required")
    result = datetime.fromisoformat(timestamp)
    check(result.utcoffset() == timedelta(), "Invalid UTC time")
    return result


def utc():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def hash_text(value, width=64):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{%d}" % width, value) is not None


def keys(value, expected, description):
    check(isinstance(value, dict) and set(value) == set(expected), "Invalid " + description)


def code_version():
    # Freeze the engine and its synthetic input constructor apart from later publication tools.
    package = {name: (HERE / name).read_text("utf8") for name in ENGINE}
    return digest({"local": package, "campus": environment()["code_sha256"], "rules": RULES,
                   "exposures": EXPOSURES,
                   "ranking": read(HERE.parent / "baseline" / "ranking.json"),
                   "selection": (HERE.parent / "baseline" / "replay.py").read_text("utf8")})


def host():
    try:
        dirty = bool(check_output(["git", "status", "--porcelain", "--", "university/confirmation",
                                   "university/baseline", "university/campus", "university/policies"],
                                  cwd=ROOT, text=True).strip())
    except (OSError, CalledProcessError):
        dirty = None
    return {**environment(), "study_source": code_version(), "study_dirty": dirty,
            "cryptography": version("cryptography")}


def _resource_domains(doc):
    labs = {r["id"] for r in doc["rooms"] if "lab" in r.get("features", [])}
    labs.update(o["room"] for s in doc["sections"] if s["component"] == "LAB"
                or "lab" in s.get("features", []) for o in s["options"] if o.get("room"))
    return dict(rooms=labs, buildings={r["building"] for r in doc["rooms"]},
                teachers={t["id"] for t in doc["teachers"]},
                sections={s["id"] for s in doc["sections"]})


def _required(person, course, aliases):
    return any(r.get("mandatory", True) and len(r["courses"]) == 1 and
               aliases.get(r["courses"][0]) == course for r in person.get("requests", []))


def _recipe(incident, doc, unit, domains, seed):
    keys(incident, (*EFFECTS, "cutoff", "event", "level", "target_course", "basis", "seed"),
         "incident fields")
    kind, severity = unit.split(".") if unit != EXTREME else (EXTREME, "extreme")
    check((incident["event"], incident["level"]) == (kind, severity), "Wrong event or tier")
    check(number(incident["seed"]) and incident["seed"] == seed, "Incident seed changed")
    check(doc["calendar"]["first"] <= day(incident["cutoff"]) <= doc["calendar"]["last"],
          "Cutoff outside the term")
    check(token(incident["basis"]), "Specify a local historic source or an assumption")
    check(number(incident["minutes"], 0, 1440), "Invalid travel increment")
    for field, available in domains.items():
        check(tokens(incident[field]) and set(incident[field]) <= available, "Bad targets in " + field)
    if incident["minutes"]:
        check(any(a != b for a, row in doc["travel"].items() for b in row), "No inter-building link")
    entrants = incident["new_students"]
    check(isinstance(entrants, list), "Missing event roster")
    target = incident["target_course"]
    if entrants:
        aliases = {code: c["id"] for c in doc["courses"] for code in (c["id"], *c.get("aliases", []))}
        check(target in {c["id"] for c in doc["courses"]} and
              any(_required(p, target, aliases) for p in doc["students"]), "Unidentified required course")
        ids = {p["id"] for p in doc["students"]}
        for new in entrants:
            check(token(new["id"]) and new["id"] not in ids and
                  not {"no_demand_reason", "continued_sections"} & new.keys() and
                  _required(new, target, aliases), "Invalid or repeated entrant")
            ids.add(new["id"])
        validate({**doc, "students": doc["students"] + entrants,
                  "population": {**doc["population"],
                                 "enrolled_count": doc["population"]["enrolled_count"] + len(entrants)}})
    else:
        check(target is None, "Spurious target course")
    active = {k for k in EFFECTS if incident[k]}
    if kind == EXTREME:
        check(active == {"buildings"} and set(incident["buildings"]) == domains["buildings"],
              "Extreme must close all teaching sites")
    elif kind == "compound":
        check(len(active) >= 2, "Compound requires multiple disturbances")
    else:
        check(active == {TRIGGERS[kind]}, "Wrong or empty event target")
    return {k: incident[k] if k == "minutes" else len(incident[k]) for k in EFFECTS}


def incident_manifest(doc, recipes, seed):
    keys(recipes, UNITS[1:], "scenario census including the extreme")
    counts, rows = {}, {}
    domains = _resource_domains(doc)
    for unit in UNITS[1:]:
        event = recipes[unit]
        size = _recipe(event, doc, unit, domains, seed)
        previous = counts.get(event["event"])
        if previous:
            check(all(size[k] >= previous[k] for k in EFFECTS), "Decreasing shock count")
        counts[event["event"]] = size
        limit = SPEC["levels"].get(event["level"], {"recovery_seconds": 20, "max_changed_share": 1})
        rows[unit] = dict(recipe=digest(event), size=size, basis=event["basis"],
                          cutoff=event["cutoff"], required=unit != EXTREME,
                          max_changed_share=limit["max_changed_share"],
                          seconds=limit["recovery_seconds"])
    return rows


def register(doc, recipes, *, channel, run_id, variant, normal, remedy, registered_utc, machine):
    check(channel in PURPOSE and doc.get("evidence_type") == PURPOSE[channel],
          "The evidence and study channel disagree")
    check(doc.get("scenario_id") == "normal" and not ({"history", "incident"} & doc.keys()),
          "Start with an undisturbed complete term")
    check(normal in ACTIONS and remedy in REPAIRS and variant in ("development", "stress", "transfer"),
          "Unregistered nomination, repair or budget")
    check(token(run_id) and doc.get("published"), "A study ID and reference timetable are required")
    registered = instant(registered_utc)
    validate(doc)
    frozen = freeze(doc, variant=variant)
    check(frozen["enrolled_count"] == frozen["covered_records"], "Census does not reconcile")
    check(machine["study_source"] == code_version(), "Source tree changed")
    if channel == "confirmation":
        check(registered >= instant(RULES["registered_utc"]) and
              registered.date().isoformat() < doc["calendar"]["first"] and
              doc["term"] != SPEC["term"], "Stale or previously exposed term")
        check(doc["school_id"] in {s["domain"] for s in population()}, "Campus outside ranking scope")
        for item in EXPOSURES:
            if item["school_id"] in ("*", doc["school_id"]):
                check(doc["calendar"]["first"] > item["through"], "Pilot term was exposed")
        check(verified_scope(doc, frozen), "Missing custody or population metadata")
        proof = doc["confirmation"]
        keys(proof["sources"], PROOFS, "source census")
        check(token(proof["registration_ref"]) and all(hash_text(x) for x in proof["sources"].values()),
              "Local source-document digests required")
        check(machine["dirty"] is False and machine["study_dirty"] is False and
              hash_text(machine["commit"], 40), "Clean, versioned code required for confirmation")
    else:
        check(doc["school_id"].endswith(".example"), "Use a fictional institution for rehearsal")
    return dict(protocol=RULES["id"], registration_hash=digest([SPEC, RULES]), channel=channel,
                registered_utc=registered_utc, run_id=run_id, school_id=doc["school_id"], term=doc["term"],
                input_hash=digest(doc), freeze_hash=digest(frozen), N=frozen["N"],
                distinct_enrolled=frozen["covered_records"], duplicates=len(frozen["duplicates"]),
                zero_demand=len(frozen["zero_demand"]), reference=digest(doc["published"]),
                machine=machine, variant=variant, normal=normal, remedy=remedy,
                seed=frozen["seed"], limits=frozen["limits"], normal_actions=list(ACTIONS),
                repairs=list(REPAIRS), recovery_floor=SPEC["recovery_min_percent"],
                new_losses_allowed=SPEC["allowed_newly_unserved"],
                incidents=incident_manifest(doc, recipes, frozen["seed"]))


def rebuild(doc, recipes, study):
    fields = ("channel", "run_id", "variant", "normal", "remedy", "registered_utc", "machine")
    expected = register(doc, recipes, **{name: study[name] for name in fields})
    check(digest(study) == digest(expected), "Sealed population, incidents or configuration changed")
    return expected
