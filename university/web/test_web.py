"""HTTP regression tests for the isolated, local-only course desk."""
from io import BytesIO
from copy import deepcopy
from pathlib import Path
import json
import re
from zipfile import ZipFile

import pytest
from openpyxl import load_workbook

from . import create_app,service
from .verify import verify
from .exports import pack,download
from .projection import board,research
from ..campus.fixtures import capacity_demo,joint_demo,concentration
from ..campus.schema import Invalid
from ..campus.protocol import digest,scenarios
from ..exchange import export_xlsx


def login(c):
    home=c.get("/")
    assert home.status_code==200 and b"desk.js" in home.data
    assert "no-store" in home.headers["Cache-Control"]
    assert home.headers["X-Frame-Options"]=="DENY"
    token=re.search(rb'<meta name="desk" content="([^"]+)">',home.data)[1].decode()
    return {"X-WFLA-Desk":token,"If-Match":"0"}


@pytest.fixture
def desk():
    app=create_app()
    app.testing=True
    c=app.test_client()
    h=login(c)
    def post(path,data=None,expect=200):
        body={"data":data} if isinstance(data,bytes) else {"json":data or {}}
        r=c.post("/api/"+path,headers=h,**body)
        assert r.status_code==expect,r.json
        if expect==200 and "version" in r.json:
            h["If-Match"]=str(r.json["version"])
            return r.json["view"]
        return r.json
    def export(k,expect=200):
        r=c.get(f"/export/{k}?version="+h["If-Match"])
        assert r.status_code==expect,(r.status_code,r.data[:100])
        return r.data
    return c,h,post,export


def sample(key):
    return dict(kind="example",key=key)


def test_standalone_showcase_never_enters_the_local_workspace():
    app=create_app()
    app.testing=True
    c=app.test_client()
    url="/showcase"
    study=c.get(url)
    public=Path(__file__).resolve().parents[2]/"showcase"/"index.html"
    assert study.status_code==200 and study.mimetype=="text/html"
    assert study.get_data(as_text=True)==public.read_text(encoding="utf-8")
    assert "Set-Cookie" not in study.headers and b'<meta name="desk"' not in study.data
    policy=study.headers["Content-Security-Policy"]
    assert "default-src 'none'" in policy and "script-src 'sha256-" in policy
    assert "sandbox allow-scripts" in policy and "allow-same-origin" not in policy
    assert c.get("/api/state").status_code==401
    assert c.get(url+"?file=other.html").status_code==400
    assert c.get(url,headers={"Sec-Fetch-Site":"cross-site"}).status_code==403
    assert c.get(url,environ_overrides={"REMOTE_ADDR":"192.0.2.4"}).status_code==403
    home=c.get("/")
    assert b'href="/showcase"' in home.data
    assert "script-src 'self'" in home.headers["Content-Security-Policy"]
    assert c.post(url).status_code in (403,405)
    assert c.get(url+"/README.md").status_code in (403,404)


def test_study_is_identical_with_an_active_plan_and_has_no_desk_credential(desk):
    c,h,post,_=desk
    initial=c.get("/showcase")
    active=post("demo",sample("joint"))
    again=c.get("/showcase")
    assert initial.data==again.data and h["X-WFLA-Desk"].encode() not in again.data
    assert active["meta"]["input_hash"].encode() not in again.data
    assert c.get("/api/state",headers=h).json["view"]["meta"]==active["meta"]


def test_ephemeral_sessions_origin_and_versions(desk):
    c,h,post,_=desk
    assert c.get("/health").json["local_only"]
    assert c.get("/",headers={"Host":"nonlocal.example"}).status_code==400
    assert c.get("/",environ_overrides={"REMOTE_ADDR":"192.0.2.4"}).status_code==403
    assert c.get("/api/catalog").status_code==403
    assert c.post("/api/demo",json=sample("joint"),headers={**h,"Origin":"https://www.example.com"}).status_code==403
    assert c.get("/api/catalog",headers=h).status_code==200
    post("demo",sample("joint"))
    assert c.post("/api/demo",headers={**h,"If-Match":"0"},json=sample("capacity")).status_code==409
    assert c.get("/api/state",headers=h).json["view"]["meta"]["N"]==4
    assert c.get("/export/plan.json?version=0").status_code==409
    b=c.application.test_client()
    assert b.get("/export/input.json?version=1").status_code==401
    h2=login(b)
    assert b.get("/api/state",headers=h).status_code==403
    assert b.get("/export/plan.json?version=1").status_code==409
    assert b.post("/api/demo",headers=h2,json=sample("linked")).json["view"]["meta"]["N"]==34
    assert post("clear")["cleared"]
    assert c.get("/api/state",headers=h).status_code==401


