"""Deterministic synthetic inputs. No solver is invoked by this module."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date, timedelta
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from ..baseline.replay import population
from ..campus.protocol import digest
from ..pathways import grouped_directory
from ..policies import load_profiles
from ..trials.registry import variant

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads((HERE / path).read_text("utf8"))


SPEC = read("preregistration.json")
SCENARIOS = tuple(SPEC["scenarios"])
UNDECLARED = "synthetic/undeclared"
NONDEGREE = "synthetic/nondegree"


@lru_cache(maxsize=1)
def _sources():
    historic = {row["domain"]: row for row in population()}
    official = {row["school_id"]: row for row in read("../census/institutions.json")}
    catalogs = {row["school_id"]: row for row in read("../catalogs/coverage.json")}
    info = read("../census/sources.json")
    ef = info["files"]["DRVEF2024"]
    definitions = read("../census/dictionary.json")["institution"]
    fields = {k: definitions[k]["column"] for k in ["undergraduates", *SPEC["controls"]]}
    source = dict(fields=fields, url=ef["url"], sha256=ef["sha256"], term=info["term"],
                  checked=info["extracted_utc"], release=info["release"])
    return historic, official, catalogs, load_profiles(), source


def schools(split=None):
    if split not in (None, "development", "transfer"):
        raise ValueError("Unknown split")
    return [k for k in _sources()[0] if not split or variant(k) == split]


def source(key):
    historic, official, catalogs, profiles, info = _sources()
    if key not in historic:
        raise ValueError("Unknown school")
    stats, catalog = official[key], catalogs[key]
    n = stats["undergraduates"]
    controls = {k: stats[k] for k in SPEC["controls"]}
    if (stats["enrollment_year"] != 2024 or type(n) is not int or n <= 0
            or any(type(v) is not int or v < 0 for v in controls.values()) or sum(controls.values()) != n):
        raise ValueError(f"Missing or unbalanced IPEDS inputs for {key}")
    profile = profiles[key]
    cal = deepcopy(profile["calendar"])
    inferred = cal.get("last") is None
    if inferred:
        cal["last"] = (date.fromisoformat(cal["first"]) +
                       timedelta(days=SPEC["pending_end_days"])).isoformat()
    labels = sorted(grouped_directory(key), key=lambda p: p["program_id"])
    if not labels or len({p["program_id"] for p in labels}) != len(labels):
        raise ValueError("Empty or duplicate directory labels")
    legacy = [{k: x.get(k) for k in ("name", "edition", "url")} for x in historic[key]["majors"]]
    return {
        "school_id": key, "split": variant(key), "N": n, "counts": controls,
        "actual_demand_population": None, "observed_major_year_counts": None,
        "ipeds": dict(**info, unitid=stats["unitid"], scope=stats["scope"]),
        "calendar": cal, "calendar_system": profile["system"], "end_assumed": inferred,
        "calendar_source": profile["sources"][cal["source"]],
        "calendar_version": profile["version"], "legacy_paths_only": legacy,
        "labels": labels, "catalog": {k: catalog[k] for k in (
            "program_file", "term", "official_total", "comparable", "official_measure",
            "verified_programs", "scope", "gaps", "source_ids")},
    }


def _permutation(key, ids, year):
    return sorted(ids, key=lambda k: digest([SPEC["seed"], key, year, k]))


def roster(src):
    """Controls preserve only reporting strata. Program and year assignments are artificial."""
    key = src["school_id"]
    ids = [row["program_id"] for row in src["labels"]]
    orders = {year: _permutation(key, ids, year) for year in range(1, 6)}
    counters = Counter()
    people = []
    for stage in SPEC["controls"]:
        for j in range(src["counts"][stage]):
            uid = len(people) + 1
            rand = sha256(f"{SPEC['seed']}/{key}/{uid}".encode()).digest()
            if stage == "non_seeking":
                year = 0
            elif stage == "first_time":
                year = 1
            elif stage == "transfer_in":
                year = 2 + j % 3
            else:
                year = 5 if j % 13 == 12 else 2 + (j - j // 13) % 3
            duration = 0 if not year else 5 if year == 5 or rand[0] < 21 else 4
            pace = "co-op" if rand[1] < 12 else "nonstandard" if rand[1] < 26 else "regular"
            if not year:
                majors = [NONDEGREE]
            elif rand[2] < (32 if year == 1 else 5):
                majors = [UNDECLARED]
            else:
                pos = counters[year] % len(ids)
                counters[year] += 1
                majors = [orders[year][pos]]
                if len(ids) > 1 and rand[3] < 17:
                    majors.append(orders[year][(pos + 1 + rand[4] % (len(ids) - 1)) % len(ids)])
            # Synthetic bands are unrelated to the semantics of directory titles.
            band = (int(sha256(majors[0].encode()).hexdigest()[:8], 16) + year +
                    rand[5] % SPEC["bands"]) % SPEC["bands"]
            block = ("A" if rand[6] < 3 else "E" if pace == "co-op" or rand[6] < 20
                     else "F" if rand[6] < 38 else None)
            people.append({
                "id": uid, "stage": stage, "year": year, "duration": duration,
                "pace": pace, "majors": majors, "band": band, "blocked": block,
                "ready": rand[7] != 0, "preferred": rand[8] % 2,
                "alternate": rand[9] >= 48, "credits": 10,
            })
    if len(people) != src["N"]:
        raise ValueError("Population mismatch")
    return people


def margins(src, people):
    """Retain overlapping label counts, unique people and differences on separate axes."""
    stats = Counter(p["stage"] for p in people)
    rows = {}
    for key in [x["program_id"] for x in src["labels"]] + [UNDECLARED, NONDEGREE]:
        rows[key] = {"main": 0, "second": 0, "year": [0] * 6,
                     "strata": dict.fromkeys(SPEC["controls"], 0),
                     "observed_count": None, "difference_from_observed": None}
    for p in people:
        for i, label in enumerate(p["majors"]):
            row = rows[label]
            row["main" if i == 0 else "second"] += 1
            row["strata"][p["stage"]] += 1
            row["year"][p["year"]] += 1
    return {
        "enrollment_delta": len(people) - src["N"],
        "strata": {k: {"observed_2024": v, "synthetic": stats[k], "delta": stats[k] - v}
                   for k, v in src["counts"].items()},
        "programs": rows, "memberships": sum(len(p["majors"]) for p in people),
        "double_major": sum(len(p["majors"]) == 2 for p in people),
        "directory_labels": len(src["labels"]),
        "labels_in_requests": sum(bool(rows[x["program_id"]]["main"] + rows[x["program_id"]]["second"])
                                  for x in src["labels"]),
        "legacy_reference_count": len(src["legacy_paths_only"]),
    }


def resources(n, scenario):
    """Identical physical units in each family. Shared across slots, courses and majors."""
    config = SPEC["scenarios"][scenario]
    seats = SPEC["room_seats"]
    bands = SPEC["bands"]

    def buffered(family):
        base = 200 * seats[family]
        return (SPEC["resource_percent"] * n + base - 1) // base + (0 if family == "east" else bands - 1)

    standard = {k: buffered(k) for k in seats}
    counts = dict(standard)
    if config["rounding"] == "floor":
        counts["lab"] = config["lab_percent"] * n // (200 * seats["lab"])
    elif config["lab_percent"] != SPEC["resource_percent"]:
        raise ValueError("Buffered lab ratio must match the standard ratio")
    rooms, staff, pools = {}, {}, {}
    for family, number in counts.items():
        for i in range(number):
            rooms[f"R-{family}-{i}"] = {
                "capacity": seats[family], "site": "east" if family == "east" else "west",
                "family": family, "slots": {"east": "AB", "west": "ABCD", "lab": "EF"}[family],
            }
    for role, family, slots in [("core", "east", "AB"), ("lecture", "west", "AB"),
                                ("elective", "west", "CD"), ("lab", "lab", "EF")]:
        for i in range(standard[family]):
            staff[f"T-{role}-{i}"] = {"qualified": role, "slots": slots, "max_sections": 2}
        for b in (range(bands) if role in ("lecture", "lab") else [None]):
            for track, slot in enumerate(slots[::-1] if role == "lecture" else slots):
                key = f"{role}-{b if b is not None else 'all'}-{track}"
                course = f"PATH-{b}" if b is not None else "CORE" if role == "core" else f"OPT-{track}"
                pools[key] = {
                    "role": role, "course": course, "room_family": family, "slot": slot,
                    "track": track, "band": b, "seats": seats[family],
                    "site": "east" if family == "east" else "west",
                }
    return dict(rooms=rooms, staff=staff, pools=pools)


def build(key, scenario="normal"):
    if scenario not in SCENARIOS:
        raise ValueError("Unregistered scenario")
    src = source(key)
    people = roster(src)
    return {
        "schema": SPEC["id"], "school_id": key, "term": SPEC["term"], "scenario_id": scenario,
        "evidence_type": "synthetic", "source": src, "design_hash": digest(SPEC),
        "calendar": deepcopy(src["calendar"]), "students": people, "margins": margins(src, people),
        "slots": deepcopy(SPEC["slots"]), "travel": SPEC["travel_minutes"],
        "credits": deepcopy(SPEC["credits"]), "intensity": deepcopy(SPEC["intensity"]),
        **resources(len(people), scenario),
    }


def manifest(doc):
    n = len(doc["students"])
    if doc["source"]["N"] != n or doc["evidence_type"] != "synthetic":
        raise ValueError("Malformed synthetic unit")
    return dict(schema=SPEC["id"], evidence_type="synthetic", school_id=doc["school_id"],
                term=doc["term"], scenario_id=doc["scenario_id"], split=doc["source"]["split"],
                source_hash=digest(doc["source"]), design_hash=digest(SPEC),
                N=n, K=None, actual_N=None, pass_95=None, input_hash=digest(doc),
                demand_hash=digest(doc["students"]), limits=deepcopy(SPEC["limits"]), seed=SPEC["seed"])
