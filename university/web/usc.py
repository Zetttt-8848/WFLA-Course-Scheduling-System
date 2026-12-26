"""A local, independently replayed USC curriculum simulation. No live registrar interfaces."""
from functools import lru_cache

from ..campus.metrics import comparison
from ..campus.protocol import freeze,digest
from ..campus.runner import read
from ..campus.schema import Invalid
from ..diagrams.run import expand
from ..viterbi.data import build
from ..viterbi.grid import DESIGN,cases
from ..viterbi.run import ARCHIVE,validate,replay,identity
from ..viterbi.checks import bound
from ..viterbi.room_grid import SPEC,panels,steps


def choices():
    rows=[]
    for c in cases():
        costs=steps(c)
        moves={f"room-{n}-{m}":dict(increase=n,mode=m,
                  target=n==costs["threshold_budget"],complete=n==costs["complete_budget"])
               for n in sorted(set(costs.values())) for m in SPEC["methods"]}
        rows.append(dict(key=DESIGN["school_id"],case=c["scenario_id"],cohort=c["cohort"],
                         N=c["N"],gap=c["gap"],other=c["N"]-c["cohort"],
                         methods=[*DESIGN["methods"],*moves],moves=moves))
    return rows


@lru_cache(maxsize=1)
def rooms():
    from ..viterbi import room_run
    data=room_run.validate(read(room_run.ARCHIVE))
    entries=data["registration"]["inputs"]
    return {p["scenario_id"]:(entries[p["scenario_id"]],p["runs"]) for p in data["panels"]}


def alternate(case,setting):
    from .service import candidate
    from ..viterbi import room_run
    p=next(v for v in panels() if v["source"]==case and v["increment"]==setting["increase"])
    expected,runs=rooms()[p["scenario_id"]]
    doc=room_run.build(p)
    manifest=room_run.manifest(p,doc)
    if digest(manifest)!=expected:
        raise Invalid("换室规则或需求与登记不一致")
    prior=room_run.reference(p,doc,manifest)
    if not prior:
        raise Invalid("没有可复核的起点")
    return doc,manifest,runs,prior,candidate(doc,manifest,prior[2],label="published"),p


@lru_cache(maxsize=1)
def indexed():
    data=validate(read(ARCHIVE))
    return {p["scenario_id"]:(head,p["runs"]) for p,head in
            zip(data["panels"],data["registration"]["cells"],strict=True)}


def open_workspace(key,case,method):
    from .service import candidate,workspace
    c=next((c for c in cases() if c["scenario_id"]==case),None)
    info=next((x for x in choices() if x["case"]==case),None)
    if not info or key!=DESIGN["school_id"] or method not in info["methods"]:
        raise Invalid("没有这项 USC 课程对照")
    setting=info["moves"].get(method)
    if setting:
        from ..viterbi import room_run
        d,m,runs,prior,previous,p=alternate(c,setting)
        expected=setting["mode"]
    else:
        t,runs=indexed()[case]
        d=build(c)
        if identity(c,d)!=t:
            raise Invalid("USC 登记内容已改变")
        m=freeze(d,variant=DESIGN["variant"])
        prior=None
        previous=None
        expected=method
    for row in runs:
        mode=row["mode"]
        prior=room_run.replay(p,d,m,row,prior) if setting else replay(c,d,m,mode,row,prior)
        if not prior:
            raise Invalid("所选方案或前序方案未通过独立复核")
        plan=expand(row["packed"],m["member_ids"])
        current=candidate(d,m,plan,label=mode,summary=row["summary"],log=row["raw"])
        if mode==expected:
            state=workspace(d,dict(kind="usc",key=key,title="USC · Industrial and Systems Engineering",
                         case=case,method=method,revision=row["environment"]["commit"],
                         methods=info["methods"]),current)
            if previous:
                diff=comparison(previous["audit"],current["audit"],previous["loads"],current["loads"])
                state.update(previous=previous,comparison=diff)
            return state
        previous=current
    raise Invalid("未发现登记方案")


def details(state,doc,checked):
    # Never reuse an unperturbed certificate for a new incident.
    case=next(c for c in cases() if c["scenario_id"]==state["identity"]["case"])
    ids=[p["id"] for p in doc["students"] if p["id"].startswith("ISE-")]
    winners=[u for u in ids if checked["outcomes"][u]["complete"]]
    lost=[u for u in ids if not checked["outcomes"][u]["complete"]]
    limits=bound(case,"flow")
    total=checked["K"]
    latest=state["normal"]["plan"]["open"]
    changes=sorted(k for k,v in latest.items() if v!=doc["published"][k])
    increase=doc["scope_notes"].get("extra_382_seats_per_component")
    seats=limits["ise_seats"]+(increase or 0)
    possible=limits["ise_upper"] if increase is None else min(seats,len(ids))
    original_rooms={s["id"]:s["options"][0]["room"] for s in doc["sections"]}
    moved=[k for k in changes if checked["events"][k][0][3]!=original_rooms[k]]
    costs=steps(case)
    used={k:checked["occupancy"][k]["capacity"]-40 for k in ("31628","31629")}
    return dict(cohort=len(ids),K=len(winners),other=limits["other"],other_k=total-len(winners),
                target=limits["need_ise"],upper=possible,seats=seats,
                gap=case["gap"],obstruction=limits["obstruction"] if increase is None else
                    ("382" if seats<len(ids) else "none"),edits=changes,moved=moved,
                increase=increase,used=used,threshold_cost=costs["threshold_budget"],all_cost=costs["complete_budget"],
                example=next(iter(winners),None),missing=next(iter(lost),None),
                chart=doc["scope_notes"]["url"],optional=doc["scope_notes"]["unassessed_optional_units"])
