"""In-memory workspaces. Only a fresh replay can turn a candidate into a visible timetable."""
from __future__ import annotations
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from ..campus.audit import audit
from ..campus.protocol import SPEC,cohort,digest,freeze
from ..campus.runner import execute,read
from ..campus.schema import Invalid,validate,day
from ..campus.witness import replay
from ..campus.metrics import measure,comparison
from ..campus.diagnostics import seat_cuts
from ..campus.disrupt import design
from ..campus.recovery import repair,rollback
from ..campus.fixtures import joint_demo,capacity_demo,cross_listed,concentration,registration_demo,registration_budget
from ..exchange import load_input
from ..exchange.workbook import inspect_person
from ..baseline.replay import population

ROOT=Path(__file__).resolve().parents[1]
DEMOS={"joint":("师资与教室冲突",joint_demo),"capacity":("90 席与 100 份请求",capacity_demo),
       "linked":("跨列课与必选实验",cross_listed),"comfort":("高负荷课程分散",concentration),
       "registration":("整组注册与资格限制",registration_demo),
       "redistribute":("相同总名额 · 授权调剂",lambda:registration_budget(redistribute=True))}
STRATEGIES={"published","coverage","physical","flow","fair_flow","decomposed","balanced","readiness","retime","rest","exchange","fill"}


def require(ok,message):
    if not ok:
        raise Invalid(message)


@lru_cache(maxsize=1)
def catalog():
    from .fig import choices
    from .usc import choices as usc_choices
    from ..hybrid.run import indexed
    from ..trials.registry import variant
    public=[]
    for obj,rows in indexed():
        public.append(dict(key=obj["key"],case=obj["name"],N=rows[0]["N"],
                           methods=[x["coverage"]["method"] for x in rows]))
    schools=[dict(key=s["domain"],cn=s["cn"],en=s["en"],system=s["system"],rank=s["rank"],
                  split=variant(s["domain"])) for s in population()]
    demos = [dict(key=k,label=v[0]) for k,v in DEMOS.items()]
    demos.append(dict(key="issued", label="补排余位 · 保留已选课程"))
    return dict(schools=schools,public=public,fig=choices(),usc=usc_choices(),demos=demos,
                levels=SPEC["levels"],events=SPEC["events"],rules=SPEC["protocol"])


def school_info(key):
    return next((s for s in catalog()["schools"] if s["key"]==key),None)


def candidate(d,m,p,*,label,summary=None,log=None,affected=()):
    """Show only a freshly checked plan. Historical solver flags are explanatory."""
    require(freeze(d,variant=m["variant"])==m,"名册或资源已改变，请重新登记")
    result=audit(d,p,m,affected) if p is not None else None
    if result:
        require(result["valid"],"校验未通过，当前课表保持不变")
        require(result["K"]==sum(x["complete"] for x in result["outcomes"].values()) and
                len(result["outcomes"])==m["N"],"逐人核对未通过")
        if summary is not None:
            require(summary["K"]==result["K"] and summary["N"]==m["N"] and
                    summary["hard_violations"]==0,"摘要和分班记录不一致")
    stats=dict(summary or {})
    stats["pass_95"]=None
    log={k:v for k,v in (log or {}).items() if k not in ("plan","spare")}
    return dict(label=label,manifest=m,plan=p,audit=result,summary=stats,log=log,
                loads=measure(d,result) if result else None)


def workspace(d,identity,normal=None):
    validate(d)
    return dict(doc=d,identity=identity,normal=normal,incident=None,active=None,previous=None,
                comparison=None,action="opened",attempt=None)


