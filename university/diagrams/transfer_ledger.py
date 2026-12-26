"""Same people, budget and course supply. v2 and v3 are alternatives to v1."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.runner import read
from ..reports import export_book
from .transfer import DEST,EXCHANGE,grid,validate
from .equity_ledger import worksheets as vs_first


def records():
    return validate(read(DEST))["rows"]


def deterioration(p,role,key):
    if not p:
        return None
    return p["paired"][role]["paired"][key]["worse"]


def progress_rows():
    for r in records():
        s=r["summary"]
        raw=r["raw"]
        p=r["comparison"]
        m=r["metrics"]
        if p:
            info={k:v for k,v in p.items() if k!="paired"}
            info.update(strict_changes=r["strict"]["changed"],budget_met=s["threshold_met"],
                        fixed_open=True,changed=raw["exchange_audit"]["changed"],
                        complete_search=raw["complete_search"])
        else:
            info=dict(reason=raw.get("limit_reason"))
        yield dict(school_id="stress.example",term="2026-fall",scenario_id="diagram-"+r["case"],
            run_id=EXCHANGE["id"],evidence_type="synthetic",N=s["N"],K=s["K"],
            hard_violations=s["hard_violations"],coverage=info,status=s["status"],
            student_load_p95=m["student"]["peak"]["p95"] if p else None,
            instructor_load_p95=m["instructor"]["peak"]["p95"] if p else None,
            runtime_s=raw["runtime_s"],blocker=raw.get("limit_reason",
                "would_displace_complete_students" if p and p["counts"]["lost"] else "synthetic_only"),
            artifact_path="university/diagrams/transfers.json")


def worksheets():
    _,base,second=grid()
    rows=records()
    book=vs_first(rows,base)
    book["说明"].extend([
        ["比较方向","第一版为共同参照。第二版重新联合求解，第三版固定全部教学安排后交换整份分配。两条分支不叠加。"],
        ["交换权限","假设尚未公布，且同一交换集合的资格、请求、锁定、保留规则、通勤等一致。每次转出完整名额同时转入一个。"],
        ["严格保护","完全保留第一版完整者，重放原解。只有总完整人数已达上界时，保留全部完整者才可推出集合不可再扩大。"],
        ["恶化","完整名额损失另外列出。共同学生只含两版均完整者，教师只含两版均在岗者。"]])
    overview=[["情景","N","完整人数","最差比例上界","第一版最差比例","第二版最差比例","第三版最差比例",
               "第一版不足组数","第二版不足组数","第三版不足组数","二版失去完整","三版失去完整",
               "三版取得完整","三版调剂人数","一版严格保护变更","三版完成全部目标搜索"]]
    people=[["情景","相对第一版","对象","指标","共同人数","改善","恶化","无方向判断","共同量差总和"]]
    for r in rows:
        k=r["case"]
        a=second[k]["comparison"]
        p=r["comparison"]
        b=base[k]["summary"]
        entry=p or a or {}
        overview.append([k,b["N"],b["K"],entry.get("upper"),entry.get("prior_min"),
                         (a or {}).get("minimum"),(p or {}).get("minimum"),b.get("groups_below"),
                         (a or {}).get("below"),(p or {}).get("below"),
                         a["counts"]["lost"] if a else None,p["counts"]["lost"] if p else None,
                         p["counts"]["gained"] if p else None,
                         r["raw"].get("exchange_audit",{}).get("changed"),r["strict"]["changed"],
                         r["raw"]["complete_search"]])
        for v,item in (("重新联排",a),("固定教学安排",p)):
            if not item:
                continue
            for role,data in item["paired"].items():
                for q,x in data["paired"].items():
                    people.append([k,v,role,q,data["common"],x["improved"],x["worse"],
                                   x["worse"] is None,x["difference"]["total"]])
    return {"说明":book.pop("说明"),"三版比较":overview,"共同获配者":people,**book}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xlsx",type=Path,required=True)
    export_book(cli.parse_args().xlsx,worksheets())
