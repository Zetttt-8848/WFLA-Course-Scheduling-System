"""Census of discussion cancellations. Compact rows contain every synthetic ID change."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from time import monotonic
import argparse

from ..campus.runner import read,save,environment,peak_mib
from ..campus.protocol import digest
from .econ_follow import CANCEL as CFG,grid,discussions
from .econ_grid import BASE
from .econ_run import ARCHIVE as PRIOR
from .cancel_audit import Replay, criteria

FOLDER=BASE/"closures"
HEADER="manifest.json"
COLUMNS=("K","affected","recovered","unrelated_moved","new_losses","new_complete",
         "modified_components","below","worst","worst_N","worst_K","student_p95","instructor_p95")
LOG=("status","elapsed_s","solver_s","variables","constraints","branches","conflicts",
     "objective","bound","retained")


def registration():
    files=("econ_follow.py","cancel_audit.py","cancel_run.py","cancel_model.py")
    return dict(source=digest({x:(BASE/x).read_text("utf8") for x in files}),protocol=digest(CFG),
                columns=list(COLUMNS),log=list(LOG),ccns=discussions(),methods=CFG["methods"])


def unpack(changes,n):
    out={}
    j=-1
    for index,route in changes:
        if type(index) is not int or not j<index<n or type(route) is not str:
            raise ValueError("Invalid or duplicated delta")
        out[index]=route
        j=index
    return out


def run_case(case,baseline,head,directory):
    from .cancel_model import Indexed
    t=monotonic()
    audit=Replay(case,baseline)
    model=Indexed(case,audit.plan)
    saved=dict(scenario_id=case["scenario_id"],setup_s=monotonic()-t,registration=digest(head),
               prior=digest(audit.plan),runs=[])
    summary=Counter()
    for ccn in head["inputs"]["ccns"]:
        key=directory/(case["scenario_id"]+"__"+ccn+".json")
        if key.exists():
            record=read(key)
            if record["registration"]!=digest(head) or record["tag"]!=[case["scenario_id"],ccn]:
                raise ValueError("Wrong resumed comparison")
            rows=record["runs"]
            verify_event(audit,ccn,rows,full=True)
        else:
            rows=[]
            local=None
            for method in CFG["methods"]:
                t=monotonic()
                patch,log=model.solve(ccn,method,local)
                changes=[list(kv) for kv in sorted(patch.items())]
                start=monotonic()
                score=audit.inspect(ccn,method,unpack(changes,case["N"]))
                check=monotonic()-start
                elapsed=monotonic()-t
                target=criteria(score,elapsed)
                if method=="local":
                    local=patch
                rows.append([changes,[score[k] for k in COLUMNS],digest([score,target]),
                             [log.get(k) for k in LOG],check,elapsed])
            save(key,dict(tag=[case["scenario_id"],ccn],registration=digest(head),runs=rows))
        saved["runs"].append([ccn,rows])
        summary.update(r[3][0] for r in rows)
    saved["peak_mib"]=peak_mib()
    print(case["scenario_id"],len(saved["runs"]),dict(summary),flush=True)
    return saved


def verify_event(audit,ccn,rows,*,full):
    local=None
    for policy,entry in zip(CFG["methods"],rows,strict=True):
        changes,observed,seal,stages,check,elapsed=entry
        info=dict(zip(LOG,stages,strict=True))
        score=dict(zip(COLUMNS,observed,strict=True))
        if (not 0<=check<=elapsed or not 0<=info["elapsed_s"]<=elapsed or
                info["status"] not in {"WITHDRAWN","NO_EXPOSURE","MATCHED_BOUND","SINGLE_COURSE_BOUND",
                                       "OPTIMAL","FEASIBLE","UNKNOWN"} or
                not 0<=score["recovered"]<=score["affected"] or score["new_losses"]!=0):
            raise ValueError("Invalid time, status or recovery")
        if policy=="local":
            local=score
        if policy=="global" and (score["recovered"],score["K"],-score["unrelated_moved"])<(
                 local["recovered"],local["K"],-local["unrelated_moved"]):
            raise ValueError("Lost local alternative")
        if full:
            delta=unpack(changes,audit.case["N"])
            actual=audit.inspect(ccn,policy,delta)
            if (not score.items()<=actual.items() or seal!=digest([actual,criteria(actual,elapsed)])):
                raise ValueError("Invalid assignment delta or score")


def verify_case(case,source,head,record,*,full=True):
    if (record["scenario_id"]!=case["scenario_id"] or record["registration"]!=digest(head)
        or record["prior"]!=source["score"]["assignment_hash"] or record["setup_s"]<0 or
        [x[0] for x in record["runs"]]!=head["inputs"]["ccns"]):
        raise ValueError("Different protected baseline or missing cancellation")
    audit=Replay(case,source) if full else None
    for ccn,rows in record["runs"]:
        verify_event(audit,ccn,rows,full=full)


def trial(folder,action):
    root=folder/"partial"
    if action=="run" and not (folder/HEADER).exists():
        save(folder/HEADER,dict(inputs=registration(),environment=environment()))
    head=read(folder/HEADER)
    if head["inputs"]!=registration() or (action=="run" and any(
          head["environment"][k]!=environment()[k] for k in ("ortools","python","machine","logical_cpus"))):
        raise ValueError("Unexpected code or environment")
    signatures={}
    for case,runs in grid(read(PRIOR)):
        src=runs["protected"]
        path=folder/(case["scenario_id"]+".json")
        fresh=action=="run" and not path.exists()
        if fresh:
            payload=run_case(case,src,head,root)
            save(path,dict(hash=digest(payload),payload=payload))
        record=read(path)
        if record["hash"]!=digest(record["payload"]):
            raise ValueError("Corrupted result")
        signatures[case["scenario_id"]]=record["hash"]
        verify_case(case,src,head,record["payload"],full=not fresh)
    if len(list(folder.glob("econ-*.json")))!=len(signatures):
        raise ValueError("Missing or extra results")
    seal=digest([signatures,head])
    if action=="collect":
        save(folder/"checks.json",dict(seal=seal,files=signatures))
    if action=="verify" and read(folder/"checks.json")!=dict(seal=seal,files=signatures):
        raise ValueError("Wrong archive seal")
    print(action,len(signatures),len(signatures)*len(head["inputs"]["ccns"]),seal,flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("run","collect","verify"))
    cli.add_argument("--folder",type=Path,default=FOLDER)
    args=cli.parse_args()
    if args.action!="verify" and args.folder.resolve()==FOLDER.resolve():
        cli.error("Use a fresh working folder to avoid changing a published simulation")
    trial(args.folder,args.action)
