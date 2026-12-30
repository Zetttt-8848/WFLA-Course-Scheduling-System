"""Present audited outcomes, explicit uncertainty and cohort-level effects to the local browser."""
from __future__ import annotations
from functools import lru_cache
from collections import Counter
import json

from .service import ROOT,active,laboratories,school_info
from ..campus.protocol import cohort,freeze,scenarios
from ..campus.diagnostics import seat_cuts
from ..campus.runner import read
from ..directory import by_school
from ..catalogs.model import read_rows
from ..policies import level_audit

SCALARS=("required","required_met","required_rate","primary_rate","alternative_rate","teachers_used",
         "choice_total","first_choices","approved_alternatives","open_count","candidate_sections")
FLAGS=("status","runtime_s","candidate_s","peak_mib","groups","routes","complete_search","scope","limit_reason",
       "flow_nodes","flow_arcs","max_flow_width","represented_paths","path_count_bits","ratio_scale","exchange_audit")


def indices(v,keys):
    return {k:v.get(k) for k in keys}


def outcomes(c):
    if not c:
        return None
    a=c["audit"]
    m=c["manifest"]
    s=c["summary"]
    result=dict(label=c["label"],valid=bool(a and a["valid"]),N=m["N"],K=a["K"] if a else None,
                hard_violations=a["hard_violations"] if a else None,pass_95=None,threshold=s.get("threshold_met"),
                status=s.get("status"),log=indices(c["log"],FLAGS),limits=m["limits"],seed=m["seed"])
    if a:
        result.update(indices(a,SCALARS))
        if "seat_expansion" in a:
            result["seat_expansion"]=a["seat_expansion"]
        result.update(groups_below=sum(not g["threshold_met"] for g in a["groups"]),worst=a["groups"][0]
                       if a["groups"] else None)
        if c["loads"]:
            for role in ("student","instructor"):
                result[role]=dict(active_n=len(c["loads"][role]["active_ids"]),
                                  all=c["loads"][role]["all"],active=c["loads"][role]["active"])
    if c.get("change"):
        result["change"]=c["change"]
    if c.get("probe"):
        result["probe"]=c["probe"]
    return result


def _time(x):
    return f"{x//60:02d}:{x%60:02d}"


def board(state):
    doc,c=active(state)
    a=c["audit"] if c else None
    people,duplicates,zero=cohort(doc)
    m=c["manifest"] if c else freeze(doc,variant="interactive")
    sections=[]
    sources=(doc.get("provenance") or {}).get("offerings")
    for sec in doc["sections"]:
        k=sec["id"]
        chosen=c["plan"]["open"].get(k) if c and c["plan"] else None
        choice=next((o for o in sec["options"] if o["id"]==chosen),None)
        blocks=[list(x[:3]) for x in a["events"][k]] if a and chosen else []
        details=indices(sec,("id","course","component","intensity","intensity_source","link","locked","occupied",
                            "required","reserves","status","cancelled","features","prep_minutes","grading_minutes",
                            "homework_minutes","workload_source","async_minutes"))
        details.update(choice=choice,choices=len(sec["options"]),blocks=blocks,
                       seats=a["occupancy"].get(k) if a else None)
        if state["identity"]["kind"]=="published" and isinstance(sources,dict):
            ref=sources.get(k,{})
            if isinstance(ref,dict):
                details["source"]=ref.get("url")
        details["pools"]=[p["id"] for p in doc.get("seat_pools",[]) if k in p["sections"]]
        sections.append(details)

    def person(role,k,v):
        out=indices(v,("id","campus","year","majors","disciplines","min_credits","max_credits")
                    if role=="student" else ("id","max_minutes","qualified"))
        if a:
            if role=="student":
                out.update(a["outcomes"][k])
            else:
                out.update(sections=a["taught"][k])
            out["load"]=c["loads"][role]["people"][k]
        return out
    meta=dict(N=m["N"],enrolled=m["enrolled_count"],classified=m["covered_records"],duplicates=len(duplicates),
              zero=len(zero),incomplete=sum(1 for p in people.values() if p.get("incomplete") or not p.get("requests")),
              input_hash=m["input_hash"],demand_hash=m["demand_hash"],pass_95=None)
    if meta["enrolled"] is not None:
        meta["unaccounted"]=meta["enrolled"]-meta["classified"]
    d=dict(identity=state["identity"],school=school_info(doc["school_id"]),schema=doc["schema"],
           school_id=doc["school_id"],evidence_type=doc["evidence_type"],term=doc["term"],
           scenario=doc["scenario_id"],calendar=doc["calendar"],meta=meta,stats=outcomes(c),
           courses=[indices(x,("id","credits","components","aliases")) for x in doc["courses"]],
           sections=sections,teachers=[person("instructor",v["id"],v) for v in doc["teachers"]],
           students=[person("student",k,v) for k,v in sorted(people.items())],
           rooms=[indices(r,("id","building","campus","capacity","features")) for r in doc["rooms"]],
           laboratories=laboratories(doc),groups=a["groups"] if a else [],pools=a.get("seat_pools",{}) if a else {},
           cuts=seat_cuts(doc),action=state["action"],attempt=state["attempt"],original=outcomes(state["normal"]),
           incident=None,previous=None,paired=None,has_published="published" in doc)
    if c and c.get("fill") and not state["incident"]:
        from .fill import view
        d["fill"] = view(c["fill"])
    if a:
        counts = Counter(v["assigned"] for v in a["outcomes"].values())
        d["access_counts"] = dict(zero=counts[0], one=counts[1],
                                  partial=sum(v["assigned"] > 0 and not v["complete"]
                                              for v in a["outcomes"].values()))
    if state.get("incident"):
        z=state["incident"]
        event={k:v for k,v in z["event"].items() if k not in ("new_students","input_hash","original_hash")}
        event["added"]=len(z["event"]["new_students"])
        d["incident"]=dict(event=event,impact=z["impact"],detected=z["detection_s"],
                           errors=z["raw_errors"][:150],error_count=len(z["raw_errors"]),
                           options={k:outcomes(v) for k,v in z["choices"].items()},active=state["active"])
        before=state["normal"]["plan"]["open"]
        original={s["id"]:s for s in state["doc"]["sections"]}
        for section in sections:
            sid=section["id"]
            section["before"]=next((o for o in original[sid]["options"] if o["id"]==before.get(sid)),None)
    elif state["comparison"]:
        before=state["previous"]
        d["previous"]=outcomes(before)
        pair=state["comparison"]
        d["paired"]={**indices(pair,("lost","mandatory_losses","no_loss_guard","both_primary_improved")),
                     **{r:indices(pair[r],("common","paired")) for r in ("student","instructor")}}
    if state["identity"]["kind"]=="usc":
        # A test population is not the university's headcount.
        d["meta"].update(enrolled=None,unaccounted=None)
        if not state.get("incident") and a and a["valid"]:
            from .usc import details
            d["usc"]=details(state,doc,a)
    if state["identity"]["kind"]=="fig":
        from .fig import details
        d["fig"]=details(state,doc,a)
        lookup={u:g["id"] for g in d["fig"]["groups"] for u in g["students"]}
        for p in d["students"]:
            p["fig"]=lookup.get(p["id"])
    return d


