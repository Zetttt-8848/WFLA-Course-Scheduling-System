"""One registered attempt per non-vetoed panel. The exported aggregate edits are replayable."""
from __future__ import annotations

from datetime import datetime, timezone
from itertools import product
from math import isfinite
from time import monotonic

from ...campus.protocol import digest
from ...campus.runner import environment, peak_mib, read, save
from .. import retime_run as prior
from . import audit, bounds, calendar_check, screen
from .source import (BASE, CFG, CONTROL, DESIGN, HERE, POLICIES, PROTOCOL,
                     pairs, require, summary)

RELEASE = HERE / "results.json"
HISTORY = BASE / "retime_results.json"


def now():
    return datetime.now(timezone.utc).isoformat()


def check_time(value):
    return type(value) in (int, float) and isfinite(value) and value >= 0


def fingerprint():
    files = [HERE / f"{f}.py" for f in (
        "source", "screen", "model", "calendar_check", "audit", "bounds", "archive", "__main__")]
    files += [BASE / f"{f}.py" for f in (
        "econ_check", "econ_solver", "econ_grid", "econ_run", "econ_follow",
        "retime_grid", "retime_review", "retime_run")]
    files += [BASE.parent / "policies" / f"{f}.py" for f in (
        "__init__", "berkeley_booking", "berkeley_staff", "berkeley_machine_structures",
        "berkeley_room_audit")]
    files += [BASE.parent / "census" / "faculty_detail" / "extension" / f"berkeley_econ_{f}.py"
              for f in ("current", "dates", "finals")]
    return digest({p.relative_to(BASE.parent).as_posix(): p.read_text("utf8") for p in files})


def inputs():
    v3 = read(HISTORY)
    require(v3["hash"] == CFG["prior"] == digest(v3["payload"]), "Unexpected v3 archive")
    first = read(prior.PARENT)
    require(first["hash"] == v3["payload"]["registration"]["inputs"]["prior"], "Changed v1 source")
    origins = [dict(name=c["scenario_id"], N=c["N"], complete=sum(map(bool, p)),
                    requests=c["roster_hash"], protected=digest(p))
               for c, p in prior.baselines(first, False)]
    require(len(origins) == 18 and len(set(o["name"] for o in origins)) == 18,
            "Missing or repeated denominator")
    return dict(protocol=PROTOCOL, v3=v3["hash"], v1=first["hash"], source=fingerprint(),
                data=summary(), origins=origins, policies=list(POLICIES), lectures=list(pairs()),
                fixed_transfers={str(g): screen.shared_conflicts(g) for g in DESIGN["travel_minutes"]})


def registration():
    panel = screen.preflight()
    calendar_check.validate_screen(panel)
    stamp = inputs()
    for key, case in stamp["fixed_transfers"].items():
        view = calendar_check.faculty(CONTROL, int(key))
        require(view["blocked"] == case, "Shared commitment scan differs")
    return dict(inputs=stamp, screen=panel, environment=environment(), utc=now())


def entries():
    for c, original in prior.baselines(read(prior.PARENT), True):
        yield c, original, CONTROL, "fixed"
        for a, b in product(pairs(), POLICIES):
            yield c, original, a, b


def control():
    return dict(discussions=screen.fixed_discussions(), changes=[])


def task(case, original, pair, mode, key):
    return dict(case=case["scenario_id"], pair=pair, policy=mode, origin=digest(original),
                base=sum(bool(x) for x in original), N=case["N"], registration=key,
                fixed_conflicts=screen.shared_conflicts(case["gap"]))


def attempt(case, original, pair, mode):
    from .model import solve
    if screen.lecture_veto(pair):
        return dict(status="SCREENED", reasons=list(screen.lecture_veto(pair))), None
    if mode == "fixed":
        return dict(status="CONTROL"), control()
    candidate, log = solve(case, pair, mode, original)
    return log, candidate


