"""Local campus-1 runner. This tool never publishes a roster or certifies an institution."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..campus.protocol import digest, freeze
from ..campus.schema import Invalid
from . import new_offerings
from .oracle import require
from .study import read, store


def _object(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "Duplicate input key")
    return data


def document(path):
    data = json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=_object)
    require(type(data) is dict and data.get("schema") == "campus-1", "Use a campus-1 document")
    require("history" not in data, "Use the separate incident workflow to protect published enrollments")
    return data


def solve(doc, variant="development"):
    """Keep the full plan private. The console summary deliberately omits IDs and group names."""
    require("history" not in doc, "Use incident repair for an ongoing semester")
    bundle = new_offerings.execute(doc, variant=variant)
    m = bundle["manifest"]
    require(bundle["summary"]["pass_95"] is None, "Unexpected local approval")
    return dict(version=new_offerings.ID, input=m["input_hash"], manifest=digest(m), variant=variant,
                evidence_type=m["evidence_type"], solver=bundle["solver"], summary=bundle["summary"],
                checked=digest(bundle["audit"]), certificate=bundle["proof"], started_utc=bundle["started_utc"],
                audit_s=bundle["audit_s"], total_s=bundle["total_s"], peak_mib=bundle["peak_mib"], pass_95=None)


def verify(doc, record):
    """Rebuild the immutable manifest and rerun the independent campus checker."""
    m = freeze(doc, variant=record["variant"])
    require(record["version"] == new_offerings.ID and record["input"] == m["input_hash"] and
            record["manifest"] == digest(m) and record["evidence_type"] == m["evidence_type"] and
            record["pass_95"] is None and record["summary"]["pass_95"] is None, "Different original input")
    raw = record["solver"]
    require(all(raw[k] == v for k, v in m["limits"].items()) and raw["seed"] == m["seed"],
            "Different operational limits")
    checked, summary, certificate = new_offerings.review(doc, m, raw)
    require(digest(checked) == record["checked"] and digest(summary) == digest(record["summary"]) and
            digest(certificate) == digest(record["certificate"]), "Result or enrollment differs")
    return checked is not None and checked["valid"]


def counts(record, verified):
    summary = record["summary"]
    return dict(N=summary["N"], K=summary["K"], hard_violations=summary["hard_violations"],
                route=record["solver"]["route"], solver_status=record["solver"]["status"],
                evidence_type=record["evidence_type"], checked_schedule=verified, pass_95=None)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("solve", "verify"))
    cli.add_argument("--input", type=Path, required=True, help="Private campus-1 input file")
    cli.add_argument("--record", type=Path, required=True, help="Private schedule record, never overwritten")
    cli.add_argument("--variant", choices=("development", "stress"), help="Budget for a new solve")
    args = cli.parse_args(argv)
    if args.operation == "verify" and args.variant:
        cli.error("Verification reuses the recorded variant")
    try:
        doc = document(args.input)
        if args.operation == "solve":
            require(not args.record.exists(), "Existing destination")
            result = solve(doc, args.variant or "development")
            valid = result["solver"]["plan"] is not None and result["summary"]["hard_violations"] == 0
            store(args.record, result)
        else:
            result = read(args.record)
            valid = verify(doc, result)
    except (Invalid, ValueError, TypeError, KeyError, IndexError, AttributeError, OSError, RuntimeError) as exc:
        cli.exit(2, f"Local operation failed ({type(exc).__name__}). Check source schema, record and path privately.\n")
    print(json.dumps(counts(result, valid), sort_keys=True, allow_nan=False))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
