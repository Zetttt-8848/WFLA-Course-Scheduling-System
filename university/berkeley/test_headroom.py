"""Small, exhaustive min-cost oracle and falsification tests for the released experiment."""
from collections import Counter
from copy import deepcopy
from itertools import product
from random import Random

import pytest

from .headroom_model import two_pass,restrict
from .headroom_check import witness,charge,certify
from .headroom_run import CFG,ARCHIVE,verify,read
from .cancel_audit import Replay


def test_all_recovery_costs_match_small_exhaustive_oracle():
    r=Random(CFG["seed"])
    for _ in range(70):
        cs=["a","b","c"]
        links={i:[k for k in cs if r.randrange(3)] for i in range(r.randrange(7))}
        lo={k:r.randrange(3) for k in cs}
        hi={k:lo[k]+r.randrange(3) for k in cs}
        best={}
        for vector in product(*([None]+x for x in links.values())):
            counts=Counter(x for x in vector if x is not None)
            if any(counts[k]>hi[k] for k in cs):
                continue
            n=sum(counts.values())
            cost=sum(max(0,counts[k]-lo[k]) for k in cs)
            best[n]=min(best.get(n,n),cost)
        proposal=two_pass(links,lo,hi)
        for mode,cap in (("base",lo),("expanded",hi)):
            witness(links,cap,proposal[mode],proposal[mode+"_cut"])
        assert len(proposal["base"])==max(n for n,v in best.items() if v==0)
        assert len(proposal["expanded"])==max(best)
        for goal in range(len(links)+1):
            pairs=restrict(proposal,lo,goal)
            _,seats=witness(links,hi,pairs)
            assert len(pairs)>=min(goal,max(best))
            assert sum(charge(seats,lo).values())==best[min(goal,max(best))]


def test_verifier_rejects_exaggerated_cuts_and_duplicated_people():
    links={0:["a"],1:["a"]}
    with pytest.raises(ValueError,match="certificate"):
        witness(links,{"a":1},[[0,"a"]],[])
    with pytest.raises(ValueError,match="set of affected"):
        witness(links,{"a":1},[[0,"a"]],[0,0])
    with pytest.raises(ValueError,match="Duplicate"):
        witness(links,{"a":5},[[0,"a"],[0,"a"]])
    with pytest.raises(ValueError,match="Too many"):
        witness(links,{"a":1},[[0,"a"],[1,"a"]])
    with pytest.raises(ValueError,match="expanded"):
        two_pass(links,{"a":2},{"a":1})


def test_published_census_and_changed_witness():
    cases=list(verify(read(ARCHIVE),full=False))
    records=[x[2] for _,_,_,p,_ in cases for x in p["runs"]]
    exposed=[v for v in records if v[0]]
    assert len(cases)==18 and len(records)==3114 and len(exposed)==2872
    assert sum(100*v[1]>=95*v[0] for v in exposed)==628
    assert sum(v[3][2] for v in exposed)==2320
    assert sum(v[4][2] for v in exposed)==2302
    assert all(v[j][2:4]==[None,None] for v in records if not v[0] for j in (3,4))
    case,base,_,panel,_=cases[0]
    audit=Replay(case,base)
    ccn,solution,*_=next(x for x in panel["runs"] if x[2][3][3])
    result=certify(audit,ccn,solution,CFG["targets"])
    assert result["scores"]["95"]["minimum_added"]>0
    for key in ("base","expanded","95","100"):
        corrupt=deepcopy(solution)
        corrupt[key].append([solution["95"][0][0],ccn])
        with pytest.raises(ValueError,match="ineligible"):
            certify(audit,ccn,corrupt,CFG["targets"])
    corrupt=deepcopy(solution)
    corrupt["95"].pop()
    with pytest.raises(ValueError,match="Target"):
        certify(audit,ccn,corrupt,CFG["targets"])
