"""Offline-only release checks. No OSF requests, search, browser or private data."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
import re
from urllib.parse import urlsplit

import pytest

from . import data, replay
from .__main__ import BLOB, EMBED, PUBLIC, article, encoded, merge_row, render


@pytest.fixture(scope="module")
def study():
    return data.build()


def test_release_is_reproducible_and_standalone(study):
    page = (PUBLIC / "index.html").read_text("utf8")
    assert page == render(study)
    assert json.loads(EMBED.search(page)[1]) == study
    assert len(page.encode("utf8")) < 250000
    md = (PUBLIC / "README.md").read_text("utf8")
    assert md == article(study)
    for link in re.findall(r"\]\(([^)]+)\)",md):
        assert urlsplit(link).scheme or (PUBLIC / link).exists()
    for link in re.findall(r'href="([^"]+)"',page):
        if link.startswith(BLOB+"/"):
            assert (data.ROOT.parent / link[len(BLOB)+1:]).is_file()
    for filename in ("merge.png","versions.png","loads.png"):
        image = (PUBLIC/filename).read_bytes()
        assert len(image)>20000 and image.startswith(b"\x89PNG\r\n\x1a\n")
        assert int.from_bytes(image[16:20],"big")==1280 and int.from_bytes(image[20:24],"big")>=510
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>",page,re.S)
    assert len(scripts)==2 and scripts[1][0]==""
    assert "'sha256-"+encoded(sha256(scripts[1][1].encode("utf8")).digest())+"'" in page
    assert "default-src 'none'" in page and "connect-src 'none'" in page
    assert not re.search(r"<(?:iframe|object|embed|script|form)\b[^>]*(?:src|action)=",page,re.I)
    assert all(v.startswith("data:") for v in re.findall(r'\bsrc="([^"]+)"',page))
    assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|eval|localStorage)\b",scripts[1][1])
    assert not re.search(r"(?:mailto:|[\w.+-]+@[\w.-]+\.\w+|[A-Z]:[\\/]Users)",page,re.I)


def test_replay_exposes_only_aggregates(study):
    output = json.loads(replay.ARCHIVE.read_text("utf8"))
    assert replay.digest(output)==data.RECOUNT
    assert output["input_sha256"]==replay.INPUT
    assert output["published_sha256"]==replay.CLUSTERS
    assert len(output["records"])==16
    for row in output["records"]:
        assert set(row)==set("scope slots assignment affected control gained lost by_group occupancy "
                             "simultaneous edges weighted collisions clashing_edges mergers".split())
        assert re.fullmatch(r"[a-f0-9]{64}",row["assignment"])
        assert len(row["occupancy"])==len(row["simultaneous"])==row["slots"]
        assert sum(row["by_group"].values())==row["affected"]
        assert row["affected"]==row["control"]-row["gained"]+row["lost"]
        assert (row["mergers"] is None)==(row["affected"]>0)
    assert study["formal"]==dict(N=None,K=None,hard_violations=None,pass_95=None,status="unverified")
    assert study["evidence_type"]=="public_simulation"
    assert not re.search(r'"(?:baskets|student|course_id|audience|labels|class_id|adjacent|names)"\s*:',
                         json.dumps([study,output]))


def test_earlier_evidence_and_reversals_are_retained(study):
    full, under = study["scopes"].values()
    assert full["bounds"]==[[24,33],[24,31],[24,31],[24,28]]
    assert under["bounds"]==[[15,21],[15,21],[16,21],[16,20]]
    assert [x["affected"] for x in full["plans"]]==[28,14,6,2,0,0,0,0]
    assert [x["affected"] for x in under["plans"]]==[308,160,83,38,2,0,0,0]
    assert next(t["peak"] for t in full["refined"] if t["slots"]==31)==3817
    assert full["plans"][-1]["peak"]==4139
    assert next(t["affected"] for t in under["first"] if t["slots"]==21)==0
    assert next(t["affected"] for t in under["refined"] if t["slots"]==21)==294
    assert [(z["control"],z["gained"],z["lost"]) for z in [full["plans"][3],under["plans"][4]]] == [
        (45,45,2),(23,23,2)]
    assert full["plans"][3]["cells"]["1/8+"]["affected"]==2
    assert under["plans"][4]["cells"]["0/6-7"]["affected"]==2
    assert [w["bound"] for w in under["weights"] if w["size"]==144]==[16,16]
    assert full["weights"][-1]["master"]=="master_unresolved"
    assert full["weights"][-1]["bound"]==14
    for s in (full,under):
        assert (len(s["first"]),len(s["refined"]),len(s["weights"]),len(s["plans"]))==(34,13,8,8)
        assert all((w["bound"]-1)*w["B"] < w["W"] <= w["bound"]*w["B"] for w in s["weights"])


def test_all_two_slot_aggregates(study):
    summary=[]
    for scope in study["scopes"].values():
        graph=scope["graph"]
        for p in scope["plans"]:
            if p["affected"]:
                assert p["merges"] is None
                continue
            rec=merge_row(p)
            assert sum(t[0] for t in p["merges"])==graph["weighted"]
            assert sum(t[1] for t in p["merges"])==graph["edges"]
            assert all(0<e<=v for v,e in p["merges"])
            summary.append((p["slots"],rec["count"],rec["fewest"]["shared"],rec["most"]["shared"]))
    assert summary==[(28,378,492,1601),(29,406,454,1926),(30,435,422,1268),(31,465,362,1243),
                    (20,190,712,2507),(21,210,342,2044),(24,276,227,1034)]
    assert sum(v[1] for v in summary)==2360
    first=study["scopes"]["joint"]["plans"][4]
    assert merge_row(first)["fewest"]==dict(a=1,b=23,shared=492,edges=313,total=8334)
    assert merge_row(first)["edges"]==dict(a=1,b=22,shared=569,edges=234,total=8334)
    assert (first["floor"],first["peak"],first["unbalanced"])==(4226,5002,8002)
    assert sum(max(v-first["floor"],0) for v in first["load"])==1523


def test_direct_merge_checker_against_brute_relabeling():
    # Five invented baskets. No archived course labels are required.
    raw=[[8,2,5],[8,6],[2,6],[7],[2,8]]
    codes=["0","1","0","1","0"]
    rows, size = replay.project(raw,codes,"joint")
    subset, smaller = replay.project(raw,codes,"bracket")
    assert len(rows)==5 and size==5 and len(subset)==3 and smaller==4
    colors=(1,2,2,0,0)  # sorted nodes 2,5,6,7,8
    all_same=(0,)*5
    check=replay.summarize(rows,size,colors,all_same,3)
    assert check["control"]==check["gained"]==4 and check["affected"]==check["lost"]==0
    for (a,b),(affected,edges) in zip(combinations(range(3),2),check["mergers"],strict=True):
        assignment=tuple(a if t==b else t for t in colors)
        after=replay.summarize(rows,size,assignment,colors,3)
        assert after["collisions"]==after["affected"]==affected
        assert after["clashing_edges"]==edges
    dirty=replay.summarize(rows,size,all_same,colors,3)
    assert dirty["affected"]==4 and dirty["collisions"]==6 and dirty["mergers"] is None
    with pytest.raises(ValueError,match="unassigned"):
        replay.summarize(rows,size,colors[:-1],colors,3)


def test_refuse_changed_certificates(study):
    sample=json.loads(replay.ARCHIVE.read_text("utf8"))["records"][4]
    graph=study["scopes"]["joint"]["graph"]
    forged=deepcopy(sample)
    forged["mergers"][0][0]+=1
    with pytest.raises(ValueError,match="Lost slot-pair"):
        data.check_merges(forged,graph)
    forged=deepcopy(sample)
    forged["affected"]=1
    with pytest.raises(ValueError,match="colliding"):
        data.check_merges(forged,graph)
    original=data.archive("cluster-results")["results"][4]["result"]
    forged=deepcopy(sample)
    forged["assignment"]="0"*64
    with pytest.raises(ValueError,match="recount"):
        replay.check_record(forged,graph,original)
    w=data.archive("weight-results")["results"][11]
    w["result"]["proof"]["verifier"]["upper"]+=1
    with pytest.raises(ValueError,match="integer lower"):
        data.check_weight(w["case"],w["result"],[15,21])
