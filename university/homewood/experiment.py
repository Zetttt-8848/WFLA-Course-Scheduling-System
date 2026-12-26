"""Replay all Homewood pressure arms. Save only per-scenario aggregate certificates."""
import argparse
from datetime import datetime,timezone
from pathlib import Path
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import save,read,peak_mib,environment
from ..reports import export_book
from .check import check_mapping,verify_meeting,verify_histogram
from .observation import STUDY,BASE,cases,observed
from .pressure import periods,layers,evaluate,deficit

ARCHIVE=BASE/"pressure.json"
CODE=("__init__.py","observation.py","pressure.py","check.py","experiment.py",
      "../policies/hopkins.py","../policies/hopkins_rooms.py")


def build(rows,scenarios):
    for identity in STUDY["scenarios"]:
        start=monotonic()
        items=periods(rows,identity)
        groups,overview=layers(items)
        independent=check_mapping(rows,items,groups,identity)
        setup=monotonic()-start
        prior={}
        for panel,rooms in scenarios:
            if panel["identity"]!=identity:
                continue
            t=monotonic()
            which=panel["pool"]
            ref=prior.get(which) if panel["closed"] else None
            if panel["closed"] and not ref:
                raise ValueError("Reference required")
            details,profile=evaluate(items,groups,rooms,ref[1] if ref else None)
            if not ref:
                prior[which]=(details,profile)
            verify_meeting(independent,rooms,details)
            verify_histogram(details,overview,ref[0] if ref else None)
            yield dict(arm=panel,summary=details),monotonic()-t,overview,setup


def run(folder):
    env=environment()
    env["study_sha256"]=digest({k:(BASE/k).read_text("utf8") for k in CODE})
    start=datetime.now(timezone.utc).isoformat()
    tick=monotonic()
    rows,inventory=observed(folder)
    data=dict(registration=digest(STUDY),inventory=inventory,overview={},results=[])
    recorded=dict(begin_utc=start,environment=env,setup_by_identity={},per_scenario_s={})
    deficit.cache_clear()
    for item,elapsed,overview,setup in build(rows,list(cases())):
        arm=item["arm"]
        k=arm["identity"]
        if data["overview"].setdefault(k,overview)!=overview:
            raise ValueError("Identity-specific calendar changed")
        data["results"].append(item)
        recorded["setup_by_identity"][k]=setup
        recorded["per_scenario_s"][arm["scenario_id"]]=elapsed
    recorded.update(wall_s=monotonic()-tick,peak_mib=peak_mib())
    result=dict(evidence=data,report_hash=digest(data),run=recorded)
    validate(result)
    return result


def validate(result):
    evidence=result["evidence"]
    known={p["scenario_id"]:p for p,_ in cases()}
    if digest(evidence)!=result["report_hash"] or evidence["registration"]!=digest(STUDY):
        raise ValueError("Protocol or results were altered")
    elapsed=result["run"]["per_scenario_s"]
    if elapsed.keys()!=known.keys() or any(v<0 for v in elapsed.values()):
        raise ValueError("Timing is missing")
    inv=evidence["inventory"]
    if (sum(inv["schools"].values())!=inv["retained_keys"] or inv["retained_keys"]+
        sum(inv["held_for_review"].values())+sum(inv["other_campuses"].values())!=inv["search_keys"]):
        raise ValueError("Mismatch with sampling frame")
    seen={}
    for value in evidence["results"]:
        a=value["arm"]
        if a!=known.pop(a["scenario_id"],None):
            raise ValueError("Missing, duplicated or altered arm")
        k=a["identity"],a["pool"]
        stats=value["summary"]
        prior=seen.get(k)
        if not a["closed"]:
            seen[k]=stats
        elif not prior:
            raise ValueError("No pre-event reference")
        overview=evidence["overview"][a["identity"]]
        if (overview["source_intervals"]!=sum(inv["source_components"].values())
                or overview["source_instances"]!=inv["meeting_instances"]):
            raise ValueError("Dropped a registration component")
        verify_histogram(stats,overview,prior)
        witness=stats["worst"]
        if (witness["required"]>witness["concurrent"] or witness["eligible"]>a["rooms"]
               or max(0,witness["required"]-witness["eligible"])!=stats["peak_missing"]):
            raise ValueError("Invalid witness counts")
    if known or len({r["requested_seat_minutes"] for r in evidence["overview"].values()})!=1:
        raise ValueError("Comparison does not preserve all arms and posted seat-minutes")
    return evidence


def report(archive,to):
    e=validate(archive)
    info=e["inventory"]
    scope=[["登记键范围","数量或口径"],["证据类型","公开班表与假设使用量，仅测试场地压力"],
           ["两层检索",info["search_keys"]],["纳入的 Homewood 键",info["retained_keys"]],["课号",info["courses"]],
           ["原始日历场次",info["meeting_instances"]],["完整本科需求",None],["真实场地可用数",None],
           ["真实全校验收","尚无法验证"]]
    for key in ("schools","held_for_review","other_campuses","source_components"):
        scope.extend([[key+" / "+k,v] for k,v in info[key].items()])
    main=[["方案","场地范围","合班假设","停用楼","房间数","名义席位","最大同时场次","最大缺房数",
           "容量不足场次类型数","缺房时钟分钟","缺房间分钟","比常态加重分钟","比常态新增缺房间分钟","单项计算及校验秒"]]
    bounds=[["方案","日期","开始","结束","同时场次","容量门槛","门槛以上需求","门槛以上教室","差额","组成片段","需求集合摘要","教室集合摘要"]]
    hist=[["方案","同时缺少间数","累计时钟分钟"]]
    for row in e["results"]:
        a,v=row["arm"],row["summary"]
        i=a["scenario_id"]
        w=v["worst"]
        main.append([i,a["pool"],a["identity"],a["closed"] or "常态",a["rooms"],a["seats"],
                     e["overview"][a["identity"]]["max_concurrent"],v["peak_missing"],v["period_too_large"],
                     v["shortage_clock_minutes"],v["missing_room_minutes"],v["newly_worse_clock_minutes"],
                     v["extra_missing_room_minutes"],archive["run"]["per_scenario_s"][i]])
        bounds.append([i,w["date"],*(f"{w[k]//60:02d}:{w[k]%60:02d}" for k in ("start","end")),
                       *(w[k] for k in ("concurrent","threshold","required","eligible","shortfall",
                                         "source_fragments","subset_sha256","room_subset_sha256"))])
        hist.extend([[i,int(k),val] for k,val in v["histogram"].items()])
    export_book(to,{"范围":scope,"分场景":main,"峰值容量证书":bounds,"同时缺房分布":hist,
                    "来源":[["登记时点","链接"],*[[STUDY["accessed"],url] for url in STUDY["sources"]]]})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path)
    parser.add_argument("--new",type=Path)
    parser.add_argument("--archive",type=Path,default=ARCHIVE)
    parser.add_argument("--xlsx",type=Path)
    args=parser.parse_args()
    if args.new:
        if not args.folder:
            parser.error("Supply the frozen observation directory for a new calculation")
        archive=run(args.folder)
        save(args.new,archive,pretty=True)
    else:
        archive=read(args.archive)
        if args.folder and run(args.folder)["evidence"]!=archive["evidence"]:
            raise ValueError("Reconstruction from the local observations differs")
    data=validate(archive)
    if args.xlsx:
        report(archive,args.xlsx)
    for r in data["results"]:
        if not r["arm"]["closed"]:
            print(r["arm"]["scenario_id"],r["summary"]["peak_missing"],r["summary"]["missing_room_minutes"])
    print(len(data["results"]),archive["report_hash"])