def _program_titles(school, programs):
    """Label long source lists only at the same school, program identifier and public URL."""
    folder=ROOT/"catalogs"/"pathways"/"branches"/"data"/school
    if not folder.is_dir():
        return programs
    targets={(p["id"],url) for p in programs if len(p["urls"])>1 and "edition" not in p for url in p["urls"]}
    names={}
    for file in sorted(folder.glob("pages-*.jsonl")):
        for page in read_rows(file):
            source=page["source"]
            labels=[source["label"]] if source.get("label") else [name for _,name in source.get("via",[])]
            for pid in page["program_ids"]:
                key=pid,page["url"]
                if key in targets and labels:
                    names[key]=list(dict.fromkeys(labels))
    result=[]
    for p in programs:
        titles=[names.get((p["id"],url),[]) for url in p["urls"]]
        result.append({**p,"source_titles":titles} if any(titles) else p)
    return result


@lru_cache(maxsize=1)
def research():
    """Explanation only. Published experiments and simulations remain in separate fields."""
    profiles=read(ROOT/"policies/profiles.json")
    ins={r["school_id"]:r for r in read(ROOT/"census/institutions.json")}
    catalogs={r["school_id"]:r for r in read(ROOT/"catalogs/coverage.json")}
    sources=read(ROOT/"catalogs/sources.json")
    curriculum=by_school()
    union=level_audit.enriched()
    offerings={s["school_id"]:s for s in union["schools"]}
    panel={}
    for k,p in profiles.items():
        catalog=catalogs[k]
        src=[dict(url=v["url"],source=v["locator"],date=v.get("extracted"),kind="policy")
             for v in p["sources"].values()]
        src.extend(dict(url=s["url"],source=s["table"],date=s["accessed"],kind="catalog")
                   for s in sources if s["school_id"]==k)
        panel[k]=dict(info=school_info(k),headcount=ins[k],calendar=p["calendar"],
                      rules=p["rules"],calendar_gaps=p["gaps"],templates=len(p["templates"]),
                    curriculum=curriculum[k]["counts"],programs=_program_titles(k,curriculum[k]["programs"]),
                    entry=curriculum[k]["entry"],
                    directory_version=curriculum[k]["directory_version"],new_editions=curriculum[k].get("new_editions"),
                    bands=curriculum[k]["band"],offerings=list(offerings[k]["datasets"]),
                    reference=indices(offerings[k],("anchor_dataset","anchor_key_basis","anchor_ids",
                                      "anchor_ids_with_clock","comparable_sources","incomparable_sources",
                                      "historical_ids","historical_ids_with_clock")),
                      catalog=indices(catalog,("official_total","official_measure","verified_programs","comparable",
                                      "mapped_programs","distinct_titles","term","scope","gaps")),
                    sources=src,evidence={},normal=[],emergency=[],scale=[],public=[],confirmation=[],
                    revised=[],bounds=[],intake=[],sensitivity=[],standby=[],callup=[])
    counts=Counter()
    from ..ledger import lines
    for raw in lines():
        r=json.loads(raw)
        item=panel.get(r["school_id"])
        if not item:
            continue
        category=r["evidence_type"]
        counts[category]+=1
        item["evidence"][category]=item["evidence"].get(category,0)+1
        x=r.get("coverage") or {}
        base=indices(r,("scenario_id","run_id","status","N","K","hard_violations","affected",
                     "recovered","newly_unserved","runtime_s","student_load_p95","instructor_load_p95"))
        if category=="real_full":
            item["confirmation"].append({**base,**indices(r,("term","pass_95","blocker"))})
            continue
        if category=="public_simulation" and r["status"]!="registered":
            fields=indices(x,("setting","method","threshold_met","groups_below"))
            if fields.get("groups_below") is None:
                fields["groups_below"]=x.get("below")
            if (x.get("proven_loss") is True and r["K"] is None
                    and type(x.get("before")) is int and type(x.get("retained_upper")) is int
                    and 0<=x["retained_upper"]<x["before"]):
                fields["retention"]=dict(original=x["before"],upper=x["retained_upper"],
                                         minimum_loss=x["before"]-x["retained_upper"])
            if type(x.get("coverage_upper")) is int and r["K"]==x["coverage_upper"]:
                fields["coverage_upper"]=x["coverage_upper"]
            item["public"].append(dict(base,term=r["term"],**fields))
        if category!="synthetic":
            continue
        if r["run_id"].startswith("advance-sections-v1-"):
            item["standby"].append(dict(base,**indices(x,("condition","H","certified","extra_teaching_minutes",
               "empty_on_new","new_component_seats","new_sections","new_K","new_N","edit_limit",
               "joint_plus_entry","recovery_s","changed_sections","peak_guard","groups_below"))))
        if r["run_id"]=="reservation-call-v1":
            item["callup"].append(dict(base,**indices(x,("room_change","H","certified","inactive","eligible",
                "deferred","active_minutes","staffed_minutes","held_seats","held_instructors","held_rooms",
                "activated","strict","direct","new_K","new_N","max_edits","changed_sections","recovery_s",
                "previously_unaffected_students_changed","previously_unaffected_instructors_changed",
                "instructor_better","instructor_worse","both_primary_improved","peak_guard","vs_active",
                "parent_bound_excludes","parent_strict","groups_below"))))
        if r["run_id"]=="scale-roster-v1":
            item["scale"].append(dict(base,**indices(x,("groups_below","threshold_met","lab_bounds"))))
        if r["run_id"] in ("scale-redesign-v1","scale-balance-v2","scale-protect-v3"):
            item["sensitivity"].append(dict(base,**indices(x,("groups_below","threshold_met","added_rooms","lost"))))
        if r["run_id"] in ("capture-recovery-v2-coordinated","frozen-transfer-v1-coordinated"):
            item["revised"].append(dict(base,**indices(x,("required","combined_threshold","new_K","new_N",
                               "recovery_s","changed_sections","previous_K","previous_met","ceiling"))))
        if r["run_id"]=="intake-limit-v1":
            item["bounds"].append(dict(base,**indices(x,("new_K","new_N","K_upper","new_upper","extra_lower_bound",
                       "outside_existing_rooms_floor","entrant_impossible","whole_impossible"))))
        if r["run_id"].startswith("intake-resources-v1-"):
            item["intake"].append(dict(base,**indices(x,("condition","repeat_of","new_K","new_N",
              "joint_plus_entry","additional_places","activated","edit_limit","changed_sections","recovery_s"))))
        if r["run_id"].startswith("policy-grid-v1-"):
            if r["scenario_id"]=="normal":
                item["normal"].append(dict(base,**indices(x,("method","groups_below","threshold_met","worst"))))
            elif x.get("method")=="global":
                item["emergency"].append(dict(base,**indices(x,("required","combined_threshold",
                                "new_K","new_N","recovery_s","changed_sections","within_deadline"))))
    return dict(schools=panel,counts=counts,required=len(list(scenarios())),edition=union["edition"],
                level_overlay=union["level_overlay"],level_version=union["level_version"])
