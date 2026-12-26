"""Local university timetable CLI. Public exports are deliberately limited to fictitious cases."""
import argparse
import json
from .fixtures import (capacity_demo, joint_demo, cross_listed, concentration, hidden_group,
                       registration_demo, registration_budget)
from .runner import read, write_run, verify_run
from .audit import audit
from .schema import validate
from .protocol import freeze, SPEC

FIXTURES={"capacity":capacity_demo,"joint":joint_demo,"linked":cross_listed,
          "comfort":concentration,"minority":hidden_group,"registration":registration_demo,
          "redistribute":lambda:registration_budget(redistribute=True)}


def main():
    cmd=argparse.ArgumentParser(description=__doc__)
    commands=cmd.add_subparsers(dest="op",required=True)
    for key in ("demo","solve"):
        p=commands.add_parser(key)
        if key=="demo":
            p.add_argument("case",choices=FIXTURES)
        else:
            p.add_argument("input")
        p.add_argument("--mode",choices=["coverage","physical","flow","fair_flow","published","balanced","decomposed"],default="coverage")
        p.add_argument("--variant",choices=SPEC["budgets"],default="development")
        p.add_argument("--out",required=True,help="A new, private output directory")
    commands.add_parser("validate").add_argument("input")
    commands.add_parser("replay").add_argument("folder")
    check=commands.add_parser("audit")
    check.add_argument("input")
    check.add_argument("timetable")
    check.add_argument("--manifest",required=True)
    args=cmd.parse_args()
    if args.op in ("demo","solve"):
        doc=FIXTURES[args.case]() if args.op=="demo" else read(args.input)
        result=write_run(args.out,doc,mode=args.mode,variant=args.variant)["summary"]
    elif args.op=="replay":
        result=verify_run(args.folder)
    elif args.op=="validate":
        doc=read(args.input)
        validate(doc)
        result={k:v for k,v in freeze(doc).items() if k not in ("member_ids","duplicates","zero_demand")}
    else:
        a=audit(read(args.input),read(args.timetable),read(args.manifest))
        result={k:a[k] for k in ("valid","N","K","errors","hard_violations")}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result.get("hard_violations") or args.op!="validate" and result.get("K") is None:
        raise SystemExit(2)


if __name__=="__main__":
    main()
