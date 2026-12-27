"""An archive view must never replace, sign or modify the user's local solution."""
from .test_web import desk, sample


def test_economics_twelve_independently_replayed_choices_keep_the_active_desk(desk):
    c,headers,post,_=desk
    post("demo",sample("joint"))
    before=c.get("/api/state",headers=headers).json
    res=c.get("/api/economics",headers=headers)
    assert res.status_code==200 and "no-store" in res.headers["Cache-Control"]
    d=res.json
    assert d["evidence_type"]=="public_simulation" and d["real_full"] is None
    assert len(d["contexts"])==18 and len(d["choices"])==173
    assert (d["N"],d["K"],d["ccn"],d["target"],d["affected"])==(5128,4917,"21857",95,30)
    assert d["required"]==29 and d["target_cost"]==29
    strategies={x["mode"]:x for x in d["strategies"]}
    assert list(strategies)==["withdrawn","local","global","approval","same_limits","same_budget",
                              "two","nine","protect_days","eight","eight_one_day","eight_14_days"]
    for mode,row in strategies.items():
        assert not row["lost"] and not row["hard_violations"]
        assert row["K"]==4887+row["recovered"]+row["newly_served"]
        assert len(set(v["sid"] for v in row["changes"]))==len(row["changes"])
        hit=[v for v in row["changes"] if v["direct"]]
        assert len(hit)==30 and sum(v["now"] is not None for v in hit)==row["recovered"]
        for v in hit:
            assert d["ccn"] in v["before"]["sections"]
            if v["now"]:
                assert d["ccn"] not in v["now"]["sections"]
                assert all(k in d["classroom"] for k in v["now"]["sections"])
        if mode in ("withdrawn","local"):
            assert row["K"]==4887 and not row["recovered"]
        elif mode=="global":
            assert row["recovered"]==row["moved"]==row["peak_worse"]==30
            assert not row["extra"]
        else:
            assert row["recovered"]==row["extra"]==29 and not row["peak_worse"]
        if "guarded" in row:
            assert len(row["guarded"])>=2
            check_personal(strategies["approval"],row)
    assert c.get("/api/state",headers=headers).json==before


def test_economics_checks_eligibility_and_keeps_undefined_recovery(desk):
    c,h,_,_=desk
    url="/api/economics"
    assert c.get(url).status_code==403
    assert c.get(url,headers={**h,"Origin":"https://example.org"}).status_code==403
    for query in ("?target=94","?ccn=00000","?tag=../","?target=95&target=100","?raw=1"):
        assert c.get(url+query,headers=h).status_code==422
    d=c.get(url+"?target=100",headers=h).json
    assert d["required"]==30 and d["target_cost"]==30
    empty=c.get(url+"?ccn=21917",headers=h).json
    assert empty["affected"]==0 and empty["target_cost"] is empty["target_possible"] is None
    assert all(s["recovered"]==0 and s["extra"]==0 for s in empty["strategies"])


def check_personal(baseline,policy):
    previous={v["sid"]:v["now"]["loads"] for v in baseline["changes"] if v["now"]}
    current={v["sid"]:v["now"]["loads"] for v in policy["changes"] if v["now"]}
    assert set(previous)==set(current)
    days=[]
    for sid,loads in current.items():
        for axis in policy["guarded"]:
            assert loads[axis]<=previous[sid][axis]+(policy["day_limit"] if axis=="days" else 0)
        days.append(loads["days"]-previous[sid]["days"])
    assert sum(days)==policy["day_sum"]
    assert sum(d>0 for d in days)==policy["more_days"]
    assert sum(d<0 for d in days)==policy["fewer_days"]
    assert max(days,default=None)==policy["max_day_increase"]
    assert policy["K"]==baseline["K"] and policy["extra"]==baseline["extra"]


def test_identical_recovered_people_shift_days_in_one_scenario(desk):
    c,h,_,_=desk
    example=c.get("/api/economics?tag=econ-050-walk15-isolate&ccn=26166&target=95",headers=h).json
    policies={x["mode"]:x for x in example["strategies"]}
    for row in policies.values():
        if "guarded" in row:
            check_personal(policies["approval"],row)
    assert policies["eight"]["more_days"]==policies["nine"]["primary_after"]==23
    assert policies["nine"]["more_days"]==policies["eight"]["primary_after"]==0
    assert policies["eight_one_day"]["more_days"]==0