def test_registered_research_is_separate_from_real_school_confirmation(desk):
    c,h,_,_=desk
    d=c.get("/api/state",headers=h).json["view"]
    assert d["school_id"]=="rice.edu" and d["stats"]["K"]==d["meta"]["N"]==195
    assert d["evidence_type"]=="public_simulation" and d["stats"]["pass_95"] is None
    assert d["paired"] and d["groups"] and d["pools"]
    assert sum(bool(s["choice"]) for s in d["sections"])==d["stats"]["open_count"]
    r=research()
    assert set(r["schools"])=={x["key"] for x in service.catalog()["schools"]}
    assert r["schools"]["vanderbilt.edu"]["new_editions"]["future_only"]==1
    assert r["schools"]["cmu.edu"]["new_editions"]["current_with_older_source"]==5
    assert r["schools"]["usc.edu"]["new_editions"]["added"]==38
    assert r["schools"]["cmu.edu"]["new_editions"]["excluded"]==3
    assert sum((s["new_editions"] or {}).get("reviewed",0) for s in r["schools"].values())==115
    assert all(s["directory_version"].endswith("-v15") for s in r["schools"].values())
    assert sum((s["new_editions"] or {}).get("followup",0) for s in r["schools"].values())==10
    plans=[p["semester_check"] for p in r["schools"]["usc.edu"]["programs"] if "semester_check" in p]
    assert len(plans)==3 and sum(len(p["terms"]) for p in plans)==26
    case,=[p["fall"] for p in plans if "fall" in p]
    assert case["gap"]["minutes"]==10 and len(case["courses"])==21
    assert case["summary"]["undergraduate_authorization"] is None
    assert all(row["eligible"] is None and row["available_seats"] is None for row in case["courses"])
    ai,=[p for p in r["schools"]["vanderbilt.edu"]["programs"] if p["name"]=="AI Design and Practice"]
    assert ai["edition"]["scope"]=="future_only" and not any(ai["links"][1:])
    cs,=[p for p in r["schools"]["gatech.edu"]["programs"] if p["name"]=="Computer Science (BS)"]
    assert len(cs["urls"])==len(cs["source_titles"])==39 and sum(map(bool,cs["source_titles"]))==38
    assert cs["source_titles"][0]==["Artificial Intelligence & Embedded Devices","Embedded Devices & Artificial Intelligence"]
    assert "artificial-intelligence-embedded-devices" in cs["urls"][0]
    assert "source_titles" not in ai
    ids=[v for v in r["schools"]["usc.edu"]["offerings"] if v["dataset"]=="usc-engineering"]
    assert len(ids)==1 and (ids[0]["records"],ids[0]["timed"],ids[0]["ug_timed"])==(1436,1236,819)
    assert r["edition"]=="campus" and ids[0]["coverage_role"]=="earlier"
    current,=[v for v in r["schools"]["usc.edu"]["offerings"] if v["coverage_role"]=="anchor"]
    assert (current["records"],current["timed"],current["ug_timed"])==(9630,7220,4578)
    for item in r["schools"].values():
        assert {t["scenario_id"] for t in item["confirmation"]}==set(scenarios())
        assert all(t["pass_95"] is None and t["K"] is t["N"] is None for t in item["confirmation"])
        assert item["normal"] and item["scale"] and item["sources"]
        assert sum(item["entry"]["totals"]) == item["entry"]["undergraduates"]
        assert len(item["entry"]["all"]) == 4
        assert len(item["programs"])==item["catalog"]["verified_programs"]
        assert sum(item["bands"]["section_counts"])==item["bands"]["sections"]
        assert sum(bool(p["links"][0]) for p in item["programs"])==item["curriculum"]["evidence"]
        assert len(item["bounds"])==3 and len(item["sensitivity"])==8
        assert {r["scenario_id"] for r in item["emergency"]}=={r["scenario_id"] for r in item["revised"]}
        assert all(r["new_K"]<=r["new_upper"] for r in item["bounds"])
        assert sum(r["condition"]=="floor" for r in item["intake"])==3
        assert sum(v["coverage_role"]=="anchor" for v in item["offerings"])==1
        assert item["reference"]["anchor_dataset"] in {v["dataset"] for v in item["offerings"]}
        assert r["level_overlay"]=="direct"
        for v in item["offerings"]:
            if v["coverage_role"]=="anchor":
                assert v["timed"] and v["ug_timed"]
                if v.get("level_reference"):
                    assert v["ug_timed"]==v["level_breakdown"]["ug"]
        assert len(item["standby"])==8 and len(item["callup"])==4
        for record in item["callup"]:
            assert record["N"]>=record["K"] and record["H"]>=record["certified"]
            if record["direct"]:
                assert record["new_K"]==record["new_N"]
                assert len(record["activated"])==record["changed_sections"]<=record["max_edits"]
                assert record["previously_unaffected_students_changed"]==0
        assert not any(r["joint_plus_entry"] for r in item["intake"] if r["condition"]=="one_short")
        assert len([r for r in item["revised"] if r["required"]])==21


