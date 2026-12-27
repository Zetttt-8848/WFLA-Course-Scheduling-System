"""Recheck the limited Ross study or inspect one published pair offline."""
import argparse
import json
from pathlib import Path

from . import changes, evidence, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--out",type=Path,help="Write regenerated reports in this directory")
    task.add_argument("--pair",nargs=3,metavar=("ACC","BCOM","CONFLICT"),
                      help="Example 1 001 bcom_only or 9 018 acc_involved")
    args = parser.parse_args()
    if args.out is not None:
        args.out.mkdir(parents=True,exist_ok=True)
        for name, content in report.files().items():
            (args.out / name).write_text(content,encoding="utf-8",newline="\n")
    elif args.pair:
        acc,bcom,issue = args.pair
        try:
            result = changes.screen(evidence.load().pairs,(acc,bcom),issue)
        except ValueError as exc:
            parser.error(str(exc))
        print(json.dumps(result,indent=2))
    else:
        study = report.verify()
        print(json.dumps(study["winter_2027"],indent=2))


if __name__ == "__main__":
    main()
