"""Finite room continuity. No person-level service or real room grant is inferred."""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from time import monotonic

from ortools.sat.python import cp_model

from .fixed_rooms import bits, inventory
from .loss_bounds import constraints, certificate, replay, engine, selection


def withdrawal(rooms,prior):
    legal={r["room_id"] for r in rooms}
    affected={i for i,v in enumerate(prior) if v is not None and v not in legal}
    safe={i for i,v in enumerate(prior) if v is not None and v in legal}
    return [v if i in safe else None for i,v in enumerate(prior)],affected,safe


def local_options(graph,rooms,withdrawn,affected):
    occupied=defaultdict(int)
    for i,key in enumerate(withdrawn):
        if key is not None:
            occupied[key]|=1<<i
    return {i:[r["room_id"] for r in rooms if graph.items[i].seats<=r["capacity"]
              and not graph.adjacent[i]&occupied[r["room_id"]]] for i in sorted(affected)}


def local(graph,rooms,withdrawn,affected):
    """Only an affected period can be placed. Keep every unrelated assignment fixed."""
    start=monotonic()
    options=local_options(graph,rooms,withdrawn,affected)
    options_n={i:len(opts) for i,opts in options.items()}
    log=dict(no_option=sum(x==0 for x in options_n.values()),options=sum(options_n.values()))
    if not log["options"]:
        return list(withdrawn),dict(log,status="NO_ELIGIBLE_SLOT",elapsed_s=monotonic()-start)
    # A directly checkable greedy solution is retained if CP times out.
    answer=list(withdrawn)
    used=defaultdict(int)
    for i in sorted(options,key=lambda i:(len(options[i]),-graph.weight[i],i)):
        for key in options[i]:
            if not used[key]&graph.adjacent[i]:
                answer[i]=key
                used[key]|=1<<i
                break
    if all(answer[i] is not None or not options[i] for i in options):
        return answer,dict(log,status="ALL_WITH_OPTIONS",elapsed_s=monotonic()-start)
    m=cp_model.CpModel()
    offer={i:{r:m.new_bool_var("recovered") for r in choices} for i,choices in options.items()}
    for i,variables in offer.items():
        m.add_at_most_one(list(variables.values()))
        for key,x in variables.items():
            m.add_hint(x,int(key==answer[i]))
    for clique in graph.cliques:
        terms=defaultdict(list)
        for i in clique:
            for key,v in offer.get(i,{}).items():
                terms[key].append(v)
        for variables in terms.values():
            if len(variables)>1:
                m.add_at_most_one(variables)
    large=1+sum(graph.weight[i] for i in affected)
    m.maximize(sum((large+graph.weight[i])*x for i,d in offer.items() for x in d.values()))
    solver,run=engine(m,start)
    if solver:
        candidate=list(withdrawn)
        for i,variables in offer.items():
            for key,v in variables.items():
                if solver.value(v):
                    candidate[i]=key
        answer=min((answer,candidate),key=lambda p:cost(graph,p,withdrawn,affected,set()))
    return answer,dict(log,**run)


def cost(graph,plan,prior,affected,safe):
    return (plan.count(None),sum(plan[i] is None for i in affected),
            sum(plan[i] is not None and plan[i]!=prior[i] for i in safe),
            sum(graph.weight[i] for i,v in enumerate(plan) if v is None))


