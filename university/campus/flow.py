"""Integer flows over per-cohort acyclic decision diagrams.

A layer either takes one compatible, fully linked course package or skips
that course. Keeping only information observable by later layers avoids
materializing the Cartesian product of entire student timetables.
"""
from __future__ import annotations

from collections import defaultdict,deque
from dataclasses import dataclass,field

from .choices import intersect


@dataclass(frozen=True,slots=True)
class State:
    count: int=0
    credits: int=0
    blocked: int=0
    seen: frozenset=frozenset()
    enrolled: bool=False
    complete: bool=True
    different: bool=False
    atomic: int=0
    locks: frozenset=frozenset()


@dataclass(slots=True)
class Course:
    name: str
    items: tuple
    sections: frozenset
    tokens: int
    conflicts: int
    credits: int
    choice: dict


@dataclass(slots=True)
class Network:
    """Keep arc data for decomposing integral solutions and providing CP-SAT hints."""
    layers: list=field(default_factory=list)
    complete: list=field(default_factory=list)
    required: list=field(default_factory=list)
    preferred: list=field(default_factory=list)
    changes: list=field(default_factory=list)
    paths: int=0
    nodes: int=1
    width: int=1

    def __iter__(self):
        for layer in self.layers:
            for v,*_ in layer:
                yield v,None

    def decode(self,solver,people):
        # All persons in a graph have identical requests, locks, prior
        # allocation, claims and permissions. Any integral path decomposition
        # is therefore valid. Seats are consumed on arcs, not at the sink.
        # Split integer lots only at a real fork. Every roster ID is
        # recovered, with the same allocation object shared inside one lot.
        current={0:deque([(len(people),None)])}
        for layer in self.layers:
            after=defaultdict(deque)
            for v,i,j,rid,selection in layer:
                n=solver.value(v)
                if not n:
                    continue
                queue=current[i]
                while n:
                    available,history=queue.popleft()
                    passing=min(n,available)
                    if passing<available:
                        queue.appendleft((available-passing,history))
                    if selection:
                        history=(history,rid,selection)
                    after[j].append((passing,history))
                    n-=passing
            if any(current.values()):
                raise RuntimeError("Flow decomposition left unassigned paths")
            current=after
        result={}
        start=0
        for n,history in current.get(0,()):
            order=[]
            while history:
                history,rid,selection=history
                order.append((rid,selection))
            allocation={}
            for rid,selection in reversed(order):
                allocation.setdefault(rid,[]).append(dict(
                    course=selection["course"],sections=list(selection["sections"])))
            for uid in people[start:start+n]:
                result[uid]=allocation
            start+=n
        if start!=len(people) or len(result)!=start or set(current)-{0}:
            raise RuntimeError("Flow decomposition lost a roster member")
        return result


def _atomic(reqs,person):
    """Connected all-or-none blocks can share one decision, forgotten at their last request."""
    owner={r["id"]:i for i,r in enumerate(reqs)}
    blocks=[]
    for rule in person.get("atomic_requests",[]):
        indices={owner[k] for k in rule["requests"]}
        survivors=[]
        for group in blocks:
            if indices.isdisjoint(group):
                survivors.append(group)
            else:
                indices.update(group)
        blocks=survivors+[indices]
    result={}
    for j,block in enumerate(blocks):
        for i in block:
            result[i]=(1<<j,i==min(block),i==max(block))
    return result


def _lifetimes(inst,steps):
    """Check each implication at its last relevant course, then release its history."""
    last={}
    repeated=set()
    for k,(_,_,name,_) in enumerate(steps):
        cid=inst.alias[name]
        if cid in last:
            repeated.add(cid)
        last[cid]=k
    closing=defaultdict(list)
    keep={cid:last[cid] for cid in repeated}
    for cid in last:
        c=inst.courses[cid]
        linked=set(c.get("corequisites",()))|set(c.get("excludes",()))
        for group in c.get("corequisite_groups",()):
            linked.update(group["courses"])
        if linked:
            members={cid}|{inst.alias.get(v,v) for v in linked}
            # An unrequested co-requisite stays absent. An unrequested
            # exclusion cannot be triggered through these layers.
            members.intersection_update(last)
            end=max(last[k] for k in members)
            closing[end].append(cid)
            for key in members:
                keep[key]=max(end,keep.get(key,-1))
    release=defaultdict(set)
    for cid,step in keep.items():
        release[step].add(cid)
    return keep,closing,release


