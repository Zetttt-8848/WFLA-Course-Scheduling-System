"""Local vs campus-wide recovery, anchored to an immutable, audited incumbent."""
from __future__ import annotations
from datetime import datetime,timezone
from time import monotonic
from .disrupt import impact,quarantine
from .audit import audit
from .metrics import measure
from .runner import environment,execute,peak_mib,signpost
from .protocol import SPEC,digest,freeze,at_least,cohort
from .schema import Invalid


def _quarantine_report(context,manifest):
    start=monotonic()
    doc=context["changed"]
    plan,review=quarantine(doc,context["baseline"],context["diagnostic"])
    elapsed=monotonic()-start
    raw=dict(mode="none",scope="withdraw_only",plan=plan,stages=[],seed=manifest["seed"],
             **manifest["limits"],peak_mib=peak_mib(),candidate_s=elapsed,runtime_s=elapsed,
             status="WITHDRAWN" if review["valid"] else "NO_SAFE_PLAN")
    # Keep an invalid withdrawal only as a diagnosis, never as an operable timetable.
    if not review["valid"]:
        raw.update(plan=None,candidate_s=None,diagnostic_errors=review["errors"])
    a,status=signpost(doc,manifest,raw,affected=context["affected"])
    return dict(manifest=manifest,solver=raw,audit=a,summary=status,environment=environment(),
                started_utc=datetime.now(timezone.utc).isoformat(),audit_s=monotonic()-start-elapsed)


def _targets(context,strategy):
    if strategy=="global":
        return None,()
    if strategy!="local":
        raise Invalid("Unknown strategy")
    d=context["changed"]
    ids=context["displaced"]
    # Within a local search, affected courses may use previously unopened,
    # authorized sections. Every unrelated placement and incumbent remains frozen.
    troubled={s["course"] for s in d["sections"] if s["id"] in ids}
    troubled.update(code for p in d["students"] if p["id"] in context["entrants"]
                     for r in p.get("requests",[]) for code in r["courses"])
    for c in d["courses"]:
        if set(c.get("aliases",[])) & troubled:
            troubled.add(c["id"])
    old=context["baseline"]["open"]
    fixed={s["id"]:old.get(s["id"]) for s in d["sections"] if s["id"] not in ids and
           (s["id"] in old or s["course"] not in troubled)}
    locked=set(context["before"]["outcomes"])-context["touched"]
    return fixed,locked


def _teacher_effects(x,y,before,after,incident):
    delta={}
    for tid,old in before["instructor"]["people"].items():
        new=after["instructor"]["people"][tid]
        old_rate,new_rate=old["preference_rate"],new["preference_rate"]
        rec=dict(minutes=new["class_minutes"]-old["class_minutes"],
                 async_minutes=new["async_minutes"]-old["async_minutes"],
                 peak=new["peak"]-old["peak"],unpopular=new["unpopular"]-old["unpopular"],
                 preference_loss=(old_rate-new_rate if old_rate is not None and new_rate is not None else None),
                 previously_affected=tid in incident["staff"],conflicts=0)
        if (x["taught"][tid]!=y["taught"][tid] or any(rec[k] for k in
            ("minutes","async_minutes","peak","unpopular","preference_loss")) or tid in incident["staff"]):
            delta[tid]=rec
    return delta


def changes(context,event,bundle,old_loads,limits,elapsed):
    """All recovery fractions refer to the *same* original victims and incumbent cohort."""
    d=context["changed"]
    old,now=context["before"],bundle["audit"]
    plan=bundle["solver"]["plan"]
    original=context["baseline"]
    affected=context["affected"]
    entrants=context["entrants"]
    out=dict(affected=len(affected),recovered=None,newly_unserved=None,changed_sections=None,
             incumbent_N=old["N"],new_N=len(entrants),overall_N=old["N"]+len(entrants),
             affected_ids=sorted(affected),new_ids=sorted(entrants),
             max_changed_share=limits["max_changed_share"],limit_s=limits["recovery_seconds"],
             recovery_s=elapsed,recovery_ok=False,recovery_rate=None,combined_threshold=False)
    if not plan or not now or not now["valid"]:
        out["failure"]="no_valid_solution"
        return out
    complete={uid for uid,v in now["outcomes"].items() if v["complete"]}
    new_bad=context["intact"]-complete
    modified={s for s in original["open"].keys()|plan["open"].keys()
              if original["open"].get(s)!=plan["open"].get(s)}
    old_count=len(original["open"])
    change_ok=100*len(modified)<=round(100*limits["max_changed_share"])*old_count
    on_time=elapsed is not None and elapsed<=limits["recovery_seconds"] and bundle["summary"]["within_memory"]
    restored=affected & complete if on_time else set()
    ratio=at_least(len(restored),len(affected),SPEC["recovery_min_percent"])
    reached=(ratio is not False and on_time and change_ok and len(new_bad)<=SPEC["allowed_newly_unserved"])
    updated={uid for uid in old["outcomes"] if
             original["assignments"][uid]!=plan["assignments"][uid] or
             modified.intersection(old["outcomes"][uid]["sections"]+now["outcomes"][uid]["sections"])}
    moved_staff={tid for tid in old["taught"]
                 if modified.intersection(old["taught"][tid]+now["taught"][tid])}
    fresh=measure(d,now)
    staff=_teacher_effects(old,now,old_loads,fresh,context)
    for tid in moved_staff:
        staff.setdefault(tid,dict(minutes=0,async_minutes=0,peak=0,unpopular=0,preference_loss=None,
                                  previously_affected=tid in context["staff"],conflicts=0))
    out.update(changed_sections=len(modified),changed_share=len(modified)/old_count if old_count else None,
               edits=[dict(section=s,before=original["open"].get(s),after=plan["open"].get(s))
                      for s in sorted(modified)],
               newly_unserved=len(new_bad),newly_unserved_ids=sorted(new_bad),
               reallocated_ids=sorted(updated),previously_unaffected_students_changed=len(updated-context["touched"]),
               instructors_changed=sorted(moved_staff),previously_unaffected_instructors_changed=len(moved_staff-context["staff"]),
               incumbent_K=len(complete-entrants),new_K=len(complete & entrants),
               unserved_ids=sorted(now["outcomes"].keys()-complete),instructor_effects=staff,
               recovered=len(restored),recovered_ids=sorted(restored),unrecovered_ids=sorted(affected-restored),
               recovery_rate=len(restored)/len(affected) if affected else None,
               restored_late=len(affected & complete-restored),within_change_limit=change_ok,
               within_deadline=bool(on_time),victim_threshold=ratio,recovery_ok=bool(reached),
               combined_threshold=bool(reached and bundle["summary"]["threshold_met"]))
    return out


