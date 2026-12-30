"""Local downloads, always bound to the candidate that passed this replay."""
from __future__ import annotations
from datetime import datetime,timezone
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_DEFLATED

from .service import active,require,diagnosis
from ..exchange import export_xlsx
from ..campus.runner import environment
from ..campus.protocol import digest
from ..campus.metrics import METRICS
from ..reports import export_book

MIMES={"xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
       "json":"application/json","zip":"application/zip"}
NAMES={"baseline.xlsx","blank.xlsx","input.json","manifest.json","plan.json","summary.xlsx","bundle.zip"}


def pack(value):
    return (json.dumps(value,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")


def join(values):
    return " · ".join(map(str,values or []))


def workbook(d,c):
    a=c["audit"]
    m=c["manifest"]
    overview=[["字段","值"],["学校",d["school_id"]],["学期",d["term"]],["证据类型",d["evidence_type"]],
              ["场景",d["scenario_id"]],["方法",c["label"]],["实际全校验收","尚无法验证"],
              ["冻结需求",m["N"]],["完整获配",a["K"]],["硬违规",a["hard_violations"]],
              ["必修总数",a["required"]],["已获必修",a["required_met"]],["首选数",a["first_choices"]],
              ["获准替代数",a["approved_alternatives"]],["输入哈希",m["input_hash"]],
              ["需求哈希",m["demand_hash"]],["分配哈希",digest(c["plan"])],
              ["范围","含匿名逐人记录，仅限授权本机使用。强度来源按班次列出。空值代表未知或不适用。"]]
    groups=[["维度","标签","N","K","完整比例","样本算术线","未完整原因计数"]]
    if "seat_expansion" in a:
        overview.extend([["额外许可上限",a["seat_expansion"]["limit"]],["启用增量",a["seat_expansion"]["activated"]],
                         ["授权来源",d["seat_expansion"]["source"]]])
    for g in a["groups"]:
        groups.append([g["axis"],join(g["labels"]),g["N"],g["K"],g["rate"],g["threshold_met"],
                       json.dumps(g["reasons"],ensure_ascii=False)])
    sections=[["班号","课程","组件","选项","教师","房间","容量","外部占用","获配","强度","强度依据","有效授课次数",
               "原容量选项","额外席位"]]
    classes=[["班号","课程","日期","开始","结束","房间","教师"]]
    def tm(v):
        return f"{v//60:02d}:{v%60:02d}"
    for s in d["sections"]:
        k=s["id"]
        op=c["plan"]["open"].get(k)
        if op is None:
            continue
        v=next(x for x in s["options"] if x["id"]==op)
        provider=join(v["teachers"])
        occ=a["occupancy"][k]
        sections.append([k,s["course"],s["component"],op,provider,v.get("room"),occ["capacity"],occ["external"],
                         occ["assigned"],s["intensity"],s["intensity_source"],len(a["events"][k]),
                         v.get("increase_from"),a.get("seat_expansion",{}).get("by_section",{}).get(k)])
        for day,start,end,*_ in a["events"][k]:
            classes.append([k,s["course"],day,tm(start),tm(end),v.get("room"),provider])
    occupants=[["学生","完整","学分","必修数","获必修","首选数","获准替代数","班号","未完整原因"]]
    for k,x in a["outcomes"].items():
        occupants.append([k,*[x[r] for r in ("complete","credits","required","required_met","first_choices",
                                            "approved_alternatives")],join(x["sections"]),join(x["reasons"])])
    loads=[["角色","匿名标识",*METRICS]]
    for role in ("student","instructor"):
        for k,x in c["loads"][role]["people"].items():
            loads.append([role,k,*[x[u] for u in METRICS]])
    pages={"概览":overview,"开班":sections,"逐次授课":classes,"分配":occupants,"分组":groups,"个人负荷":loads}
    if c.get("fill"):
        from .fill import individual, sheets
        pages.update(sheets(c["fill"]))
        pages["补排逐人"] = individual(c["fill"], c["plan"])
    if c.get("change"):
        z=c["change"]
        pages["变动"]=[["班号","原选项","新选项"]]+[[e["section"],e["before"],e["after"]] for e in z["edits"]]
        pages["人员影响"]=[["指标","标识"]]+[[field,uid] for field in
            ("affected_ids","recovered_ids","unrecovered_ids","newly_unserved_ids","reallocated_ids",
             "new_ids","instructors_changed") for uid in z[field]]
        pages["恢复"]=[["指标","值"]]+[[k,v] for k,v in z.items() if type(v) in (int,float,bool,str) or v is None]
    with TemporaryDirectory() as folder:
        f=Path(folder)/"summary.xlsx"
        export_book(f,pages)
        return f.read_bytes()


def package(state,d,c):
    docs={"input":d,"manifest":c["manifest"],"plan":c["plan"]}
    if state["incident"]:
        docs.update(original=state["doc"],baseline=state["normal"]["plan"],event=state["incident"]["event"],
                    changes=c["change"])
    elif c.get("fill"):
        docs.update(c["fill"])
    report=dict(schema="wfla-desk-1",created=datetime.now(timezone.utc).isoformat(),source=state["identity"],
                tool=environment(),method=c["label"],N=c["audit"]["N"],K=c["audit"]["K"],
                hard_violations=c["audit"]["hard_violations"],pass_95=None,
                log=c["log"],hashes={k:digest(v) for k,v in docs.items()},groups=digest(c["audit"]["groups"]))
    if c.get("change"):
        report["within_memory"]=c["summary"].get("within_memory")
        report["arithmetic_budget_threshold"]=c["summary"].get("threshold_met")
    stream=BytesIO()
    with ZipFile(stream,"w",compression=ZIP_DEFLATED,compresslevel=5) as f:
        for name,data in {**docs,"report":report}.items():
            f.writestr(name+".json",pack(data))
    return stream.getvalue()


def download(state,name):
    require(name in NAMES,"未找到该导出格式")
    if name=="blank.xlsx":
        return export_xlsx()
    if name=="baseline.xlsx":
        return export_xlsx(state["doc"])
    d,c=active(state)
    if name=="input.json":
        return pack(d)
    require(c and c.get("plan") and diagnosis(state)["valid"],"无有效课表可导出，请先求解并校验")
    if name=="manifest.json":
        return pack(c["manifest"])
    if c.get("fill"):
        from .fill import checked
        checked(d, c["plan"], c["manifest"], c["fill"])
    if name=="plan.json":
        return pack(c["plan"])
    if name=="summary.xlsx":
        return workbook(d,c)
    return package(state,d,c)
