"""Write and replay a local-only, add-only allocation package.

This is an integrity check, not a signature. Authority over the original files
stays with the registrar. Keep the inputs and exported assignments private.
"""
from __future__ import annotations

from pathlib import Path

from ..campus.protocol import digest, freeze
from ..campus.runner import read, save
from ..campus.schema import validate
from .review import demand, evaluate


FILES = ("input", "prior", "manifest", "plan", "report", "receipt")
VERSION = "fixed-enrollment-1"


def check_receipt(report, receipt):
    """Check internal consistency only. A replay cannot remeasure the original run."""
    demand(isinstance(receipt, dict) and receipt.get("guard") is True
           and receipt.get("scope") == "fixed_calendar_additions" and receipt.get("checked") is True
           and receipt.get("pass_95", False) is None and receipt.get("workers") == 1
           and receipt.get("changed") is (report["changed"] > 0), "Unexpected search receipt")
    demand(receipt.get("status") in ("OPTIMAL", "CHECKED_INCUMBENT", "FALLBACK", "OVER_BUDGET")
           and receipt.get("search_finished") is (receipt["status"] == "OPTIMAL")
           and (receipt.get("limit") is None) == receipt["search_finished"], "Inconsistent search status")
    high = receipt["peak_mib"]
    on_time = (0 < receipt["elapsed_s"] <= receipt["seconds"]
               and high is not None and 0 < high <= receipt["memory_mib"])
    demand(receipt["in_budget"] is on_time and on_time == (receipt["status"] != "OVER_BUDGET"),
           "Budget does not match recorded measurements")
    demand(report["pass_95"] is None and report["guard"] is True
           and report["hard_violations"] == 0, "No formal result is available")


def verify(folder, *, original=None, issued=None):
    """Reconstruct both schedules. Optional original files are read out of band."""
    root = Path(folder)
    data = {key: read(root / (key+".json")) for key in FILES}
    seal = read(root / "index.json")
    expected = dict(version=VERSION, sha256={k: digest(v) for k, v in data.items()})
    demand(seal == expected, "Package integrity check failed")
    doc, prior = data["input"], data["prior"]
    validate(doc)
    if original is not None:
        demand(digest(doc) == digest(read(original)), "Different original input")
    if issued is not None:
        demand(digest(prior) == digest(read(issued)), "Different issued registrations")
    demand(digest(data["manifest"]) == digest(freeze(doc)), "Population registration changed")
    replay = evaluate(doc, prior, data["plan"])
    demand(digest(data["report"]) == digest(replay), "Allocation or coverage report changed")
    check_receipt(replay, data["receipt"])
    return replay


def write(folder, doc, prior, *, seconds=20):
    """Use a fresh output directory. Interrupted runs leave their partial files."""
    from .engine import extend
    validate(doc)
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    registered = dict(input=doc, prior=prior, manifest=freeze(doc))
    for key, value in registered.items():
        save(root / (key+".json"), value)
    result = extend(doc, prior, seconds=seconds)
    for key, value in result.items():
        save(root / (key+".json"), value)
    all_files = {**registered, **result}
    index = dict(version=VERSION, sha256={k: digest(v) for k, v in all_files.items()})
    save(root / "index.json", index, pretty=True)
    return verify(root)
