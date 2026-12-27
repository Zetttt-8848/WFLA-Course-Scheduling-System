"""Local routing of fresh terms and pre-term additions with explicit protections."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from time import monotonic

from ..campus.audit import audit
from ..campus.protocol import digest, freeze
from ..campus.runner import peak_mib
from ..campus.schema import Invalid
from . import connected_offerings as connected, new_offerings_cli as local, physical_changes, placements
from .oracle import require
from .study import read, store

VERSION = "coordination-local-routing-1"


def _scope(doc, before, manifest):
    require("history" not in doc, "Use the separate incident workflow")
    if before is None:
        return None, None
    require(type(before) is dict and set(before) == {"input_hash", "open", "assignments"},
            "Supply the original raw plan")
    previous = audit(doc, before, manifest)
    require(previous["valid"] and previous["N"] == manifest["N"], "Invalid source allocation")
    protected = placements.public_protection(doc, before, previous)
    protected.fixed.update(before["open"])
    return protected, previous


def _difference(doc, before, previous, plan, checked):
    for sec in doc["sections"]:
        if sec["id"] in before["open"] or sec["id"] in plan["open"]:
            require(sec.get("status", "scheduled") == "scheduled", "Unsupported delivery form")
    left = physical_changes.build(doc, before, previous)
    right = physical_changes.build(doc, plan, checked)
    return physical_changes.paired(left, right)


def _effects(doc, scope, previous, plan, checked):
    if scope is None or plan is None:
        return None
    before = scope.before
    require(plan["open"] == before["open"], "Original timetable changed")
    for uid, choices in before["assignments"].items():
        require(not choices or plan["assignments"][uid] == choices, "Prior registration changed")
    effects = _difference(doc, before, previous, plan, checked)
    require(not effects["students"]["complete_loss"] and not effects["sections"]["removed"]
            and not effects["sections"]["changed_positions"]
            and effects["students"]["complete_gain"] == checked["K"] - previous["K"],
            "Prior service is not preserved")
    return effects


def _diagnostics(checked):
    if checked is None:
        return None
    require(checked["valid"] and not checked["hard_violations"], "Unsafe result")
    missing = Counter(reason for row in checked["outcomes"].values() if not row["complete"]
                      for reason in row.get("reasons", []) or ["incomplete"])
    return dict(groups=checked["groups"], incomplete=checked["N"] - checked["K"], reasons=dict(missing))


def plan(doc, *, before=None, variant="development"):
    """An original plan explicitly selects the protected route, with no fresh fallback."""
    require(variant in ("development", "stress"), "Unknown local budget")
    started = monotonic()
    m = freeze(doc, variant=variant)
    scope, previous = _scope(doc, before, m)
    if scope is None:
        run = connected.execute(doc, variant=variant, manifest=m)
        method, receipt = "new", run["proof"]
    else:
        run = placements.execute(doc, variant=variant, manifest=m, scope=scope)
        method, receipt = "supplement", run["commitments"]
    raw = run["solver"]
    checked = run["audit"]
    require(run["summary"]["pass_95"] is None, "Unexpected institutional decision")
    effects = _effects(doc, scope, previous, raw["plan"], checked)
    return dict(version=VERSION, method=method, input=m["input_hash"], manifest=digest(m),
                demand=m["demand_hash"], variant=variant, evidence_type=m["evidence_type"],
                baseline=digest(before), baseline_review=digest(previous),
                solver=raw, summary=run["summary"], diagnostics=_diagnostics(checked), changes=effects,
                reviewed=digest(checked), certificate=receipt, started_utc=run["started_utc"],
                audit_s=run["audit_s"], local_s=monotonic() - started, peak_mib=peak_mib(), pass_95=None)


def verify(doc, record, *, before=None):
    """Recompute the roster, raw decisions, prior locks and all displayed differences."""
    require(record["variant"] in ("development", "stress") and record["version"] == VERSION
            and record["method"] == ("new" if before is None else "supplement"),
            "Missing baseline or different workflow")
    m = freeze(doc, variant=record["variant"])
    require(record["input"] == m["input_hash"] and record["manifest"] == digest(m) and
            record["demand"] == m["demand_hash"] and record["evidence_type"] == m["evidence_type"]
            and record["pass_95"] is None and record["summary"]["pass_95"] is None,
            "Different original data or classification")
    scope, previous = _scope(doc, before, m)
    require(record["baseline"] == digest(before) and record["baseline_review"] == digest(previous),
            "Different approved baseline")
    raw = record["solver"]
    require(all(raw[k] == v for k, v in m["limits"].items()) and raw["seed"] == m["seed"],
            "Unauthorized budget or seed")
    if scope is None:
        checked, summary, receipt = connected.review(doc, m, raw)
    else:
        require(raw["engine"] == placements.VERSION and raw["method"] == placements.METHODS[1]
                and raw["scope"] == "restricted", "Missing prior protections")
        checked, summary, receipt = placements.review(doc, m, raw, scope)
    actual = _effects(doc, scope, previous, raw["plan"], checked)
    require(digest(checked) == record["reviewed"] and digest(summary) == digest(record["summary"])
            and digest(receipt) == digest(record["certificate"]) and actual == record["changes"]
            and _diagnostics(checked) == record["diagnostics"], "Applicant or resource report changed")
    return checked


def difference(doc, record, *, before):
    """Compare after the fresh solve. A prior plan cannot affect a search through this path."""
    require(record["method"] == "new" and before is not None, "Use a separate fresh proposal")
    checked = verify(doc, record)
    _, previous = _scope(doc, before, freeze(doc, variant=record["variant"]))
    if checked is None:
        return None
    return _difference(doc, before, previous, record["solver"]["plan"], checked)


def aggregate(record, changes):
    summary = record["summary"]
    output = dict(method=record["method"], evidence_type=record["evidence_type"],
                  N=summary["N"], K=summary["K"], hard_violations=summary["hard_violations"],
                  checked_schedule=summary["K"] is not None, pass_95=None)
    if changes is not None:
        people = changes["students"]
        output.update(positions_changed=changes["sections"]["changed_positions"],
                      complete_gain=people["complete_gain"], complete_loss=people["complete_loss"],
                      students_changed=people["all"]["unique"], peers_only=people["peers_only"],
                      faculty_changed=changes["faculty"]["changes"]["unique"])
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("new", "supplement", "verify", "difference"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--before", type=Path)
    parser.add_argument("--variant", choices=("development", "stress"))
    args = parser.parse_args(argv)
    creating = args.operation in ("new", "supplement")
    if not creating and args.variant:
        parser.error("Read-only operations use the stored budget")
    if args.operation == "new" and args.before:
        parser.error("Use supplement to protect an existing plan")
    if args.operation in ("supplement", "difference") and not args.before:
        parser.error("The complete prior plan is required")
    try:
        doc = local.document(args.input)
        before = None
        if args.before:
            before = json.loads(args.before.read_text("utf-8-sig"), object_pairs_hook=local._object)
            require(type(before) is dict, "Missing original plan")
        if creating:
            require(not args.record.exists(), "Output already exists")
            record = plan(doc, before=before, variant=args.variant or "development")
            require(record["method"] == args.operation, "Different workflow selected")
            store(args.record, record)
            delta = record["changes"]
        else:
            record = read(args.record)
            if args.operation == "difference":
                delta = difference(doc, record, before=before)
            else:
                verify(doc, record, before=before)
                delta = record["changes"]
        counts = aggregate(record, delta)
    except (Invalid, ValueError, TypeError, KeyError, IndexError, AttributeError,
            RuntimeError, OSError, OverflowError) as exc:
        parser.exit(2, f"Local review failed ({type(exc).__name__}). Check private files and assignments.\n")
    print(json.dumps(counts, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0 if counts["checked_schedule"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
