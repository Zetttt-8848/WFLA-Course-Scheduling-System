"""Rebuild the original public simulation and all protected Wisconsin FIG arms on demand."""
from collections import defaultdict
from functools import lru_cache

from ..campus.metrics import comparison
from ..campus.protocol import freeze,digest
from ..campus.schema import Invalid
from ..madison.registration import SCHOOL,cases,arms
from ..madison.instance import build
from ..madison.experiments import replay,unpack
from ..madison.results import load
from ..madison.ledger import records,weights
from ..madison.day_ledger import archived
from ..madison.day_options import extend
from ..madison.day_trials import trial
from ..campus.audit import audit
from ..madison.reassign import CONFIG,prepare,panel
from ..madison.neighbors import crosswalk,relaxed


def label(mode,ws,wt):
    return f"{mode}-{ws}-{wt}" if mode=="balanced" else mode


def choices():
    return [dict(key=SCHOOL,case=c["id"],N=c["each"]*len(_labels()),each=c["each"],
                 transfer=c["interbuilding_minutes"],optional=c["optional"],intensity=c["intensity"],
                 methods=[label(*a) for a in arms(c)]+CONFIG["arms"]+
                         [f"{arm}-days-{ws}{wt}" for arm in CONFIG["arms"] for ws,wt in weights(c)])
            for c in cases()]


@lru_cache(maxsize=1)
def _labels():
    from ..madison.registration import inputs
    return tuple(g["fig"] for g in inputs()[0])


@lru_cache(maxsize=1)
def _archive():
    sets={(c["id"],label(m,w,t)):(row,m,w,t) for c,m,w,t,row in load()}
    sets.update({(c["id"],a):(row,a,None,None) for c,a,row in records()})
    sets.update({(c["id"],f"{a}-days-{w}{t}"):(row,a,w,t) for c,a,(w,t),row in archived()})
    if set(sets)!={(item["case"],method) for item in choices() for method in item["methods"]}:
        raise Invalid("本地 FIG 试验清单不完整")
    return sets


def open_workspace(key,case,method):
    from .service import candidate,workspace
    options=next((r for r in choices() if r["case"]==case and r["key"]==key),None)
    if not options or method not in options["methods"]:
        raise Invalid("当前条件没有这项 FIG 对照")
    base=build(case)
    table=_archive()
    src,*settings=table[case,"published"]
    first,old,_=replay(base,src,*settings)
    row,mode,w,t=table[case,method]
    prior_label="published"
    if mode in CONFIG["arms"]:
        protected=sorted(u for u,p in old["outcomes"].items() if p["complete"])
        origin=table[case,mode][0]
        panel(base,first,old,protected,mode,item=origin)
        doc,_,before=prepare(base,first,old,mode)
        plan=unpack(doc,origin["plan"])
        if w is not None:
            prior_label=mode
            doc,before=extend(doc,plan)
            prior=audit(doc,before)
            if not prior["valid"]:
                raise Invalid("原有的分班或教室选择未通过复核")
            trial((doc["fig"]["case"],mode,origin,doc,before,prior,old),[w,t],stored=row)
            plan=None if row["edits"] is None else dict(before,open={**before["open"],**row["edits"]})
    else:
        doc=base
        before=first
        plan=first if method=="published" else replay(doc,row,mode,w,t)[0]
    manifest=freeze(doc,variant=CONFIG["budget"])
    if digest(manifest)!=row["manifest_hash"]:
        raise Invalid("FIG 登记内容已改变")
    checked=candidate(doc,manifest,plan,label=method,summary=row["summary"],log=row["solver"])
    state=workspace(doc,dict(kind="fig",key=key,title="UW–Madison FIG",case=case,method=method,
                              revision=row["environment"]["commit"],methods=options["methods"]),checked)
    state["fig_bounds"]=relaxed(base if prior_label=="published" else doc,doc)
    if method!="published" and plan is not None:
        # The parent solver's timing and eligibility statistics describe the
        # original input. Only an independent audit is reused on an expanded input.
        prev=candidate(doc,manifest,before,label=prior_label)
        state.update(previous=prev,comparison=comparison(prev["audit"],checked["audit"],prev["loads"],checked["loads"]))
    return state


def details(state,doc,audit):
    # The lens is reserved for the bundled simulation, not user-supplied metadata.
    by=defaultdict(list)
    for p in doc["students"]:
        labels=[tag for tag in p.get("tags",[]) if tag.startswith("FIG-")]
        if len(labels)==1:
            by[labels[0]].append(p["id"])
    baseline=state["previous"] if not state["incident"] else state["normal"]
    prior=baseline["audit"]["outcomes"] if baseline and baseline.get("audit") else None
    output=[]
    limits={r["fig"]:r for r in state["fig_bounds"]} if not state["incident"] else {}
    for key,tuples in crosswalk(state["doc"]).items():
        ids=by[key]
        physical=sorted({q for combo in tuples for q in combo})
        blocked=state["doc"]["fig"]["blocked"]
        causes=sorted({r for q in physical if q in blocked for r in blocked[q]})
        complete=[u for u in ids if audit and audit["outcomes"][u]["complete"]]
        limit=limits.get(key,{})
        if audit and len(complete)>limit.get("upper",len(ids)):
            raise Invalid("组内人数超过独立上界，请复核")
        output.append(dict(id=key,students=ids,N=len(ids),K=len(complete) if audit else None,
            upper=limit.get("upper"),bounds=limit.get("reasons",[]),
            previous=sum(prior.get(u,{}).get("complete",False) for u in ids) if prior else None,
            blocked=causes,components=physical,
            courses=[s["course"] for s in state["doc"]["fig"]["registrations"] if s["fig"]==key
                     and (s["required"] or state["doc"]["fig"]["case"]["optional"]=="all")]))
    return dict(groups=output,case=state["doc"]["fig"]["case"],
                upper=sum(r["upper"] for r in limits.values()) if limits else None,
                total=sum(r["N"] for r in output),blocked=len(state["doc"]["fig"]["blocked"]))
