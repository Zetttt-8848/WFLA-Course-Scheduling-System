"""Validate anonymous inputs before freezing or scheduling. All writes are exclusive."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .workbook import export_xlsx,load_input,summary,import_xlsx
from ..campus.protocol import digest,seal
from ..campus.runner import save,write_run
from ..campus.schema import Invalid
from ..campus.fixtures import joint_demo,cross_listed,concentration,registration_demo


def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="cmd",required=True)
    make=subs.add_parser("template")
    make.add_argument("--out",required=True,type=Path)
    make.add_argument("--sample",choices=("blank","joint","linked","comfort","registration"),default="joint")
    for action in ("check","convert","seal","solve"):
        a=subs.add_parser(action)
        a.add_argument("file",type=Path)
        if action!="check":
            a.add_argument("--out",required=True,type=Path)
        if action=="solve":
            a.add_argument("--mode",choices=("published","decomposed","balanced","coverage","physical"),default="coverage")
    args=p.parse_args()
    try:
        if args.cmd=="template":
            doc=dict(blank=lambda:None,joint=joint_demo,linked=cross_listed,comfort=concentration,
                     registration=registration_demo)[args.sample]()
        else:
            doc=load_input(args.file)
        result=summary(doc) if doc is not None else {"template":"blank"}
        if args.cmd=="template" or (args.cmd=="convert" and args.out.suffix.lower()==".xlsx"):
            if args.out.suffix.lower()!=".xlsx":
                p.error("Use an .xlsx output")
            data=export_xlsx(doc)
            if doc is not None and digest(import_xlsx(data))!=digest(doc):
                raise Invalid("Lossy conversion. Keep the original JSON.")
            args.out.parent.mkdir(parents=True,exist_ok=True)
            with args.out.open("xb") as f:
                f.write(data)
        elif args.cmd=="convert":
            if args.out.suffix.lower()!=".json":
                p.error("Use .xlsx or .json")
            save(args.out,doc,pretty=True)
        elif args.cmd=="seal":
            args.out.parent.mkdir(parents=True,exist_ok=True)
            seal(doc,args.out,variant="interactive")
        elif args.cmd=="solve":
            result["run"]=write_run(args.out,doc,mode=args.mode,variant="interactive",retain=True)["summary"]
        print(json.dumps(result,ensure_ascii=False,indent=2))
        if args.cmd=="solve" and (result["run"].get("K") is None or result["run"].get("hard_violations")):
            raise SystemExit(2)
    except (Invalid,OSError,ValueError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
