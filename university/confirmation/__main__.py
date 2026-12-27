"""Run or review a single witnessed school study on a private local workstation."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

from ..campus.protocol import PROOFS, digest, freeze
from ..campus.runner import ROOT, read, save
from ..campus.schema import check
from .custody import verify
from .registration import ACTIONS, REPAIRS, UNITS, host, register, utc
from .replay import adjudicate
from .trial import run


def matrix():
    """The source audit describes availability to this project, never enrollment demand."""
    from ..provenance.registry import build
    catalog = build()
    units = []
    for school in catalog["schools"]:
        for event in UNITS[:-1]:
            units.append(dict(school_id=school["school_id"], holdout_term=None, scenario_id=event,
                              N=None, K=None, hard_violations=None, pass_95=None,
                              status="unverified", missing=school["missing_full_proofs"],
                              sources=[r["source_id"] for r in school["reviewed"]]))
    return dict(source_review=catalog["version"], reviewed_term=catalog["term"],
                schools=catalog["school_ids"], required_units=units,
                proof_definitions=catalog["full_proofs_not_established"])


def describe(report):
    return dict(school_id=report["school_id"], term=report["term"],
                evidence_type=report["evidence_type"], pass_95=report["pass_95"],
                actions=len(report["arms"]), units=len(report["required"]),
                unverified=len(report["unverified"]),
                nominated=Counter(report["choices"][u]["status"] for u in report["required"]),
                extreme=report["choices"][UNITS[-1]]["status"])


def demo(directory, *, full=False):
    from .rehearsal import simulate
    directory.mkdir(parents=True, exist_ok=False)
    bundle = simulate(full=full, checkpoint=lambda i, row:save(directory / "actions" / f"{i:02d}.json", row))
    for field, item in bundle.items():
        save(directory / (field + ".json"), item)
    return replay_demo(directory, first=True)


def replay_demo(directory, *, first=False):
    names = ("doc", "recipes", "study", "trust", "receipts", "trial")
    data = {k:read(directory / (k + ".json")) for k in names}
    check(data["study"]["channel"] == "rehearsal", "Example directory must be fictional")
    report = adjudicate(**data)
    check(report["pass_95"] is None, "Rehearsal cannot certify a university")
    for i, item in enumerate(data["trial"]["actions"], 1):
        check(digest(item) == digest(read(directory / "actions" / f"{i:02d}.json")), "Checkpoint differs")
    target = directory / "report.json"
    if first:
        save(target, report)
    else:
        check(digest(read(target)) == digest(report), "Local report changed")
    return describe(report)


def outside(path):
    check(not path.resolve().is_relative_to(ROOT), "Keep private material outside the checkout")
    return path


def source_check(doc, directory):
    """Bind each operational source or local source manifest without parsing its private body."""
    root = outside(directory / "evidence").resolve()
    for field in PROOFS:
        source = outside(root / (field + ".record"))
        check(source.is_file() and source.resolve().parent == root and source.stat().st_size > 0,
              "Missing local scope evidence for " + field)
        with source.open("rb") as f:
            actual = file_digest(f, "sha256").hexdigest()
        check(doc.get("confirmation", {}).get("sources", {}).get(field) == actual,
              "Stale local evidence for " + field)


def formal(command, args):
    directory = outside(args.case)
    doc, recipes = read(outside(directory / "doc.json")), read(outside(directory / "recipes.json"))
    if command == "register" and freeze(doc, variant=args.variant)["N"] == 0:
        return dict(status="not_evaluable", N=0, K=None, pass_95=None)
    source_check(doc, directory)
    target = directory / "study.json"
    if command == "register":
        study = register(doc, recipes, channel="confirmation", run_id=args.run_id, variant=args.variant,
                         normal=args.normal, remedy=args.remedy, registered_utc=utc(), machine=host())
        save(target, study, pretty=True)
        return dict(study_sha256=digest(study), pass_95=None, status="awaiting_external_review")
    study = read(outside(target))
    check(study["channel"] == "confirmation", "Wrong mode")
    register_path = outside(args.trust).resolve()
    check(not register_path.is_relative_to(directory.resolve()), "Keep the trusted register separate")
    pins = read(register_path)
    stamps = read(outside(directory / "release.json"))
    path = directory / "attempt"
    if command == "run":
        from .registration import rebuild
        rebuild(doc, recipes, study)
        verify(study, pins, stamps)
        check(digest(study["machine"]) == digest(host()), "Study computer changed")
        path.mkdir(exist_ok=False)
        save(path / "claim.json", dict(study=digest(study), start=digest(stamps)))
        trial = run(doc, recipes, study, pins, stamps,
                    checkpoint=lambda i, row:save(path / "actions" / f"{i:02d}.json", row))
        save(path / "trial.json", trial)
        return dict(trial_sha256=digest(trial), pass_95=None, status="awaiting_witness")
    check(digest(read(outside(path / "claim.json"))) == digest(dict(study=digest(study), start=digest(stamps))),
          "Attempt registration changed")
    trial = read(outside(path / "trial.json"))
    for i, row in enumerate(trial["actions"], 1):
        check(digest(row) == digest(read(outside(path / "actions" / f"{i:02d}.json"))), "Checkpoint differs")
    report = adjudicate(doc, recipes, study, pins, {**stamps, "finish": read(outside(directory / "finish.json"))},
                        trial)
    dest = outside(path / "report.json")
    if dest.exists():
        check(digest(report) == digest(read(dest)), "Prior decision changed")
    else:
        save(dest, report)
    return describe(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    availability = commands.add_parser("matrix")
    availability.add_argument("--out", type=Path)
    sample = commands.add_parser("demo")
    sample.add_argument("--out", type=Path, required=True)
    sample.add_argument("--full", action="store_true", help="100-person fictional term")
    commands.add_parser("check-demo").add_argument("directory", type=Path)
    for name in ("register", "run", "review"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--case", type=Path, required=True)
        if name == "register":
            cmd.add_argument("--variant", choices=("development", "transfer", "stress"), required=True)
            cmd.add_argument("--run-id", required=True)
            cmd.add_argument("--normal", choices=ACTIONS, required=True)
            cmd.add_argument("--remedy", choices=REPAIRS, required=True)
        else:
            cmd.add_argument("--trust", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "demo":
        result = demo(args.out, full=args.full)
    elif args.command == "check-demo":
        result = replay_demo(args.directory)
    elif args.command == "matrix":
        data = matrix()
        if args.out:
            save(args.out, data)
        units = data["required_units"]
        result = dict(schools=len(data["schools"]), cells=len(units),
                      unverified=sum(u["pass_95"] is None for u in units))
    else:
        result = formal(args.command, args)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