def _legal(inst,taken,due):
    for cid in due:
        if cid not in taken:
            continue
        course=inst.courses[cid]
        if any(inst.alias[k] not in taken for k in course.get("corequisites",())):
            return False
        if any(inst.alias.get(k,k) in taken for k in course.get("excludes",())):
            return False
        for required in course.get("corequisite_groups",()):
            if sum(inst.alias[k] in taken for k in required["courses"])<required.get("count",1):
                return False
    return True


class Compiler:
    def __init__(self,inst,model,permits,usage,budget):
        self.inst=inst
        self.model=model
        self.permits=permits
        self.usage=usage
        self.budget=budget
        self.arcs=0
        self.conflicts={}

    def menu(self,person,reqs):
        """Index dated meeting signatures, independent of room capacity or enrollment."""
        inst=self.inst
        tokens={}
        menu={}
        generated=0
        for request in reqs:
            for name in request["courses"]:
                if name in menu:
                    continue
                menu[name]=[]
                for parts in inst.bundles(person,name):
                    inst.check_time()
                    generated+=1
                    if generated>self.budget:
                        raise TimeoutError("course package budget exhausted; no infeasibility proof")
                    token=0
                    for x in parts:
                        times=tuple(e[:4] for e in x.events)
                        if times:
                            token|=1<<tokens.setdefault(times,len(tokens))
                    choice={"course":name,"sections":[x.sec for x in parts]}
                    menu[name].append(Course(inst.alias[name],parts,frozenset(choice["sections"]),
                                             token,0,inst.bundle_credits(parts),choice))
        # Precompute conflicts once per pair of time signatures in this group.
        # Across groups only the shared date/clock predicates are cached.
        patterns=list(tokens)
        clashes=[0]*len(patterns)
        for i,left in enumerate(patterns):
            inst.check_time()
            for j in range(i+1):
                if j%256==0:
                    inst.check_time()
                right=patterns[j]
                key=(left,right) if left<=right else (right,left)
                if key not in self.conflicts:
                    conflict=intersect(left,right,inst.travel)
                    if len(self.conflicts)<100000:
                        self.conflicts[key]=conflict
                else:
                    conflict=self.conflicts[key]
                if conflict:
                    clashes[i]|=1<<j
                    clashes[j]|=1<<i
        for group in menu.values():
            for bundle in group:
                mask=bundle.tokens
                while mask:
                    selected=mask&-mask
                    bundle.conflicts|=clashes[selected.bit_length()-1]
                    mask^=selected
        return menu

    def compile(self,members,*,must_complete=False,partial=True):
        inst=self.inst
        model=self.model
        uid=members[0]
        size=len(members)
        p=inst.people[uid]
        reqs=p.get("requests",[])
        prior=inst.before["assignments"].get(uid) if inst.before else None
        hard=must_complete or p.get("protected",False)
        frozen=uid in inst.locked_people
        locks=frozenset(p.get("locked_sections",()))
        graph=Network()
        if not reqs or p.get("incomplete"):
            if hard or locks or (frozen and prior):
                model.add_bool_or([])
            else:
                graph.paths=1
                if prior:
                    graph.changes.append(size)
            return graph
        atomic=_atomic(reqs,p)
        menu=self.menu(p,reqs)
        # Keep only conflict bits that can forbid an option later in the sequence.
        steps=[]
        future=0
        for i in reversed(range(len(reqs))):
            r=reqs[i]
            for j in reversed(range(len(r["courses"]))):
                name=r["courses"][j]
                steps.append((i,j,name,future))
                for q in menu[name]:
                    future|=q.tokens
        steps.reverse()
        watched,closing,release=_lifetimes(inst,steps)
        foreign=bool(prior and set(prior)-{r["id"] for r in reqs})
        origin=State(locks=locks,different=foreign or (frozen and prior is None))
        # State -> (node id, incoming edge variables, number of represented paths).
        active={origin:[0,[size],1]}
        for step,(i,j,name,future) in enumerate(steps):
            r=reqs[i]
            rid=r["id"]
            expected=prior.get(rid,[]) if prior is not None else ()
            need=r.get("count",1)
            minimum=need if hard else inst.mandatory_minimum.get(uid,{}).get(rid,0)
            primary=name in r.get("primary",r["courses"][:need])
            remaining=len(r["courses"])-j-1
            final=step+1==len(steps)
            rule=atomic.get(i)
            due=closing.get(step)
            forget=release.get(step)
            alternatives=(*menu[name],None)
            layer=[]
            following={}
            # One aggregate seat demand for each distinct physical placement in this layer.
            demand=defaultdict(list)
            for state,(node,incoming,multiplicity) in active.items():
                inst.check_time()
                outgoing=[]
                take=state.count<need
                for index,option in enumerate(alternatives if take else (None,)):
                    if index and index%128==0:
                        inst.check_time()
                    picked=option is not None
                    count=state.count+int(picked)
                    if count+remaining<minimum:
                        continue
                    credit=state.credits+(option.credits if picked else 0)
                    if credit>p["max_credits"]:
                        continue
                    seen=state.seen
                    denied=state.blocked
                    left=state.locks
                    changed=state.different
                    if picked:
                        if option.tokens&denied or option.name in seen:
                            continue
                        if option.name in watched:
                            seen=seen|{option.name}
                        denied|=option.conflicts
                        left=left-option.sections
                        if (prior is not None and
                                (state.count>=len(expected) or expected[state.count]!=option.choice)):
                            changed=True
                    enrolled=state.enrolled or picked
                    complete=state.complete
                    blocks=state.atomic
                    if not remaining:
                        full=count==need
                        if rule:
                            bit,first,last=rule
                            if count not in (0,need) or not first and bool(blocks&bit)!=full:
                                continue
                            if last:
                                blocks&=~bit
                            elif full:
                                blocks|=bit
                        if prior is not None and (len(expected)!=count or not count and rid in prior):
                            changed=True
                        complete=complete and full
                        count=0
                    if frozen and changed:
                        continue
                    if due and not _legal(inst,seen,due):
                        continue
                    if forget:
                        seen=seen-forget
                    success=False
                    if final:
                        success=complete and credit>=p["min_credits"]
                        if left or (not success and (hard or (enrolled and not partial))):
                            continue
                        graph.paths+=multiplicity
                        next_node=0
                    else:
                        target=State(count,credit,denied&future,seen,enrolled,complete,changed,blocks,left)
                        if target not in following:
                            following[target]=[len(following),[],0]
                        next_node=following[target][0]
                    self.arcs+=1
                    if self.arcs>self.budget:
                        raise TimeoutError("flow arc budget exhausted; no infeasibility proof")
                    v=model.new_int_var(0,size,"flow")
                    outgoing.append(v)
                    layer.append((v,node,next_node,rid,option.choice if picked else None))
                    if picked:
                        for x in option.items:
                            demand[x.key].append(v)
                        if r.get("mandatory",True):
                            graph.required.append(v)
                        if primary:
                            graph.preferred.append(v)
                    if final:
                        if success:
                            graph.complete.append(v)
                        if changed:
                            graph.changes.append(v)
                    else:
                        following[target][1].append(v)
                        following[target][2]+=multiplicity
                model.add(sum(outgoing)==sum(incoming))
            for key,variables in demand.items():
                total=sum(variables)
                model.add(total<=size*self.permits[key])
                self.usage[key[0]].append((p.get("tags",[]),total))
            graph.layers.append(layer)
            graph.nodes+=len(following)
            graph.width=max(graph.width,len(following))
            active=following
        return graph