def validate_log(log, witness, pair, mode):
    require(type(log) is dict and log.get("status") in {
        "SCREENED", "CONTROL", "OPTIMAL", "FEASIBLE", "INFEASIBLE", "UNKNOWN"}, "Invalid search")
    status = log["status"]
    blocked = calendar_check.physical(pair)
    if status == "SCREENED" or blocked:
        require(status == "SCREENED" and blocked and log == dict(status=status, reasons=blocked)
                and witness is None, "Invalid timing veto")
        return
    if status == "CONTROL" or mode == "fixed":
        require(status == "CONTROL" and mode == "fixed" and pair == CONTROL
                and digest(witness) == digest(control()), "Changed historical control")
        return
    found = status in {"FEASIBLE", "OPTIMAL"}
    require(found == (witness is not None) and all(check_time(log[k]) for k in ("total_s", "engine_s"))
            and log["total_s"] >= log["engine_s"]
            and all(type(log[k]) is int and log[k] >= 0 for k in (
                "variables", "constraints", "groups", "conflicts", "branches")), "Bad solver record")
    if found:
        require(type(log["objective"]) is int and type(log["bound"]) in (int, float)
                and isfinite(log["bound"]) and log["bound"] >= log["objective"] - 1e-5
                and (status != "OPTIMAL" or abs(log["bound"] - log["objective"]) <= 1e-5),
                "Invalid reported objective")
    else:
        require(log["objective"] is None and log["bound"] is None, "Unsolved objective")


def condensed(checked):
    """Larger per-group tables and distributions are regenerated from aggregate edits."""
    worst = checked["worst"]
    extra = checked["teachers"]["shared"]
    pair = next((r for r in checked["groups"] if set(r["courses"]) == {"ECON 101A", "ECON 140"}), {})
    key = ("checked_K", "conditional_K", "conditional_gain", "objective", "changed_discussions",
           "retimed_discussions", "later", "changed_people", "lost", "groups_below", "conflicts",
           "allocation_hash", "seat_hash", "events", "pass_95")
    return dict(**{k: checked[k] for k in key}, replay_digest=digest(checked),
                pair_K=pair.get("K"), pair_N=pair.get("N"), worst=worst,
                student_worse={k: r["worse"] for k, r in checked["conditional_metrics"].items()},
                teacher_worse={k: r["worse"] for k, r in checked["teachers"]["core"].items()},
                student_p95=checked["active"]["peak"]["p95"],
                teacher_p95=extra["peak"]["after"]["p95"] if extra else None,
                changed_teaching=checked["teachers"]["changed"])


def review(case, original, pair, mode, trial, supplied=None, expanded=False):
    log, witness = trial["log"], trial["candidate"]
    validate_log(log, witness, pair, mode)
    if log["status"] == "SCREENED":
        return dict(score=None, proof=None), None
    checked = None
    if witness is not None:
        checked = audit.check(case, pair, "edge_guard" if mode == "fixed" else mode, original, witness)
        require(checked["teachers"]["blocked"] == trial["identity"]["fixed_conflicts"],
                "Inconsistent cross-level teaching screen")
        if mode != "fixed":
            require(log["objective"] == checked["objective"], "Score differs from assignment")
            if pair == CONTROL and log["status"] == "OPTIMAL":
                require(checked["objective"] >= 0, "Dominated by fixed control")
        else:
            require(checked["objective"] == 0 and checked["allocation_hash"] == digest(original),
                    "Changed baseline")
    proof = None
    if mode != "fixed":
        prices = None
        if supplied is not None:
            prices = supplied["proof"]
            require(type(prices) is dict, "Missing price audit")
        proof = bounds.certify(case, pair, mode, original, checked, prices)
    result = dict(score=None if checked is None else condensed(checked), proof=proof)
    return result, checked if expanded else None


def within_budget(row):
    log = row["attempt"]["log"]
    return (log.get("engine_s", 0) <= CFG["solver_seconds"]
            and row["peak_mib"] <= CFG["memory_mib"])


