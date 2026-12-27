"""Local necessary-condition report for an authorized campus-1 input."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import peak_mib
from ..campus.schema import Invalid
from . import faculty_cut as cut, new_offerings_cli as local
from .oracle import require
from .study import read, store


def calculate(doc, event):
    require(type(event) is dict and set(event) <= {"absent", "cutoff", "affected"}, "Invalid local diagnostic")
    for name in ("absent", "affected"):
        if name in event:
            items = event[name]
            require(type(items) is list and all(type(x) is str for x in items) and len(set(items)) == len(items),
                    "Use distinct input identities")
    affected = set(event["affected"]) if "affected" in event else None
    proof = cut.diagnose(doc, absent=event.get("absent", ()), cutoff=event.get("cutoff"), affected=affected)
    peak = peak_mib()
    require(peak is not None and 0 < peak <= 1152, "Unavailable resource check")
    return dict(input=digest(doc), event=digest(event), evidence_type=doc["evidence_type"],
                method=cut.ID, proof=proof, pass_95=None)


def summary(record):
    results = {}
    for key, row in record["proof"]["methods"].items():
        stats = row["limits"]
        results[key] = dict(classes_in_cut=len(row["proof"]["sections"]),
                            at_least_closed=row["proof"]["deficit"], at_least_unserved=stats["global_loss"]["min_unserved"],
                            overall_upper=stats["overall_upper"], affected_upper=stats.get("affected_upper"),
                            intact_excluded=not stats["protectable_by_cut"] if "protectable_by_cut" in stats else None)
    return dict(N=record["proof"]["N"], limits=results, proof_only=True, pass_95=None)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, required=True)
    cli.add_argument("--event", type=Path, help="Private JSON with optional absent, cutoff, and affected fields")
    cli.add_argument("--record", type=Path, help="Private output containing the class and instructor identifiers")
    cli.add_argument("--verify", action="store_true", help="Compare an existing record against the original input")
    args = cli.parse_args(argv)
    if args.verify and not args.record:
        cli.error("--verify requires --record")
    try:
        campus = local.document(args.input)
        event = json.loads(args.event.read_text("utf-8-sig"), object_pairs_hook=local._object) if args.event else {}
        result = calculate(campus, event)
        if args.verify:
            require(read(args.record) == result, "Different staffing cut or roster")
        elif args.record:
            store(args.record, result)
    except (Invalid, ValueError, KeyError, TypeError, IndexError, AttributeError, OSError, RuntimeError) as exc:
        cli.exit(2, f"Unresolved ({type(exc).__name__}). No bound issued. Check private source and resource limits.\n")
    print(json.dumps(summary(result), ensure_ascii=False, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