def select_builtin(spec):
    kind=spec.get("kind")
    key=spec.get("key")
    case=spec.get("case","base")
    method=spec.get("method","balanced-1-1")
    if kind=="fig":
        from .fig import open_workspace
        return open_workspace(key,case,method)
    if kind=="usc":
        from .usc import open_workspace
        return open_workspace(key,case,method)
    if kind=="example":
        if key=="issued":
            from ..access.example import example
            d, plan = example()
            m = freeze(d, variant="interactive")
            normal = candidate(d, m, plan, label="issued", log=dict(status="CHECKED"))
            return workspace(d, dict(kind=kind, key=key, title="已选课程与余位", method="issued"), normal)
        require(key in DEMOS,"未知教学样例")
        d=DEMOS[key][1]()
        state=workspace(d,dict(kind=kind,key=key,title=DEMOS[key][0],method="published"))
        return optimize(state,dict(mode="published"))
    info=school_info(key)
    require(info,"学校不在已登记列表中")
    if kind=="panel":
        from ..trials.archive import stored
        from ..trials.profile import generate
        obj,rows=stored(key)
        require(method in obj["normal"],"未知对照方法")
        d=generate(key)
        m=obj["registration"]["frozen"]
        installed=obj["normal"]
        revision=obj["registration"]["environment"]["commit"]
        case="normal"
    elif kind=="published":
        from ..hybrid.run import read_case,EVIDENCE
        allowed=next((s for s in catalog()["public"] if s["key"]==key and s["case"]==case),None)
        require(allowed and method in allowed["methods"],"没有此公开样例")
        saved=read(EVIDENCE/(key+"-"+case+".json"))
        obj=saved["experiment"]
        require(saved["checksum"]==digest([obj,saved["rows"]]) and obj["name"]==case
                and obj["key"]==key,"公开样例的校验摘要不匹配")
        d,split,study,_=read_case(key,case)
        m=freeze(d,variant=split)
        require(obj["id"]==study and obj["manifest_hash"]==digest(m),"公开样例输入漂移")
        installed=obj["certificates"]
        revision=obj["environment"]["commit"]
    else:
        raise Invalid("未知样例来源")
    def checked(label):
        w=installed[label]
        p,a=replay(d,m,w)
        return candidate(d,m,p,label=label,summary=w["summary"],log=w["log"])
    normal=checked(method)
    state=workspace(d,dict(kind=kind,key=key,title=info["cn"],case=case,method=method,
                           revision=revision,methods=list(installed)),normal)
    if method!="published" and normal["plan"]:
        prior=checked("published")
        if prior["plan"]:
            state["previous"]=prior
            state["comparison"]=comparison(prior["audit"],normal["audit"],prior["loads"],normal["loads"])
    return state


def upload(data):
    d=load_input(data)
    return workspace(d,dict(kind="local",key=d["school_id"],title=d["school_id"],case=d["scenario_id"]))


def check_retime(d,old,new):
    left,right=old["plan"],new["plan"]
    require(left["open"].keys()==right["open"].keys() and left["assignments"]==right["assignments"],
            "调课不得改变开班或学生分班")
    for section in d["sections"]:
        sid=section["id"]
        if left["open"].get(sid)==right["open"].get(sid):
            continue
        options={x["id"]:x for x in section["options"]}
        a,b=(options[t["open"][sid]] for t in (left,right))
        require(not section.get("occupied") and
                all(a.get(k)==b.get(k) for k in ("room","capacity","teachers")),
                "受保护岗位、席位或教室发生变动")
        minutes=lambda plan:sum(t[2]-t[1] for t in plan["audit"]["events"][sid])
        require(minutes(old)==minutes(new),"课时变化未获批准")
    for role in ("student","instructor"):
        a,b=(n["loads"][role]["people"] for n in (old,new))
        require(a.keys()==b.keys() and all(a[u]["class_minutes"]==b[u]["class_minutes"] and
                a[u]["peak"]>=b[u]["peak"] and a[u]["adjacent_high"]>=b[u]["adjacent_high"]
                for u in a),"调课后个人负荷保护未通过")


