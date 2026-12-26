"""Joint CP-SAT placement and allocation. No branch-specific or school-specific answers."""
from __future__ import annotations
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from time import monotonic

from ortools.sat.python import cp_model

from .choices import Instance, intersect
from .protocol import SPEC, digest
from .schema import Invalid
from .matching import costs as matching_costs,match as match_assignments


def _days(events):
    daily=defaultdict(list)
    for event in events:
        daily[event[0]].append(event)
    return daily


def _load(row):
    return (row[2]-row[1])*row[5]


def _student_cost(p, route):
    """Peak first, then concentration, breaks, commuting and preferences."""
    daily=_days(x for opt in route.choices for x in opt.events)
    peak=0
    cost=0
    preferences=p.get("preferences",{})
    settings=SPEC["comfort"]
    for d,rows in daily.items():
        rows.sort()
        peak=max(peak,sum(map(_load,rows)))
        if "MTWRFSU"[date.fromisoformat(d).weekday()] in preferences.get("avoid_days",[]):
            cost+=45
        meal_start,meal_end,meal_length=settings["meal"]
        available=0
        begin=meal_start
        for x in rows:
            available=max(available,min(x[1],meal_end)-begin)
            begin=max(begin,x[2])
            cost+=15*((x[1]<settings["early"])+(x[2]>settings["late"]))
        if max(available,meal_end-begin)<meal_length:
            cost+=30
        for left,right in zip(rows,rows[1:]):
            gap=right[1]-left[2]
            if gap<=settings["adjacent_gap_minutes"] and min(left[5],right[5])>=settings["intensity_threshold"]:
                cost+=50
            cost+=max(0,gap-settings["long_gap"])//5 + (10 if left[3]!=right[3] else 0)
    if preferences.get("pace")=="compact":
        cost+=30*len(daily)
    if preferences.get("pace")=="spread":
        cost+=peak
    return peak, peak*4+cost


def _resource_constraints(model,inst,opened):
    rooms,faculty,courses=defaultdict(list),defaultdict(list),defaultdict(list)
    for pool in inst.raw.get("seat_pools",[]):
        if "max_open" in pool:
            model.add(sum(opened[x.key] for sid in pool["sections"]
                          for x in inst.by_section[sid])<=pool["max_open"])
        if "max_offered" in pool:
            offered=sum((x.seats+inst.sections[sid].get("occupied",0))*opened[x.key]
                        for sid in pool["sections"] for x in inst.by_section[sid])
            model.add(offered+pool.get("outside",0)<=pool["max_offered"])
    if "seat_expansion" in inst.raw:
        inst.expense=sum(inst.increase[key]*x for key,x in opened.items())
        model.add(inst.expense<=inst.raw["seat_expansion"]["budget"])
    for x in inst.placements.values():
        courses[x.course].append(x)
        if x.room:
            rooms[x.room].append(x)
        for t in x.teachers:
            faculty[t].append(x)
    for sid,s in inst.sections.items():
        alternatives=[opened[x.key] for x in inst.by_section[sid]]
        mandatory=s.get("required") or s.get("occupied") or s.get("locked") not in (None,"CLOSED")
        if mandatory or inst.fixed.get(sid) is not None:
            model.add(sum(alternatives)==1)
        elif alternatives:
            model.add_at_most_one(alternatives)
    for cid,c in inst.courses.items():
        count=sum(opened[x.key] for x in courses[cid])
        model.add(count>=c.get("min_sections",0))
        if "max_sections" in c:
            model.add(count<=c["max_sections"])
    for groups,travel in ((rooms,None),(faculty,inst.travel)):
        for choices in groups.values():
            inst.check_time()
            for a,b in combinations(choices,2):
                if a.sec!=b.sec and intersect(a.events,b.events,travel):
                    model.add_at_most_one(opened[a.key],opened[b.key])
    for tid,t in inst.teachers.items():
        terms=faculty[tid]
        prior=inst.history.get("teacher_usage",{}).get(tid,{})
        held=set(prior.get("sections",[]))
        count=len(held)+sum(opened[x.key] for x in terms if x.sec not in held)
        load=prior.get("minutes",0)+sum(opened[x.key]*x.contact for x in terms)
        model.add(load<=t["max_minutes"])
        model.add(load>=t.get("min_minutes",0))
        model.add(count>=t.get("min_sections",0))
        if "max_sections" in t:
            model.add(count<=t["max_sections"])
        for label in ("max_daily","max_weekly"):
            if label not in t:
                continue
            windows=defaultdict(list)
            for x in terms:
                for day,a,b,*_ in x.events:
                    key=day if label=="max_daily" else date.fromisoformat(day).isocalendar()[:2]
                    windows[key].append((x.key,b-a))
            scopes={(tuple(w),0 if label=="max_daily" else prior.get("weeks",{}).get("%d-W%02d"%key,0))
                    for key,w in windows.items()}
            for entries,used in sorted(scopes):
                model.add(used+sum(opened[k]*m for k,m in entries)<=t[label])
    return faculty