class Palette:
    """Use the dated conflict masks to place and, where necessary, displace periods."""
    def __init__(self,graph,rooms,prior):
        self.graph=graph
        self.names=[r["room_id"] for r in rooms]
        rank={name:i for i,name in enumerate(self.names)}
        self.preferred=[rank.get(item,-1) for item in prior]
        limits=[r["capacity"] for r in rooms]
        self.start=[bisect_left(limits,x.seats) for x in graph.items]
        self.n=len(limits)
        self.eligible=[(1<<self.n)-(1<<k) for k in self.start]

    def domains(self,losses):
        """Reserve upper bands already saturated by larger simultaneous events."""
        possible=list(self.eligible)
        for clique in self.graph.cliques:
            active=sorted((i for i in clique if i not in losses),key=self.start.__getitem__,reverse=True)
            restriction=(1<<self.n)-1
            for pos,i in enumerate(active,1):
                possible[i]&=restriction
                if self.n-self.start[i]<pos:
                    raise ValueError("Selection violates a necessary capacity bound")
                if self.n-self.start[i]==pos:
                    restriction=(1<<self.start[i])-1
        return possible

    def try_plan(self,losses,order,domains,prefer=False):
        colors=[-1]*len(domains)
        masks=[0]*self.n
        for i in order:
            if i not in losses:
                neighbors=self.graph.adjacent[i]
                old=self.preferred[i]
                if prefer and old>=0 and (1<<old)&domains[i] and not neighbors&masks[old]:
                    v=old
                else:
                    v=next((j for j in bits(domains[i]) if not neighbors&masks[j]),-1)
                if v>=0:
                    colors[i]=v
                    masks[v]|=1<<i
        return colors

    def improve(self,colors,domains,order,depth,budget):
        """Augment by short recoloring chains, with full undo on an unsuccessful attempt."""
        masks=[0]*self.n
        for i,c in enumerate(colors):
            if c>=0:
                masks[c]|=1<<i
        trail=[]
        remaining=budget

        def move(i,j):
            before=colors[i]
            if before>=0:
                masks[before]^=1<<i
            colors[i]=j
            if j>=0:
                masks[j]|=1<<i
            trail.append((i,before))

        def revert(start):
            while len(trail)>start:
                i,before=trail.pop()
                if colors[i]>=0:
                    masks[colors[i]]^=1<<i
                if before>=0:
                    masks[before]|=1<<i
                colors[i]=before

        def insert(i,left,locked):
            nonlocal remaining
            remaining-=1
            if remaining<0:
                return False
            swaps=[]
            old=self.preferred[i]
            domain=domains[i]
            neighbors=self.graph.adjacent[i]
            if old>=0 and domain&(1<<old) and not masks[old]&neighbors:
                move(i,old)
                return True
            for j in bits(domain):
                block=masks[j]&neighbors
                if not block:
                    move(i,j)
                    return True
                if left and not block&locked and block.bit_count()<=2:
                    swaps.append((block.bit_count(),j!=old,j,block))
            for _,_,j,block in sorted(swaps):
                if remaining<=0:
                    break
                start=len(trail)
                for k in bits(block):
                    move(k,-1)
                move(i,j)
                if all(insert(k,left-1,locked|(1<<i)) for k in bits(block)):
                    return True
                revert(start)
            return False

        for i in order:
            if colors[i]<0 and remaining>0:
                insert(i,depth,0)
                trail.clear()

    def resolve(self,losses,safe,affected):
        possible=self.domains(losses)
        graph=self.graph
        chosen=sorted((i for i in range(len(possible)) if i not in losses),
                      key=lambda i:(possible[i].bit_count(),-graph.adjacent[i].bit_count(),i))
        orders=[chosen,graph.orders["size"],graph.orders["fewest_options"],graph.orders["conflicts"]]
        best=None
        best_score=None
        for j,order in enumerate(orders):
            colors=self.try_plan(losses,order,possible,prefer=j==0 and bool(safe))
            unassigned=sorted((i for i in chosen if colors[i]<0),
                              key=lambda i:(i not in safe,i not in affected,possible[i].bit_count(),i))
            if unassigned:
                self.improve(colors,possible,unassigned,4,5500)
            plan=[self.names[c] if c>=0 else None for c in colors]
            metric=(sum(plan[i] is None for i in safe),plan.count(None),
                    sum(plan[i] is None for i in affected),
                    sum(colors[i]!=self.preferred[i] for i in safe))
            if best is None or metric<best_score:
                best,best_score=plan,metric
            if plan.count(None)==len(losses):
                break
        return best

    def extend(self,base,affected,depth=3):
        indices={key:j for j,key in enumerate(self.names)}
        colors=[indices.get(key,-1) for key in base]
        order=sorted((i for i,v in enumerate(colors) if v<0),
                     key=lambda i:(i not in affected,-self.graph.weight[i],i))
        self.improve(colors,self.eligible,order,depth,14000)
        return [self.names[c] if c>=0 else None for c in colors]

def rebuild(graph,groups,actual,rooms,old,initial=None):
    ordered=inventory(rooms)
    cuts=constraints(graph,groups,ordered)
    proof,lp=certificate(cuts,len(graph.items))
    certified=replay(actual,rooms,proof)
    lower=certified["lower"]
    log=dict(necessary=len(cuts),lp=lp,integer={},selection={})
    variants={"previous":old}
    prior=initial if initial is not None else [None]*len(graph.items)
    withdrawn,affected,safe=withdrawal(ordered,prior)
    palette=Palette(graph,ordered,prior)
    result={}
    if initial is not None:
        restricted,local_log=local(graph,ordered,withdrawn,affected)
        log["local"]=local_log
        result["withdrawn"]=withdrawn
        result["local"]=restricted
        variants["local"]=restricted
    def score(plan):
        return cost(graph,plan,prior,affected,safe)

    def pick(protect):
        valid={k:v for k,v in variants.items() if not protect or all(v[i] is not None for i in safe)}
        best=min(valid,key=lambda k:score(valid[k]))
        return best,valid[best]

    def introduce(key,losses):
        if losses is not None:
            if len(losses)<lower:
                raise ValueError("Relaxed assignment violates certified lower bound")
            variants[key]=palette.resolve(losses,safe,affected)

    def relax(key,protect,tie):
        hint=pick(protect)[1]
        losses,step=selection(graph,cuts,lower,fixed=safe if protect else (),
                              affected=affected,hint=hint,variant=tie)
        log["integer"][key]=step
        introduce(key,losses)

    if initial is not None:
        # Start from the local recovery and open only previously blocked periods.
        variants["retain_repair"]=palette.extend(restricted,affected)
        if score(pick(True)[1])[0]>lower:
            relax("protected",True,"scarcity")
    relax("scarcity",False,"scarcity")
    if score(pick(False)[1])[0]>lower:
        relax("minutes",False,"minutes")
    if score(pick(False)[1])[0]>lower:
        relax("size",False,"size")
    for protect,key in ((True,"protected"),(False,"global")):
        if protect and initial is None:
            continue
        name,choice=pick(protect)
        if choice.count(None)>lower:
            variants["chain_"+key]=palette.extend(choice,affected)
            name,choice=pick(protect)
        result[key]=choice
        log["selection"][key]=name
    log["costs"]={k:list(score(v)) for k,v in variants.items()}
    if any(x.count(None)<lower for x in variants.values()):
        raise ValueError("Candidate below certificate")
    return dict(plans=result,dual=proof),log
