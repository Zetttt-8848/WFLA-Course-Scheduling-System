"""Prepare, run or independently replay one registered Illinois simulation."""
import argparse
import json

from . import SCENARIOS, STUDY
from .registration import checked, entry, generate, replay, run


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="op", required=True)
    for op in ("inspect", "generate", "run"):
        parser = commands.add_parser(op)
        parser.add_argument("scenario", choices=SCENARIOS)
        if op != "inspect":
            parser.add_argument("--out", required=True, help="New local directory")
        if op == "run":
            parser.add_argument("--mode", choices=STUDY["modes"], required=True)
    commands.add_parser("replay").add_argument("folder")
    a = cli.parse_args()
    if a.op == "inspect":
        result = entry(checked(a.scenario))
    elif a.op == "generate":
        result = generate(a.scenario, a.out)
    elif a.op == "run":
        result = run(a.scenario, a.mode, a.out)
    else:
        result = replay(a.folder)
    print(json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2))
    if a.op in ("replay", "run") and (result.get("K") is None or result.get("hard_violations")):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