def _teachers(model,inst,faculty,opened):
    peaks=[]
    penalty=[]
    for tid,choices in faculty.items():
        if not choices:
            continue
        pref=inst.teachers[tid].get("preferences",{})
        dates=defaultdict(list)
        for x in choices:
            for e in x.events:
                dates[e[0]].append((x.key,_load(e)))
                if "MTWRFSU"[date.fromisoformat(e[0]).weekday()] in pref.get("avoid_days",[]):
                    penalty.append(45*opened[x.key])
                if e[1]<SPEC["comfort"]["early"] or e[2]>SPEC["comfort"]["late"]:
                    penalty.append(15*opened[x.key])
        peak=model.new_int_var(0,14400,"teacher peak")
        model.add_max_equality(peak,[0,*[sum(opened[key]*v for key,v in combo)
                                        for combo in {tuple(row) for row in dates.values()}]])
        peaks.append(peak)
        by_day=defaultdict(list)
        for x in choices:
            for event in x.events:
                by_day[event[0]].append((event,x))
        pair_cost=Counter()
        for events in by_day.values():
            for (a,left),(b,right) in combinations(sorted(events,key=lambda e:e[0]),2):
                if left.sec==right.sec or a[2]>b[1]:
                    continue
                gap=b[1]-a[2]
                cost=(50 if gap<=SPEC["comfort"]["adjacent_gap_minutes"] and
                      min(a[5],b[5])>=SPEC["comfort"]["intensity_threshold"] else 0)
                cost+=max(0,gap-SPEC["comfort"]["long_gap"])//5+(10 if a[3]!=b[3] else 0)
                if cost:
                    pair_cost[left.key,right.key]+=cost
        for (a,b),cost in pair_cost.items():
            both=model.new_bool_var("paired teaching")
            model.add(both>=opened[a]+opened[b]-1)
            penalty.append(cost*both)
    peak_max=model.new_int_var(0,14400,"instructor maximum")
    model.add_max_equality(peak_max,[0,*peaks])
    return peak_max,4*sum(peaks)+sum(penalty)


def _seats(model,inst,opened,usage):
    # Pooled quotas can overlay several different CRNs including separate
    # times. A pool is additional to every constituent section limit.
    for pool in inst.raw.get("seat_pools",[]):
        used=sum(v for sid in pool["sections"] for _,v in usage[sid])
        external=pool.get("outside",0)+sum(inst.sections[sid].get("occupied",0)
                                            for sid in pool["sections"])
        model.add(used+external<=pool["capacity"])
    for sid,s in inst.sections.items():
        reserves=s.get("reserves",{})
        choices=inst.by_section[sid]
        total=sum(x.seats*opened[x.key] for x in choices)
        active=sum(opened[x.key] for x in choices)
        use=sum(v for _,v in usage[sid])
        model.add(use<=total)
        if s.get("min_size",0):
            model.add(use>=s["min_size"]*active)
        if not reserves:
            continue
        # A person belonging to several eligible groups can consume one seat only.
        buckets=defaultdict(list)
        for tags,v in usage[sid]:
            alloc=[]
            for tag in sorted(set(tags).intersection(reserves)):
                n=model.new_int_var(0,reserves[tag],"quota")
                buckets[tag].append(n)
                alloc.append(n)
            if alloc:
                model.add(sum(alloc)<=v)
        for tag,parts in buckets.items():
            model.add(sum(parts)<=reserves[tag])
        model.add(use-sum(v for row in buckets.values() for v in row)<=total-sum(reserves.values())*active)


