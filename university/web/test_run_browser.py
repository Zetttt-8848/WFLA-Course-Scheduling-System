"""Small same-origin windows over the immutable public ledger, independent of uploaded files."""
from collections import Counter

from . import create_app
from .test_web import login
from .run_browser import PAGE, overview, page, ratio_category, research


def test_denominators_and_no_rounding_match_intended_display():
    def tag(k,n,h=0):
        return ratio_category(dict(K=k,N=n,hard_violations=h))
    assert tag(95,100)=="reached" and tag(9499,10000)=="below"
    assert tag(100,100,1)=="below" and tag(2,2,None)=="unknown"
    assert {tag(0,0),tag(None,7),tag(1,True),tag(1,0),tag(4,3)}=={"unknown"}


def test_totals_and_school_scoped_versions_match_every_visible_simulation():
    current=research()
    compact=overview()
    assert set(compact["schools"])==set(current["schools"])
    for school,source in current["schools"].items():
        ref=source["public"]
        p=compact["schools"][school]
        counts=p["simulations"]
        assert "public" not in p and counts["count"]==len(ref)
        assert counts["outcomes"]==Counter(map(ratio_category,ref))
        assert dict(counts["versions"])==Counter(x["run_id"] for x in ref)
        assert p["confirmation"]==source["confirmation"]
        result=page(school)
        assert result["matches"]==len(ref) and len(result["rows"])==min(len(ref),PAGE)
        if not ref:
            continue
        last=page(school,p=str(result["pages"]))
        assert (last["rows"][-1]["scenario_id"],last["rows"][-1]["run_id"])==(
                        ref[-1]["scenario_id"],ref[-1]["run_id"])
        assert 0<len(last["rows"])<=PAGE
    specific=page("berkeley.edu",version="berkeley-economics-v3-load_guard",q="m1500")
    assert specific["matches"]==18
    failed=page("berkeley.edu",version="berkeley-economics-v3-load_guard",outcome="unknown")
    assert len(failed["rows"])==2 and all(r["K"] is None and r["N"]==5431 for r in failed["rows"])
    proof=page("berkeley.edu",version="berkeley-economics-v3-load_guard",outcome="impossible")
    assert proof["rows"]==failed["rows"]
    for r in proof["rows"]:
        limit=r["retention"]
        assert limit["minimum_loss"]==limit["original"]-limit["upper"]==21


def test_reader_requires_the_existing_local_desk_and_strict_requested_scope():
    client=create_app().test_client()
    path="/api/public-runs?school=berkeley.edu"
    assert client.get(path).status_code==401
    headers=login(client)
    assert client.get(path).status_code==403
    result=client.get(path+"&outcome=impact&q=21857",headers=headers)
    assert result.status_code==200
    assert 0<len(result.json["rows"])<=PAGE and all(x["affected"] for x in result.json["rows"])
    assert result.json["school"]=="berkeley.edu"
    for suffix in ("&school=other","&p=0","&p=01","&p=-1","&p=900000","&p=1&p=1","&p=3.5","&version=no",
                   "&q="+"a"*97,"&outcome=all&expand=true","&outcome=private"):
        assert client.get(path+suffix,headers=headers).status_code==422
    assert client.get("/api/public-runs?school=unknown",headers=headers).status_code==422
    assert client.get("/api/research?view=summary&view=other",headers=headers).status_code==422
    compact=client.get("/api/research?view=summary",headers=headers)
    assert compact.status_code==200 and "public" not in compact.json["schools"]["berkeley.edu"]
    assert "no-store" in compact.headers["Cache-Control"]