def test_local_load_preserves_denominator_and_external_replay(desk):
    c,h,post,export=desk
    original=capacity_demo()
    data=export_xlsx(original)
    d=post("import",data)
    assert d["meta"]["input_hash"]==digest(original)
    assert d["meta"]["N"]==100 and d["stats"] is None
    assert d["cuts"]["K_upper"]==90
    assert d["cuts"]["additional_seats_lower_bound"]==5
    export("bundle.zip",422)
    result=post("solve",dict(mode="coverage"))
    assert result["stats"]["K"]==90 and result["stats"]["threshold"] is False
    assert len([a for a in result["students"] if a["complete"]])==90
    kept=post("solve",dict(mode="physical",protect=True))
    assert kept["stats"]["K"]==90 and kept["stats"]["valid"]
    assert post("audit")["valid"]
    assert not post("audit",dict(table={}))["valid"]
    plan=json.loads(export("plan.json"))
    bad=deepcopy(plan)
    bad["assignments"].pop(next(iter(bad["assignments"])))
    diagnostic=post("audit",dict(raw_table=pack(bad).decode()))
    assert diagnostic["valid"] is False and diagnostic["K"] is None and diagnostic["errors"]
    post("activate",dict(table=bad),422)
    post("audit",dict(raw_table='{"open":{},"open":{}}'),422)
    assert json.loads(export("plan.json"))==plan
    old=export("bundle.zip")
    assert verify(old)["K"]==90
    verified=post("activate",dict(table=plan))
    assert verified["stats"]["threshold"] is None
    assert verified["stats"]["pass_95"] is None and verified["stats"]["K"]==90
    assert verify(export("bundle.zip"))["hard_violations"]==0
    book=load_workbook(BytesIO(export("summary.xlsx")),read_only=True)
    assert book["分配"].max_row==101 and book["逐次授课"].max_row>1
    book.close()


def test_import_cannot_overwrite_good_state_with_damaged_or_identifying_input(desk):
    c,h,post,export=desk
    d=post("demo",sample("joint"))
    p=joint_demo()
    p["students"][0]["name"]="identifying field"
    post("import",pack(p),422)
    post("import",b"not a file",422)
    post("import",b'{"students":[],"students":[]}',422)
    assert digest(json.loads(export("input.json")))==d["meta"]["input_hash"]
    post("demo",dict(kind="published",key="../private",case="base"),422)
    assert post("audit")["valid"]


def test_day_and_comparison_have_a_stable_cohort(desk):
    _,_,post,export=desk
    before=post("demo",sample("comfort"))
    after=post("solve",dict(mode="balanced",weights=[1,1],protect=False))
    assert after["stats"]["K"]==before["stats"]["K"]
    assert after["paired"]["both_primary_improved"]
    assert after["paired"]["student"]["common"]==after["meta"]["N"]
    uid=after["students"][0]["id"]
    person=post("person",dict(role="student",id=uid))
    assert max(x["intensity_minutes"] for x in person["load"]["daily"].values())==person["load"]["peak"]
    assert person["baseline"]["peak"]>person["load"]["peak"]
    assert post("previous")["stats"]==before["stats"]
    assert post("previous")["stats"]==after["stats"]
    assert verify(export("bundle.zip"))["valid"]