def _quality_groups(person):
    majors=person.get("majors") or ["(unknown)"]
    year=str(person.get("year") or "(unknown)")
    return [("year",year),("campus",person.get("campus","(unknown)")),
            *(("discipline",label) for label in person.get("disciplines") or ["(unknown)"]),
            *(("major",m) for m in majors),*(("major_year",m,year) for m in majors)]


def _forced_capacity_bound(inst):
    """Disjoint deficient groups: each short seat excludes a different completion.

    The bound only relaxes constraints. Within each physical section take its
    largest remaining option. Across compulsory components take the smallest
    total. A student may witness at most one deficit, even across aliases.
    """
    forced=defaultdict(set)
    for uid,p in inst.people.items():
        for req in p.get("requests",[]):
            if len(req["courses"])==req.get("count",1):
                for code in req["courses"]:
                    forced[inst.alias[code]].add(uid)
    upper=defaultdict(int)
    for sid,s in inst.sections.items():
        upper[s["course"],s["component"]]+=max((x.seats for x in inst.by_section[sid]),default=0)
    deficient=[]
    for course,ids in forced.items():
        seats=min(upper[course,x] for x in inst.courses[course]["components"])
        if len(ids)>seats:
            deficient.append((len(ids)-seats,course))
    used=set()
    gap=0
    for short,course in sorted(deficient,reverse=True):
        if used.isdisjoint(forced[course]):
            gap+=short
            used.update(forced[course])
    return len(inst.people)-gap


