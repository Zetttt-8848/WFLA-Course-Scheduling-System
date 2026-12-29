"""Bounded public archive. Timetable entries, teaching labels and source-to-ordinal maps stay local."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from itertools import product
from math import isfinite
from pathlib import Path
import re

from ...campus.protocol import digest
from ...campus.runner import read
from ...policies import austin, austin_notes
from .audit import LOSS
from .source import CFG, HERE, ROOMS

ARCHIVE = HERE / "interruption-results.json"
ROOT = HERE.parents[1]
EQUIPMENT = "b76acd37034584c04a08ff6bc3930b5479aa17439952ef030e5714d24bc8c4f3"
NUMBERS = frozenset("""
    bundles covered unserved upper minimum_cross_at_upper crossing_bundles possible_alone joint_bundles
    ug_component_dates ug_moved ug_unserved ug_crossing ug_missing_label ug_gross_minutes ug_lost_minutes
    other_component_dates other_moved ug_registrations ug_changed_registrations ug_with_loss
    labels labels_moved labels_crossing labels_lost label_days_moved
""".split())
ANSWER = {"NOT_APPLICABLE", "NO_EDGES", "OPTIMAL", "FEASIBLE"}
FAILURE = {"TIMEOUT", "UNKNOWN", "MODEL_INVALID", "INFEASIBLE", "ERROR", "INTERRUPTED"}


def source_files():
    files = [HERE / f for f in ("interruption.py", "interruption.json", "moody.json", "holds.py",
                               "moody.py", "verify_holds.py")]
    files.extend(sorted((HERE / "incident").glob("*.py")))
    files.extend(HERE.parent / "policies" / f for f in (
        "__init__.py", "profiles.json", "austin.py", "austin_print.py", "austin_notes.py",
        "austin_rotation.py", "austin_notes_manifest.json", "austin_print_manifest.json"))
    files.extend(HERE.parent / "campus" / f for f in ("protocol.py", "runner.py"))
    return {p.relative_to(ROOT).as_posix(): p for p in files}


def fingerprint():
    return dict(protocol=digest(CFG), analysis=digest({k: f.read_text("utf8")
                                                        for k, f in source_files().items()}))


def inputs():
    return dict(pdf=austin.DIGEST, projection=austin.manifest()["projection_sha256"],
                notes=austin_notes.manifest()["notes_sha256"], room_snapshot=digest(ROOMS),
                equipment=EQUIPMENT, rooms=38, ug_components=576, other_components=110,
                rotation_variants_equal=True, incomplete_clocks=0, source_pages=39)


def keys():
    yield from product([*sorted(ROOMS["places"]), *CFG["buildings"]], CFG["through"], CFG["policies"])


def nonnegative(x):
    return type(x) in (float, int) and isfinite(x) and x >= 0


def utc(s):
    stamp = datetime.fromisoformat(s)
    if stamp.utcoffset() is None or stamp.utcoffset().total_seconds() != 0:
        raise ValueError("UTC timestamp required")
    return stamp


def threshold(a):
    return 100 * a["covered"] >= 95 * a["bundles"] if a and a["bundles"] else None


def timely(record, session):
    peak = record["peak_mib"]
    return (record["status"] in ANSWER and peak is not None and 0 < peak <= CFG["memory_mib"]
            and session["setup_s"] + record["elapsed_s"] <= CFG["seconds"])


def validate_session(s):
    if (set(s) != {"started", "freeze", "setup_s", "environment", "protocol", "analysis", "sources"}
            or not re.fullmatch("[0-9a-f]{40}", s["freeze"])
            or utc(s["started"]) <= utc(CFG["registered_utc"]) or not nonnegative(s["setup_s"])
            or s["sources"] != inputs() or set(s["environment"]) != {
                "system", "os_release", "machine", "logical_cpus", "python", "ortools", "beautifulsoup4"}):
        raise ValueError("Invalid input edition, run context or machine record")
    if any(s[k] != v for k, v in fingerprint().items()):
        raise ValueError("Different code or protocol")


def validate_counts(a, ranks, status, closure, policy):
    if (set(a) != NUMBERS | {"losses"} or set(a["losses"]) != set(LOSS)
            or not all(type(v) is int and v >= 0 for v in [*(a[k] for k in NUMBERS), *a["losses"].values()])):
        raise ValueError("Unknown or invalid room metric")
    n, k = a["bundles"], a["covered"]
    if (type(ranks) is not list or len(ranks) != n
            or any(type(v) is not int or not 0 <= v < 38 for v in ranks)
            or k != sum(bool(v) for v in ranks) or k + a["unserved"] != n
            or sum(a["losses"].values()) != n - k
            or not k <= a["upper"] <= a["possible_alone"] <= n
            or a["losses"]["competition"] != a["possible_alone"] - k
            or (status == "NOT_APPLICABLE") != (n == 0)
            or (status == "NO_EDGES") != (n > 0 and not a["possible_alone"])):
        raise ValueError("Incorrect denominator, rank witness, loss partition or bound")
    if (status != "FEASIBLE" and (k, a["ug_crossing"]) != (a["upper"], a["minimum_cross_at_upper"])
            or k == a["upper"] and a["ug_crossing"] < a["minimum_cross_at_upper"]):
        raise ValueError("Optimality claim disagrees with the separate bound")
    if (not a["crossing_bundles"] <= k <= a["ug_moved"] <= a["ug_component_dates"]
            or not a["crossing_bundles"] <= a["ug_crossing"] <= a["ug_moved"]
            or a["ug_component_dates"] != a["ug_moved"] + a["ug_unserved"]
            or a["ug_unserved"] < n - k or a["joint_bundles"] > n
            or a["ug_missing_label"] > a["ug_component_dates"] or a["ug_gross_minutes"] < a["ug_component_dates"]
            or a["ug_lost_minutes"] > a["ug_gross_minutes"] or a["ug_lost_minutes"] < a["ug_unserved"]
            or a["other_moved"] > a["other_component_dates"]
            or not a["ug_changed_registrations"] <= a["ug_registrations"] <= a["ug_component_dates"]
            or a["ug_changed_registrations"] > a["ug_moved"] or a["ug_with_loss"] > a["ug_unserved"]
            or a["ug_with_loss"] > a["ug_registrations"]
            or a["ug_registrations"] > a["ug_changed_registrations"] + a["ug_with_loss"]
            or not a["labels_crossing"] <= a["labels_moved"] <= a["labels"]
            or a["labels_lost"] > a["labels"] or a["labels_moved"] > a["label_days_moved"]
            or a["labels"] > a["labels_moved"] + a["labels_lost"]):
        raise ValueError("Impossible activity or teaching-label totals")
    if (policy != "campus" and (a["ug_crossing"] or a["minimum_cross_at_upper"])
            or policy == "none" and a["losses"]["no_reallocation"] != n
            or closure in CFG["buildings"] and (policy == "local" and k
                                                  or a["crossing_bundles"] != k
                                                  or a["ug_crossing"] != a["ug_moved"])):
        raise ValueError("Contradiction with intervention policy")


def validate(record, key, session):
    r = record
    if (set(r) != {"key", "started", "session", "status", "elapsed_s", "proposal_s", "peak_mib",
                   "ranks", "metrics", "error"} or r["key"] != list(key)
            or r["session"] != digest(session) or utc(r["started"]) < utc(session["started"])
            or r["status"] not in ANSWER | FAILURE):
        raise ValueError("Changed run key, context, time or status")
    if r["status"] == "INTERRUPTED":
        if any(r[k] is not None for k in ("elapsed_s", "proposal_s", "peak_mib")):
            raise ValueError("No invented timing for interrupted trials")
    elif (not nonnegative(r["elapsed_s"]) or not nonnegative(r["proposal_s"])
          or r["proposal_s"] > r["elapsed_s"] or r["peak_mib"] is not None and not nonnegative(r["peak_mib"])):
        raise ValueError("Invalid resource record")
    if r["status"] in FAILURE:
        if r["ranks"] is not None or r["metrics"] is not None or not re.fullmatch(r"[a-zA-Z_]+", r["error"]):
            raise ValueError("Unverified outcome or unsafe failure log")
        return
    if r["error"] is not None:
        raise ValueError("A checked proposal cannot carry an error")
    validate_counts(r["metrics"], r["ranks"], r["status"], key[0], key[2])


def reconcile(records):
    """Policies share the damage set. Buildings sum their rooms, including zero-damage rooms."""
    counts = {}
    bounds = {}
    for r in records:
        closure, through, policy = r["key"]
        a = r["metrics"]
        if a is None:
            continue
        ref = (closure, through)
        bounds[ref, policy] = a["upper"]
        fixed = tuple(a[k] for k in ("bundles", "joint_bundles", "ug_component_dates",
                                      "ug_gross_minutes", "ug_missing_label", "other_component_dates"))
        if counts.setdefault(ref, fixed) != fixed:
            raise ValueError("Damage depends on the chosen policy")
        if policy == "none" and (a["labels_moved"] or a["other_moved"]):
            raise ValueError("Unchanged policy moved activities")
    for ref in counts:
        if bounds.get((ref, "none"), 0) or bounds.get((ref, "local"), 0) > bounds.get(
                (ref, "campus"), counts[ref][0]):
            raise ValueError("A larger admissible room set lowered the exact upper bound")
    for through, building in product(CFG["through"], CFG["buildings"]):
        sub = [(k, through) for k in ROOMS["places"] if k.startswith(building + " ")]
        full = building, through
        if full in counts and all(x in counts for x in sub):
            if tuple(map(sum, zip(*(counts[x] for x in sub), strict=True))) != counts[full]:
                raise ValueError("Building damage differs from the sum of its rooms")
    for closure in [*ROOMS["places"], *CFG["buildings"]]:
        series = [counts[closure, t] for t in CFG["through"] if (closure, t) in counts]
        if any(list(seq) != sorted(seq) for seq in zip(*series)):
            raise ValueError("A longer interruption dropped an earlier claim")


def checked(data, audit=None):
    p = data["payload"]
    if (set(data) != {"payload", "sha256"} or data["sha256"] != digest(p)
            or set(p) != {"sessions", "records"} or not p["sessions"]
            or {r["session"] for r in p["records"]} != set(p["sessions"])):
        raise ValueError("Changed archive or inconsistent session references")
    for name, s in p["sessions"].items():
        if digest(s) != name:
            raise ValueError("Changed session identity")
        validate_session(s)
    for key, r in zip(keys(), p["records"], strict=True):
        validate(r, key, p["sessions"][r["session"]])
        if audit is not None and r["status"] in ANSWER:
            metrics = audit.check(audit.select(*key), r["ranks"])
            if metrics != r["metrics"]:
                raise ValueError("Independent minute or objective replay failed for " + str(key))
    reconcile(p["records"])
    return p


def load(path=ARCHIVE, audit=None):
    return checked(read(Path(path)), audit)


def outcomes(p):
    for r in p["records"]:
        s = p["sessions"][r["session"]]
        closure, through, policy = r["key"]
        a = r["metrics"]
        within = timely(r, s)
        status = ("simulation_unresolved" if a is None else "simulation_not_applicable" if not a["bundles"]
                  else "simulation_checked" if within else "simulation_over_budget")
        yield dict(
            school_id=CFG["school_id"], term=CFG["term"], evidence_type=CFG["evidence_type"],
            scenario_id=f"moody-{closure.replace(' ', '-')}-{through}", run_id=CFG["version"] + "-" + policy,
            coverage=dict(unit="room_bundle_date", method=policy, timely=within, solver=r["status"],
                          room_only_95=threshold(a) if within else None, counts=a),
            N=None, K=None, hard_violations=None, pass_95=None, student_load_p95=None,
            instructor_load_p95=None, affected=None, recovered=None, newly_unserved=None,
            runtime_s=None if r["elapsed_s"] is None else s["setup_s"] + r["elapsed_s"], status=status,
            blocker="no_authorized_booking_rights_student_demand_roster_or_travel_records",
            artifact_path="university/longhorn/interruption-results.json")


def summary(p):
    outcomes_list = list(outcomes(p))
    return dict(records=len(outcomes_list), incidents=len({r["scenario_id"] for r in outcomes_list}),
                statuses=dict(Counter(r["status"] for r in outcomes_list)),
                solver=dict(Counter(r["coverage"]["solver"] for r in outcomes_list)),
                room_only_95=dict(Counter(r["coverage"]["method"] for r in outcomes_list
                                         if r["coverage"]["room_only_95"])),
                campus_acceptance=None)
