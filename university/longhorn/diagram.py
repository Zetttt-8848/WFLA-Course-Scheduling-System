"""A layered decision diagram for one of each requirement and arbitrary pairwise exclusions.

The graph stores exact integer multiplicities. A prefix is equivalent to another if
it leaves identical candidate masks on every remaining layer. Downstream resources
and loads are deliberately not added to the state for the route counter.
"""
from __future__ import annotations

from collections import defaultdict,Counter
from math import prod


def bits(x):
    while x:
        b=x & -x
        yield b.bit_length()-1
        x-=b


class Diagram:
    def __init__(self, domains, allowed):
        self.domains=tuple(tuple(x) for x in domains)
        flat=[x for slot in self.domains for x in slot]
        if not self.domains or len(flat)!=len(set(flat)):
            raise ValueError("Use distinct registration keys and at least one requirement")
        self.allowed=allowed
        self.factor=prod(map(len,self.domains))
        self.suffix={}
        self.arcs={}
        self.root=tuple((1<<len(slot))-1 for slot in self.domains)
        self.total=self._reduce(self.root)

    def _reduce(self, state):
        if not state:
            return 1
        if 0 in state:
            return 0
        if state in self.suffix:
            return self.suffix[state]
        depth=len(self.domains)-len(state)
        if len(state)==1:
            self.suffix[state]=state[0].bit_count()
            return self.suffix[state]
        edges=defaultdict(list)
        total=0
        for i in bits(state[0]):
            key=self.domains[depth][i]
            child=tuple(mask & allowed for mask,allowed in zip(state[1:],self.allowed[key],strict=True))
            paths=self._reduce(child)
            if paths:
                edges[child].append(key)
                total+=paths
        self.arcs[state]=dict(edges)
        self.suffix[state]=total
        return total

    def marginals(self):
        """Forward prefix count times backward suffix count for each registration."""
        use={x:0 for slot in self.domains for x in slot}
        if not self.total:
            return use
        layer=Counter({self.root:1})
        for slot in self.domains[:-1]:
            future=Counter()
            for state,n in layer.items():
                for child,keys in self.arcs[state].items():
                    n_paths=n*self.suffix[child]
                    future[child]+=n*len(keys)
                    for label in keys:
                        use[label]+=n_paths
            if sum(use[k] for k in slot)!=self.total:
                raise ValueError("Mismatched marginal count")
            layer=future
        last=self.domains[-1]
        for (mask,),n in layer.items():
            for i in bits(mask):
                use[last[i]]+=n
        if sum(use[k] for k in last)!=self.total:
            raise ValueError("Mismatched final requirement")
        return use

    def route(self, rank):
        """Retrieve a complete route by zero-based ordinal without enumerating earlier routes."""
        if type(rank) is not int or not 0<=rank<self.total:
            raise ValueError("Invalid ordinal")
        path=[]
        state=self.root
        while len(state)>1:
            for child,labels in self.arcs[state].items():
                weight=self.suffix[child]
                if rank<len(labels)*weight:
                    i,rank=divmod(rank,weight)
                    path.append(labels[i])
                    state=child
                    break
                rank-=len(labels)*weight
            else:
                raise ValueError("Broken decision diagram")
        path.append(self.domains[-1][list(bits(state[0]))[rank]])
        return tuple(path)

    def report(self):
        # Every state is reached by construction. A positive arc extends to a
        # complete route. Avoid recomputing millions of last-layer marginals.
        supported={key for edges in self.arcs.values() for keys in edges.values() for key in keys}
        final=0
        for state in self.suffix:
            if len(state)==1:
                final|=state[0]
        return dict(raw=self.factor,complete=self.total,nonterminal_states=len(self.suffix),
               grouped_arcs=sum(map(len,self.arcs.values())),
               no_support=sum(map(len,self.domains))-len(supported)-final.bit_count())


def compile_graph(domains, compatible):
    masks={}
    for i,slot in enumerate(domains):
        for x in slot:
            masks[x]=tuple(sum(1<<j for j,y in enumerate(follow) if compatible(x,y))
                           for follow in domains[i+1:])
    return Diagram(domains,masks)


def independent_totals(domains, allowed):
    """Meet in the middle. Independently combine all feasible prefixes with the final two layers.

    Each front choice carries the set of compatible back choices. Equal profiles are
    counted with multiplicity. No diagram states, traversal or admission masks are used.
    """
    if len(domains)<2:
        raise ValueError("At least two layers")
    front=domains[:-2]
    left,right=domains[-2:]
    caps={a:sum(1<<i for i,b in enumerate(right) if allowed(a,b)) for a in left}
    leftset={x:frozenset(l for l in left if allowed(x,l)) for layer in front for x in layer}
    rightset={x:sum(1<<i for i,b in enumerate(right) if allowed(x,b)) for layer in front for x in layer}
    compatible={x:frozenset(y for group in front[:i] for y in group if allowed(y,x))
                for i,layer in enumerate(front) for x in layer}
    aggregate=Counter()

    def visit(group,chosen,a,b):
        if group==len(front):
            aggregate[a,b]+=1
            return
        for x in front[group]:
            if chosen<=compatible[x]:
                new=b & rightset[x]
                if new:
                    keep=a & leftset[x]
                    if keep:
                        visit(group+1,chosen|{x},keep,new)

    visit(0,frozenset(),frozenset(left),(1<<len(right))-1)
    return sum(n*sum((caps[x]&mask).bit_count() for x in choices)
               for (choices,mask),n in aggregate.items())