def _compile(inst,model,opened,*,balanced,weights,preserve,expand,staff_only,
             max_routes,affected,partial,change_ceiling=None,retain=False,physical=False,flow=False,
             fair=False,service_minimum=None):
    faculty=_resource_constraints(model,inst,opened)
    stages=[]
    if staff_only:
        # A deliberately separate capacity-only first stage for decomposition benchmarks.
        return [("capacity_proxy",-sum(x.seats*opened[x.key] for x in inst.placements.values()))],[],0
    usage=defaultdict(list)
    grouped=[]
    complete=[]
    graduating=[]
    obligatory=[]
    first=[]
    affected_complete=[]
    entrant_complete=[]
    permits=opened
    if inst.equivalents:
        permits={key:sum(opened[alt] for alt in options) for key,options in inst.equivalents.items()}
    reassignments=[]
    floor_counts=defaultdict(list)
    student_cost=[]
    cost_people=0
    student_peak=model.new_int_var(0,14400,"student maximum") if balanced else None
    routes_total=0
    potential=defaultdict(list)
    generator=inst
    if physical:
        from .physical import PhysicalModel
        generator=PhysicalModel(inst,model,opened)
        inst.physical=generator
    if flow:
        from .flow import Compiler
        generator=Compiler(inst,model,permits,usage,max_routes)
        inst.diagram=generator
    # Flow groups include prior allocations. This lets each path track the
    # exact cost of a changed package without enumerating all paths.
    for members in inst.groups(expand=expand,preserve=preserve,affected=affected,
                               match_before=inst.match_before and not flow):
        uid=members[0]
        person=inst.people[uid]
        size=len(members)
        if flow:
            paths=generator.compile(members,must_complete=uid in preserve,partial=partial)
            routes_total+=paths.paths
            grouped.append((members,paths))
            served=sum(paths.complete)
            complete.append(served)
            if person.get("graduating"):
                graduating.append(served)
            if uid in affected:
                affected_complete.append(served)
            if uid in inst.new_entries:
                entrant_complete.append(served)
            obligatory.extend(paths.required)
            first.extend(paths.preferred)
            reassignments.extend(paths.changes)
            if fair:
                for key in _quality_groups(person):
                    floor_counts[key].append((size,served))
            cost_people+=size
            continue
        paths=[]
        good=[]
        offers=[]
        for route in generator.routes(uid,must_complete=uid in preserve,partial=partial):
            routes_total+=1
            if routes_total>max_routes:
                raise TimeoutError("route budget exhausted; no infeasibility proof")
            v=model.new_int_var(0,size,"people")
            if physical:
                generator.bind(person,route,v,size)
            for x in route.choices:
                if not physical:
                    model.add(v<=size*permits[x.key])
                usage[x.sec].append((person.get("tags",[]),v))
            if route.complete:
                good.append(v)
                if inst.readiness:
                    offer=model.new_bool_var("prospective full package")
                    for x in route.choices:
                        model.add(offer<=permits[x.key])
                        potential[x.sec].append((person.get("tags",[]),offer))
                    inst.offers.append((uid,offer,route))
                    offers.append(offer)
            if balanced and route.choices:
                peak,cost=_student_cost(person,route)
                if peak:
                    used=model.new_bool_var("route in use")
                    model.add(v<=size*used)
                    model.add(student_peak>=peak*used)
                student_cost.append(cost*v)
            if inst.before and not inst.match_before:
                old=inst.before["assignments"].get(uid)
                if old is not None and old!=route.allocation:
                    reassignments.append(v)
            if route.required:
                obligatory.append(route.required*v)
            if route.preferred:
                first.append(route.preferred*v)
            paths.append((v,route))
        if inst.match_before:
            reassignments.extend(matching_costs(model,members,paths,inst.before["assignments"]))
        if offers:
            model.add(sum(offers)<=1)
        model.add(sum(v for v,r in paths)==size)
        served=sum(good)
        grouped.append((members,paths))
        complete.append(served)
        if person.get("graduating"):
            graduating.append(served)
        if uid in affected:
            affected_complete.append(served)
        if uid in inst.new_entries:
            entrant_complete.append(served)
        if balanced:
            for key in _quality_groups(person):
                floor_counts[key].append((size,served))
        cost_people+=size
    _seats(model,inst,opened,usage)
    if inst.readiness:
        # The original N alone must satisfy minimum sizes, reservations and
        # shared ceilings. A second ledger checks simultaneous spare seats.
        extended=defaultdict(list,{sid:usage[sid]+potential[sid] for sid in inst.sections})
        _seats(model,inst,opened,extended)
    if retain:
        model.add(sum(complete)<=_forced_capacity_bound(inst))
    if inst.mandatory_minimum:
        model.add(sum(obligatory)<=inst.mandatory_upper)
    if service_minimum is not None:
        model.add(sum(complete)>=service_minimum["K"])
        model.add(sum(obligatory)>=service_minimum["required_met"])
    stages.append(("full_students",-sum(complete)))
    if entrant_complete:
        stages.append(("incoming_full_students",-sum(entrant_complete)))
    if graduating:
        stages.append(("graduating",-sum(graduating)))
    if obligatory:
        stages.append(("mandatory_units",-sum(obligatory)))
    if inst.readiness:
        stages.append(("spare_full_baskets",-sum(v for u,v,r in inst.offers)))
    if affected_complete:
        stages.append(("recovered",-sum(affected_complete)))
    if inst.before:
        changed=[]
        for sid in inst.sections:
            prev=inst.before["open"].get(sid)
            if prev is None:
                changed.append(sum(opened[x.key] for x in inst.by_section[sid]))
            else:
                changed.append(1-opened.get((sid,prev),0))
        stages.extend([("section_changes",sum(changed)),("student_changes",sum(reassignments))])
        if change_ceiling is not None:
            # No constraint is softened. If the independently frozen joint goal is
            # unreachable, still deliver maximum coverage under the original rules.
            met=model.new_bool_var("recovery service threshold")
            model.add(100*sum(complete)>=SPEC["goal"][0]*cost_people).only_enforce_if(met)
            model.add(100*sum(affected_complete)>=SPEC["recovery_min_percent"]*len(affected)).only_enforce_if(met)
            model.add(sum(changed)<=change_ceiling).only_enforce_if(met)
            if entrant_complete:
                model.add(100*sum(entrant_complete)>=SPEC["goal"][0]*len(inst.new_entries)).only_enforce_if(met)
            # One extra met dominates any difference in K. Maximizing K within
            # the same state avoids an extra solve just for the indicator.
            stages[0]=("service_then_full_students",-((cost_people+1)*met+sum(complete)))
    if "seat_expansion" in inst.raw:
        stages.append(("extra_authorized_seats",inst.expense))
    if fair and floor_counts:
        from .coverage_floor import attach
        floor,inst.ratio_scale=attach(model,floor_counts)
        stages.append(("worst_group_scaled",-floor))
    if balanced and floor_counts:
        floor=model.new_int_var(0,10000,"group floor")
        for terms in floor_counts.values():
            model.add(10000*sum(v for size,v in terms)>=floor*sum(size for size,v in terms))
        stages.append(("worst_group_basis_points",-floor))
    if first:
        stages.append(("preferred_units",-sum(first)))
    if balanced:
        ws,wt=weights
        t_peak,teachers=_teachers(model,inst,faculty,opened)
        stages.extend([("peak_envelope",ws*student_peak+wt*t_peak),
                       ("experience",ws*max(1,len(inst.teachers))*sum(student_cost)
                        +wt*max(1,cost_people)*teachers)])
    stages.append(("open_count",sum(opened.values())))
    stages.append(("capacity",sum(x.seats*opened[x.key] for x in inst.placements.values())))
    return stages,grouped,routes_total