def optimize(state,options):
    require(not state["incident"],"事故处理中，请先完成恢复或切换数据集")
    d=state["doc"]
    mode=options["mode"]
    weights=options.get("weights",[1,1])
    require(mode in STRATEGIES and weights in SPEC["comfort"]["weights"],"未登记的模式或权重")
    if mode=="fill":
        from .fill import fill
        return fill(state, options)
    old=state["normal"]
    protect=bool(options.get("protect"))
    ready=mode=="readiness"
    require(not ready or d["evidence_type"] in ("synthetic","public_simulation"),"额外需求探针仅用于仿真")
    require(not protect or (old and old["plan"] and mode in ("balanced","coverage","physical","flow","fair_flow","readiness","exchange")),
            "请先建立有效对照并选择联合排课模式")
    prior=old["plan"] if protect and not ready else None
    guarded=[k for k,o in old["audit"]["outcomes"].items() if o["complete"]] if protect else []
    m=freeze(d,variant="interactive")
    if mode=="exchange":
        require(old and old["plan"] and old["audit"]["valid"],"组间调剂需要一份有效的备选课表")
        b=execute(d,mode=mode,variant="interactive",manifest=m,before=old["plan"],protect=protect)
    elif mode in ("retime","rest"):
        require(old and old["plan"] and old["audit"]["valid"],"请先生成或载入有效常态课表")
        b=execute(d,mode=mode,variant="interactive",manifest=m,weights=tuple(weights),before=old["plan"])
    else:
        b=execute(d,mode="balanced" if ready else mode,variant="interactive",manifest=m,
                  weights=tuple(weights),preserve=guarded,before=prior,match_before=bool(prior),
                  retain=True,readiness=ready,carry_mandatory=bool(prior))
    raw=b["solver"]
    label=mode if mode not in ("balanced","readiness","retime","rest") else f"{mode}-{weights[0]}-{weights[1]}"
    if not raw.get("plan") or not b.get("audit") or not b["audit"]["valid"]:
        return dict(state,attempt=dict(mode=label,status=raw["status"],reason=raw.get("limit_reason"),
                   runtime=raw["runtime_s"],excluded=raw.get("excluded_options",{}),
                   errors=(b["audit"] or {}).get("errors",[])[:50]),action="no_candidate")
    new=candidate(d,m,raw["plan"],label=label,log=raw,summary=b["summary"])
    if mode in ("retime","rest"):
        check_retime(d,old,new)
        if mode=="rest":
            from ..campus.rest import losses
            require(not next(losses(old["loads"],new["loads"]),None),"个别师生的休息时间保护未通过")
    if ready:
        from ..campus.readiness import check_packages
        new["probe"]=check_packages(d,new["plan"],raw["spare"],preserve=guarded)
    change=None
    if old and old["plan"]:
        change=comparison(old["audit"],new["audit"],old["loads"],new["loads"])
        require(not protect or not change["lost"],"原完整者保护未通过")
    return dict(state,normal=new,previous=old,comparison=change,action="solved",attempt=None)


def active(state):
    incident=state["incident"]
    if not incident:
        return state["doc"],state["normal"]
    return incident["changed"],incident["choices"][state["active"]]


def diagnosis(state,table=None):
    d,result=active(state)
    manifest=result["manifest"] if result else freeze(d,variant="interactive")
    if table is None:
        require(result and result.get("plan"),"请先生成课表或选择待校验的课表 JSON")
        table=result["plan"]
    a=audit(d,table,manifest,state["incident"]["impact"]["affected"] if state["incident"] else ())
    safe=a["valid"]
    return dict(valid=safe,errors=a["errors"][:100],hard_violations=a["hard_violations"],N=manifest["N"],
                K=a["K"] if safe else None,input_hash=manifest["input_hash"],table_hash=digest(table),
                recorded=bool(result and result.get("plan")==table),pass_95=None)


def installed_plan(state,table):
    """Bring in a fully rechecked external timetable only after explicit user selection."""
    require(not state["incident"],"事故期间禁止替换基线")
    d=state["doc"]
    m=freeze(d,variant="interactive")
    a=diagnosis(state,table)
    require(a["valid"],"无法使用未通过校验的课表")
    c=candidate(d,m,table,label="imported")
    return dict(state,normal=c,comparison=None,previous=None,action="checked_external",attempt=None)


def event_input(state,options):
    d=state["doc"]
    plan=state["normal"]["plan"]
    level=options["level"]
    name=options["event"]
    cutoff=options.get("cutoff") or d["calendar"]["first"]
    require(level in SPEC["levels"] and name in SPEC["events"],"请选择已登记的事故与强度")
    require(d["calendar"]["first"]<=day(cutoff)<=d["calendar"]["last"],"日期超出学期")
    if not options.get("explicit"):
        require(state["identity"]["kind"]!="local","本机导入资料需要填写实际受影响资源")
        e=design(d,plan,name,level,seed=state["normal"]["manifest"]["seed"],cutoff=cutoff)
    else:
        e=dict(event=name,level=level,seed=state["normal"]["manifest"]["seed"],cutoff=cutoff,
               input_hash=digest(d),original_hash=digest(plan),target_course=None,basis="explicit_local")
        for k in ("teachers","rooms","buildings","sections"):
            values=options.get(k,[])
            require(isinstance(values,list) and all(isinstance(x,str) for x in values)
                    and len(values)==len(set(values)),"资源标识无效或重复")
            e[k]=values
        if "roster_json" in options:
            from ..exchange import read_json
            require("new_students" not in options,"请只提供一份新增名册")
            options=dict(options,new_students=read_json(options["roster_json"]))
        e.update(minutes=options.get("minutes",0),new_students=options.get("new_students",[]))
        require(type(e["minutes"]) is int and 0<=e["minutes"]<=1440,"转场增量须为整数分钟")
        require(isinstance(e["new_students"],list),"新增请求必须是匿名学生数组")
        for p in e["new_students"]:
            inspect_person(p,"students")
        keys=dict(instructor_absence="teachers",lab_closure="rooms",building_closure="buildings",
                  section_cancelled="sections",demand_surge="new_students",travel_delay="minutes")
        used=[k for k,v in keys.items() if e[v]]
        require((len(used)>=2 if name=="compound" else used==[name]),"请填写与事故类型对应的资源，叠加至少两类")
        if name=="lab_closure":
            labs=set(laboratories(d))
            require(set(e["rooms"])<=labs,"请选择有实验用途的房间")
    require(any(e[k] for k in ("teachers","rooms","buildings","sections","minutes","new_students")),
            "该场景没有可施加的实际影响，请核对资源、日期或需求")
    return e


