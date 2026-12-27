"""Check the local pathway module inventory without importing unreviewed additions."""
from __future__ import annotations

import argparse
from importlib import import_module
from pathlib import Path

from ...model import packed
from ...verify import require
from . import coverage

ROOT = Path(__file__).resolve().parents[1]
EARLY = ("boston", "branches", "discovery", "samueli", "stanford")
CONTEXT = ("dornsife_fall", "marshall_fall", "uva_pairs", "uva_register",
           "westwood_clock", "westwood_dates", "westwood_load")


def inspect(*, deep=False):
    existing = {p.parent.name for p in ROOT.glob("*/records.py")}
    linked = {m.__package__.split(".")[-1] for m in coverage.SOURCES} | set(EARLY)
    require(not linked.intersection(CONTEXT), "context overlaps program ledger")
    require(linked | set(CONTEXT) <= existing, "missing pathway module")
    context = {}
    for name in CONTEXT:
        module = import_module(".." + name + ".records", __package__)
        require(not hasattr(module, "support"), "context now has program claims, recheck scope")
        if deep:
            module.verify()
        rows = list(module.progress_rows())
        require(rows and all(r["status"] == "reference_only" and r["evidence_type"] == "real_partial"
                             for r in rows), "context classification changed")
        context[name] = [{k: r[k] for k in ("school_id", "term", "artifact_path")} for r in rows]
    return {"program_modules": sorted(linked), "context_only": context,
            "other_modules_to_review": sorted(existing - linked - set(CONTEXT))}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--deep", action="store_true")
    print(packed(inspect(deep=cli.parse_args().deep)))