def _decode(inst,solver,opened,grouped):
    selected={sid:oid for (sid,oid),v in opened.items() if solver.value(v)}
    assignments={}
    for uids,paths in grouped:
        if hasattr(inst,"diagram"):
            assignments.update(paths.decode(solver,uids))
            continue
        if inst.match_before:
            allocations=(route.allocation for v,route in paths for _ in range(solver.value(v)))
            assignments.update(match_assignments(uids,allocations,inst.before["assignments"]))
            continue
        offset=0
        for v,route in paths:
            count=solver.value(v)
            for uid in uids[offset:offset+count]:
                assignments[uid]=route.allocation
            offset+=count
        if offset!=len(uids):
            raise RuntimeError("Incomplete group ledger")
    return {"input_hash":digest(inst.raw),"open":selected,"assignments":assignments}


def _prospects(inst,engine):
    if not inst.readiness:
        return {}
    return {"spare":{u:r.allocation for u,v,r in inst.offers if engine.value(v)}}


class _Incumbents(cp_model.CpSolverSolutionCallback):
    """Keep whole, time-stamped, independently auditable plans during search."""
    def __init__(self,inst,opened,grouped,log,start,deadline):
        super().__init__()
        self.inst,self.opened,self.grouped=inst,opened,grouped
        self.log,self.start,self.deadline=log,start,deadline
        self.count=0

    def on_solution_callback(self):
        if monotonic()>=self.deadline:
            self.stop_search()
            return
        p=_decode(self.inst,self,self.opened,self.grouped)
        extra=_prospects(self.inst,self)
        now=monotonic()
        if now>self.deadline:
            self.stop_search()
            return
        self.count+=1
        self.log.update(plan=p,candidate_s=now-self.start,status="FEASIBLE",**extra)