def laboratories(d):
    return sorted({r["id"] for r in d["rooms"] if "lab" in r["features"]}|
          {o["room"] for s in d["sections"] if s["component"]=="LAB" or "lab" in s.get("features",[])
           for o in s["options"] if o.get("room")})


def disrupt(state,options):
    normal=state["normal"]
    require(not state["incident"] and normal and normal["plan"],"请先独立校验常态课表")
    require(diagnosis(state)["valid"],"常态课表核验失败")
    e=event_input(state,options)
    update=repair(state["doc"],normal["plan"],e,variant="interactive",service_first=True,
                  retain=True,match_before=True)
    variants={}
    for method,b in update["methods"].items():
        valid=bool(b["audit"] and b["audit"]["valid"] and b["solver"]["plan"])
        c=candidate(update["changed"],update["manifest"],b["solver"]["plan"] if valid else None,
                    label=method,log=b["solver"],summary=b["summary"],affected=update["impact"]["affected"])
        c.update(change=b["change"])
        variants[method]=c
    incident={k:v for k,v in update.items() if k!="methods"}
    incident["choices"]=variants
    return dict(state,incident=incident,active="global",action="incident",attempt=None)


def switch(state,options):
    require(state["incident"] and options["strategy"] in state["incident"]["choices"],"没有该修复方案")
    return dict(state,active=options["strategy"],action="preview")


def restore(state,options):
    require(state["incident"],"当前没有事故")
    rollback(state["doc"],state["normal"]["plan"],state["incident"]["rollback"],
             restored=options.get("restored") is True)
    return dict(state,incident=None,active=None,action="restored")


def previous(state):
    require(not state["incident"] and state.get("previous") and state["previous"]["plan"],"无可对照方案")
    d=state["doc"]
    old,new=state["normal"],state["previous"]
    require(audit(d,new["plan"],new["manifest"])["valid"],"先前课表已经失效")
    return dict(state,normal=new,previous=old,comparison=comparison(old["audit"],new["audit"],
       old["loads"],new["loads"]),action="compared",attempt=None)


def person_details(state,options):
    """Calculate daily load for one alias using the selected plan's dated occurrences."""
    from ..campus.metrics import _measure
    d,c=active(state)
    require(c and c["audit"],"请先核验课表")
    role=options.get("role")
    uid=options.get("id")
    require(role in ("instructor","student") and isinstance(uid,str),"请选择一位师生")
    faculty=role=="instructor"
    a=c["audit"]
    p=(next((t for t in d["teachers"] if t["id"]==uid),None) if faculty else cohort(d)[0].get(uid))
    require(p,"没有对应的匿名标识")
    ids=a["taught"][uid] if faculty else a["outcomes"][uid]["sections"]
    data=_measure(p,ids,a,{s["id"]:s for s in d["sections"]},
                  {r["building"]:r["campus"] for r in d["rooms"]},d["travel"],faculty,True)
    prior=state["previous"] if not state["incident"] else None
    detail=dict(id=uid,role=role,load=data,sections=ids,
                baseline=prior["loads"][role]["people"][uid] if prior and prior.get("loads") else None)
    if not faculty:
        detail.update(requests=p.get("requests",[]),assignments=c["plan"]["assignments"][uid])
    return detail
