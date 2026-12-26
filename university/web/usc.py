"""A local, independently replayed USC curriculum simulation. No live registrar interfaces."""
from functools import lru_cache

from ..campus.metrics import comparison
from ..campus.protocol import freeze
from ..campus.runner import read
from ..campus.schema import Invalid
from ..diagrams.run import expand
from ..viterbi.data import build
from ..viterbi.grid import DESIGN,cases
from ..viterbi.run import ARCHIVE,validate,replay,identity
from ..viterbi.checks import bound


def choices():
    return [dict(key=DESIGN["school_id"],case=c["scenario_id"],cohort=c["cohort"],N=c["N"],
                 gap=c["gap"],other=c["N"]-c["cohort"],methods=DESIGN["methods"]) for c in cases()]


@lru_cache(maxsize=1)
def indexed():
    data=validate(read(ARCHIVE))
    return {p["scenario_id"]:(head,p["runs"]) for p,head in
            zip(data["panels"],data["registration"]["cells"],strict=True)}


def open_workspace(key,case,method):
    from .service import candidate,workspace
    c=next((c for c in cases() if c["scenario_id"]==case),None)
    if c is None or key!=DESIGN["school_id"] or method not in DESIGN["methods"]:
        raise Invalid("没有这项 USC 课程对照")
    t,runs=indexed()[case]
    d=build(c)
    if identity(c,d)!=t:
        raise Invalid("USC 登记内容已改变")
    m=freeze(d,variant=DESIGN["variant"])
    prior=None
    previous=None
    for row in runs:
        mode=row["mode"]
        prior=replay(c,d,m,mode,row,prior)
        if not prior:
            raise Invalid("所选方案或前序方案未通过独立复核")
        plan=expand(row["packed"],m["member_ids"])
        current=candidate(d,m,plan,label=mode,summary=row["summary"],log=row["raw"])
        if mode==method:
            state=workspace(d,dict(kind="usc",key=key,title="USC · Industrial and Systems Engineering",
                         case=case,method=method,revision=row["environment"]["commit"],
                         methods=DESIGN["methods"]),current)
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
    return dict(cohort=len(ids),K=len(winners),other=limits["other"],other_k=total-len(winners),
                target=limits["need_ise"],upper=limits["ise_upper"],seats=limits["ise_seats"],
                gap=case["gap"],obstruction=limits["obstruction"],edits=changes,
                example=next(iter(winners),None),missing=next(iter(lost),None),
                chart=doc["scope_notes"]["url"],optional=doc["scope_notes"]["unassessed_optional_units"])