def solve(doc,*,mode="coverage",seconds=20,seed=260901,workers=1,memory_mib=768,
          before=None,fixed=None,locked_people=(),preserve=(),affected=(),
          weights=(1,1),expand=False,max_routes=120000,partial=True,change_ceiling=None,
          retain=False,match_before=False,readiness=False,carry_mandatory=False,entrant_target=(),
          service_minimum=None):
    """Return one complete witness and a log. A timeout is not an infeasibility claim."""
    start=monotonic()
    deadline=start+seconds
    log=dict(mode=mode,seed=seed,workers=workers,seconds=seconds,memory_mib=memory_mib,
             weights=list(weights),stages=[],candidate_s=None,plan=None,complete_search=False)
    if mode not in ("coverage","physical","flow","fair_flow","balanced","published","decomposed","supply"):
        raise Invalid("Unknown optimization mode")
    if service_minimum is not None:
        from .coverage_floor import ensure_floor
        if mode!="fair_flow" or before is not None:
            raise Invalid("Aggregate service floors require a fresh fair_flow allocation")
        service_minimum=ensure_floor(service_minimum)
        log["service_minimum"]=service_minimum
    minimums={}
    if entrant_target:
        if not before or change_ceiling is None or not doc.get("incident") or carry_mandatory:
            raise Invalid("Additional entrant target requires a frozen incident and edit ceiling")
        if set(entrant_target)&set(before["assignments"]):
            raise Invalid("Incumbents cannot be marked as new demand")
        log["entrant_target"]=len(set(entrant_target))
    if carry_mandatory:
        if (not before or mode not in ("balanced","coverage","physical","flow","fair_flow") or not retain or not match_before or
                change_ceiling is not None or affected or fixed or locked_people or readiness or not partial
                or doc.get("history") or doc.get("incident") or
                tuple(weights) not in ((1,1),(2,1),(1,2))):
            raise Invalid("Per-request retention requires an unchanged, audited normal baseline and joint model")
        from .retention import inspect
        proof,incumbents,minimums=inspect(doc,before)
        if set(preserve)-incumbents:
            raise Invalid("Additional protections not verified in baseline")
        preserve=incumbents
        log.update(continuation=proof,retain_incumbents=True,package_matching=True)
        elapsed=monotonic()-start
        if elapsed<=seconds:
            log.update(plan=before,candidate_s=elapsed,status="FEASIBLE",initial_witness=True)
            if proof["zero_edit_optimum"]:
                log.update(status="OPTIMAL",scope="restricted",complete_search=True,runtime_s=monotonic()-start,
                           proof_type="seats_and_zero_edits")
                return log
    if change_ceiling is not None:
        if before is None or type(change_ceiling) is not int or change_ceiling<0 or mode not in ("coverage","physical","flow","fair_flow","balanced"):
            raise Invalid("An incident with a verified starting timetable and integer edit limit is required")
        log.update(change_ceiling=change_ceiling)
    if retain:
        log["retain_incumbents"]=True
    if match_before:
        if before is None or mode not in ("coverage","physical","flow","fair_flow","balanced"):
            raise Invalid("Matching requires a previous allocation and a joint mode")
        log["package_matching"]=True
    if readiness:
        if before is not None or mode!="balanced" or affected or expand or doc.get("history"):
            raise Invalid("Readiness requires a new balanced schedule without frozen incident history")
        log["readiness"]=True
    if tuple(weights) not in ((1,1),(2,1),(1,2)):
        raise Invalid("Unregistered or nonpositive comfort weights")
    if mode=="decomposed":
        supply=solve(doc,mode="supply",seconds=seconds*0.35,seed=seed,workers=workers,
                     memory_mib=memory_mib,fixed=fixed)
        if not supply.get("plan"):
            return {**log,"status":"NO_SUPPLY","supply":supply,"runtime_s":monotonic()-start}
        fixed={s["id"]:supply["plan"]["open"].get(s["id"]) for s in doc["sections"]}
        log["supply_stages"]=supply["stages"]
    if mode=="published":
        if "published" not in doc:
            raise Invalid("Missing reference timetable")
        fixed={s["id"]:doc["published"].get(s["id"]) for s in doc["sections"]}
    try:
        inst=Instance(doc,before=before,fixed=fixed,locked_people=locked_people,deadline=deadline)
        if entrant_target:
            if set(entrant_target)!=set(inst.people)-set(before["assignments"]):
                raise Invalid("Additional entrant target must cover every newcomer")
            inst.new_entries=set(entrant_target)
        if carry_mandatory:
            inst.mandatory_minimum=minimums
            inst.mandatory_upper=proof["mandatory_upper"]
        inst.match_before=match_before
        inst.readiness=readiness
        inst.offers=[]
        if ((set(preserve)|set(affected)|set(locked_people))-inst.people.keys() or
                set(fixed or {})-inst.sections.keys() or locked_people and not before):
            raise Invalid("Unknown or invalid repair scope")
        model=cp_model.CpModel()
        opened={key:model.new_bool_var("placed") for key in inst.placements}
        log["excluded_options"]=dict(inst.excluded)
        stages,grouped,num=_compile(inst,model,opened,balanced=mode=="balanced",weights=weights,
                                    preserve=set(preserve),expand=expand,staff_only=mode=="supply",
                                    max_routes=max_routes,affected=set(affected),partial=partial,
                                    change_ceiling=change_ceiling,retain=retain,physical=mode=="physical",
                                    flow=mode in ("flow","fair_flow"),fair=mode=="fair_flow",service_minimum=service_minimum)
        log.update(groups=len(grouped),routes=num,options=len(opened),build_s=monotonic()-start)
        if mode in ("flow","fair_flow"):
            if mode=="fair_flow":
                log["ratio_scale"]=getattr(inst,"ratio_scale",None)
            log.update(flow_arcs=inst.diagram.arcs,flow_nodes=sum(g.nodes for _,g in grouped),
                       max_flow_width=max((g.width for _,g in grouped),default=0))
            if num>=1<<53:
                # Preserve the exact count as text instead of rounding it in a browser.
                log.update(routes=None,represented_paths=str(num) if num.bit_length()<=13000 else None,
                           path_count_bits=num.bit_length())
        if mode=="physical":
            log.update(placement_pairs=len(inst.physical.pairs),pair_constraints=inst.physical.constraints)
        for label,objective in stages:
            inst.check_time()
            if type(objective) is int and log["plan"] is not None:
                continue
            model.minimize(objective)
            engine=cp_model.CpSolver()
            margin=min(.18,seconds*.02) if retain else 0
            engine.parameters.max_time_in_seconds=max(.001,deadline-monotonic()-margin)
            engine.parameters.num_search_workers=workers
            engine.parameters.random_seed=seed
            engine.parameters.max_memory_in_mb=memory_mib
            monitor=_Incumbents(inst,opened,grouped,log,start,deadline) if retain else None
            status=engine.solve(model,monitor) if monitor is not None else engine.solve(model)
            label_status=engine.status_name(status)
            phase=dict(name=label,status=label_status,seconds=engine.wall_time,
                       branches=engine.num_branches,conflicts=engine.num_conflicts)
            if monitor is not None:
                phase.update(saved=monitor.count)
            log["stages"].append(phase)
            if status==cp_model.MODEL_INVALID:
                raise Invalid(model.validate() or engine.response_stats())
            if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
                if log["plan"] is not None:
                    log["status"]="FEASIBLE"
                else:
                    log["status"]=label_status
                break
            phase.update(value=engine.value(objective),bound=engine.best_objective_bound)
            plan=_decode(inst,engine,opened,grouped)
            extra=_prospects(inst,engine)
            elapsed=monotonic()-start
            if elapsed>seconds:
                raise TimeoutError("decode exceeded budget")
            log.update(plan=plan,candidate_s=elapsed,status="FEASIBLE",**extra)
            if status!=cp_model.OPTIMAL:
                break
            model.add(objective==phase["value"])
            model.clear_hints()
            for v in opened.values():
                model.add_hint(v,engine.value(v))
            for _,paths in grouped:
                for v,_ in paths:
                    model.add_hint(v,engine.value(v))
            for u,v,r in inst.offers:
                model.add_hint(v,engine.value(v))
        else:
            log.update(status="OPTIMAL",complete_search=True)
    except TimeoutError as exc:
        log.update(status="FEASIBLE" if log["plan"] is not None else "UNKNOWN",limit_reason=str(exc))
    if carry_mandatory and log["plan"]:
        if any(len(log["plan"]["assignments"][uid].get(key,()))<v
               for uid,items in minimums.items() for key,v in items.items()):
            raise Invalid("Mandatory request units were lost during continuation")
        log["unchanged_witness"]=log["plan"]==before
    log["runtime_s"]=monotonic()-start
    restricted=(mode in ("decomposed","published","supply") or fixed or locked_people or preserve or
                not partial or carry_mandatory or service_minimum is not None)
    log["scope"]="restricted" if restricted else "joint"
    return log