def compare_metadata(saved, expected):
    require(digest(saved["identity"]) == digest(expected), "Panel order or population drift")
    require(check_time(saved["review_s"]) and check_time(saved["peak_mib"]) and saved["peak_mib"] > 0,
            "Missing process measurements")
    require(type(saved["started_utc"]) is str and type(saved["finished_utc"]) is str
            and datetime.fromisoformat(saved["started_utc"]) <= datetime.fromisoformat(saved["finished_utc"]),
            "Invalid attempt time")
    require(digest(saved["attempt"]) == saved["attempt_hash"], "Attempt changed")
    require(saved["within_budget"] is within_budget(saved), "Resource accounting changed")


def verify_row(row, args, identity, *, expanded=False):
    compare_metadata(row, identity)
    require(digest(row["attempt"]["identity"]) == digest(identity), "Attempt was reassigned")
    result, facts = review(*args, row["attempt"], row["review"], expanded)
    require(digest(result) == digest(row["review"]), "Replay, proof or summary mismatch")
    return facts


def inspect_registration(reg):
    require(supplies_match(reg) and digest(reg["screen"]) == digest(screen.preflight()),
            "Changed source or physical screen")
    calendar_check.validate_screen(reg["screen"])


def supplies_match(reg):
    return digest(inputs()) == digest(reg["inputs"]) and bool(reg["environment"]["ortools"])


def execute(folder, run):
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "registration.json"
    if not file.exists() and run:
        save(file, registration())
    reg = read(file)
    inspect_registration(reg)
    if run:
        require(all(reg["environment"][k] == environment()[k] for k in (
            "python", "machine", "logical_cpus", "ortools", "system")), "Use the original host")
    stamp = digest(reg)
    rows = []
    for i, args in enumerate(entries()):
        meta = task(*args, stamp)
        begin = folder / f"start-{i:04}.json"
        raw = folder / f"attempt-{i:04}.json"
        done = folder / f"checked-{i:04}.json"
        if run and not raw.exists():
            # Refuse to replace an interrupted attempt or to choose a second result.
            require(not begin.exists() and not done.exists(), "Interrupted attempt retained")
            save(begin, dict(identity=meta, time=now()))
            log, result = attempt(*args)
            save(raw, dict(identity=meta, log=log, candidate=result))
        started = read(begin)
        trial = read(raw)
        require(digest(started["identity"]) == digest(trial["identity"]) == digest(meta),
                "Mismatched checkpoint")
        if run and not done.exists():
            start = monotonic()
            checked, _ = review(*args, trial)
            row = dict(identity=meta, attempt=trial, attempt_hash=digest(trial), review=checked,
                       review_s=monotonic()-start, peak_mib=peak_mib(),
                       started_utc=started["time"], finished_utc=now())
            row["within_budget"] = within_budget(row)
            compare_metadata(row, meta)
            save(done, row)
        else:
            row = read(done)
            require(row["attempt_hash"] == digest(trial) and started["time"] == row["started_utc"],
                    "Attempt and checked record differ")
            verify_row(row, args, meta)
        rows.append(row)
        score = row["review"]["score"] or {}
        print(i, meta["case"], meta["pair"], meta["policy"], trial["log"]["status"],
              "joined", score.get("checked_K"), "conditional", score.get("conditional_K"),
              "dual", [goal for goal, p in (row["review"]["proof"] or {}).items() if p["closed"]],
              flush=True)
    for name in ("start", "attempt", "checked"):
        require(len(list(folder.glob(name + "-*.json"))) == len(rows), "Extra or missing checkpoint")
    payload = dict(registration=reg, rows=rows)
    return dict(hash=digest(payload), payload=payload)


def replay(archive, *, expanded=False):
    body = archive["payload"]
    require(digest(body) == archive["hash"], "Archive changed")
    reg = body["registration"]
    inspect_registration(reg)
    stamp = digest(reg)
    for row, args in zip(body["rows"], entries(), strict=True):
        checked = verify_row(row, args, task(*args, stamp), expanded=expanded)
        yield row, checked