def test_retiming_keeps_each_assignment_and_supports_reversion(desk):
    _,_,post,export=desk
    post("import",export_xlsx(concentration()))
    post("solve",dict(mode="retime"),422)
    initial=post("solve",dict(mode="published"))
    baseline=json.loads(export("plan.json"))
    after=post("solve",dict(mode="retime",weights=[2,1]))
    plan=json.loads(export("plan.json"))
    assert plan["assignments"]==baseline["assignments"] and plan["open"]!=baseline["open"]
    assert after["stats"]["K"]==initial["stats"]["K"]==12
    assert after["paired"]["both_primary_improved"] and after["stats"]["label"]=="retime-2-1"
    assert verify(export("bundle.zip"))["K"]==12
    assert post("previous")["stats"]==initial["stats"]
    assert json.loads(export("plan.json"))==baseline
    rest=post("solve",dict(mode="rest",weights=[1,2]))
    assert rest["paired"]["both_primary_improved"] and rest["stats"]["label"]=="rest-1-2"
    assert json.loads(export("plan.json"))["assignments"]==baseline["assignments"]


def test_local_incident_needs_explicit_scope_and_new_students_remain_in_N(desk):
    _,_,post,export=desk
    doc=capacity_demo()
    post("import",pack(doc))
    post("solve",dict(mode="coverage"))
    spec=dict(event="demand_surge",level="light")
    post("incident",spec,422)
    person=dict(doc["students"][0],id="NEW")
    post("incident",dict(spec,explicit=True,new_students=[dict(person,email="redacted")]),422)
    post("incident",dict(spec,explicit=True,new_students=[person,person]),422)
    baseline=export("plan.json")
    d=post("incident",dict(spec,explicit=True,roster_json=pack([person]).decode()))
    assert d["meta"]["N"]==101
    assert set(d["incident"]["options"])=={"none","local","global"}
    for name,v in d["incident"]["options"].items():
        assert v["N"]==101
        delta=v["change"]
        assert delta["affected"]==0 and delta["recovery_rate"] is None and delta["new_N"]==1
        assert post("switch",dict(strategy=name))["incident"]["active"]==name
    packfile=export("bundle.zip")
    assert verify(packfile)["N"]==101
    with ZipFile(BytesIO(packfile)) as z:
        entries={key:json.loads(z.read(key)) for key in z.namelist()}
    entries["changes.json"]["new_K"]=2
    entries["report.json"]["hashes"]["changes"]=digest(entries["changes.json"])
    stream=BytesIO()
    with ZipFile(stream,"w") as z:
        for k,v in entries.items():
            z.writestr(k,pack(v))
    with pytest.raises(Invalid,match="Effects"):
        verify(stream.getvalue())
    post("restore",dict(restored=False),422)
    post("activate",dict(table=json.loads(baseline)),422)
    assert post("restore",dict(restored=True))["incident"] is None
    assert baseline==export("plan.json")


def test_no_certificate_no_export_and_blocked_room_rejected(desk):
    _,_,post,export=desk
    before=post("demo",sample("joint"))
    table=json.loads(export("plan.json"))
    room=next(x["choice"]["room"] for x in before["sections"] if x["choice"])
    building=next(r["building"] for r in before["rooms"] if r["id"]==room)
    z=post("incident",dict(level="light",event="building_closure",explicit=True,buildings=[building]))
    table["input_hash"]=z["meta"]["input_hash"]
    diag=post("audit",dict(table=table))
    assert not diag["valid"] and any(e["code"]=="room_closed" and e["entity"]==room for e in diag["errors"])
    assert z["incident"]["impact"]["affected"]
    if not z["stats"]["valid"]:
        export("plan.json",422)
        export("summary.xlsx",422)
        export("bundle.zip",422)
    post("restore",dict(restored=True))
    z=post("incident",dict(level="light",event="instructor_absence"))
    assert all(not item["valid"] for item in z["incident"]["options"].values())
    export("bundle.zip",422)


def test_anonymous_teacher_assumption_is_specific_and_typed():
    sample_doc=joint_demo()
    sample_doc["teachers"][0]["basis"]="assumed_single_section_post"
    assert service.upload(export_xlsx(sample_doc))["doc"]==sample_doc
    sample_doc["teachers"][0]["basis"]="unsupported_personal_label"
    with pytest.raises(Invalid):
        service.upload(pack(sample_doc))