def _limits(event):
    return SPEC["levels"].get(event["level"],dict(recovery_seconds=20,max_changed_share=1))


def repair(doc,plan,event,*,strategies=None,variant="development",mode="coverage",service_first=False,
           retain=False,match_before=False,entry_guard=False):
    """The three methods all start from the same plan and receive their own fixed budget."""
    start=monotonic()
    context=impact(doc,plan,event)
    if entry_guard and (not service_first or not context["entrants"]):
        raise Invalid("The entry guard requires a new demand roster and service thresholds")
    changed=context["changed"]
    # Lock the expanded roster before running any allocation method.
    manifest=freeze(changed,variant=variant)
    if manifest["N"]!=context["before"]["N"]+len(context["entrants"]):
        raise Invalid("Incident changed or lost pre-existing demand")
    shared_time=monotonic()-start
    if changed.get("history"):
        from .horizon import remaining_term
        residual=remaining_term(doc,plan,event["cutoff"],context["before"])
        prev=audit(residual,{**plan,"input_hash":digest(residual)})
        old_loads=measure(residual,prev)
    else:
        old_loads=measure(doc,context["before"])
    limits=_limits(event)
    if service_first:
        shared_time=monotonic()-start
    methods={}
    for strategy in strategies or SPEC["repairs"]:
        clock=monotonic()
        if strategy=="none":
            b=_quarantine_report(context,manifest)
        else:
            fixed,locked=_targets(context,strategy)
            budget=limits["recovery_seconds"]-shared_time-(monotonic()-clock)
            ceiling=None
            if service_first:
                # Reserve replay time before the deadline. The budget never increases.
                budget-=min(1.0,.05*limits["recovery_seconds"])
                ceiling=(round(100*limits["max_changed_share"])*len(plan["open"]))//100
            b=execute(changed,mode=mode,variant=variant,manifest=manifest,before=plan,
                      affected=context["affected"],locked_people=locked,fixed=fixed,
                      preserve=context["intact"],seconds_left=budget,change_ceiling=ceiling,retain=retain,
                      match_before=match_before,entrant_target=context["entrants"] if entry_guard else ())
        elapsed=monotonic()-clock+shared_time
        b["change"]=changes(context,event,b,old_loads,limits,elapsed)
        if service_first:
            # Delivery includes an independent audit and generating the impact report.
            elapsed=monotonic()-clock+shared_time
            if elapsed>limits["recovery_seconds"] and b["change"].get("within_deadline"):
                b["change"]=changes(context,event,b,old_loads,limits,elapsed)
            b["change"]["recovery_s"]=elapsed
        methods[strategy]=b
    return dict(event=event,changed=changed,manifest=manifest,
                impact={k:sorted(context[k]) for k in ("affected","entrants","intact","staff","displaced","touched")},
                detection_s=shared_time,raw_errors=context["diagnostic"]["errors"],
                methods=methods,rollback=dict(required_original=digest(doc),required_plan=digest(plan),
                                            must_recheck_restored_resources=True))


def rollback(doc,plan,record,*,restored):
    """Even the original schedule needs another fresh full check under restored conditions."""
    if not restored or digest(doc)!=record["required_original"] or digest(plan)!=record["required_plan"]:
        raise Invalid("Rollback blocked until the original resource state is restored and verified")
    if not audit(doc,plan)["valid"]:
        raise Invalid("Rollback no longer safe")
    return plan
