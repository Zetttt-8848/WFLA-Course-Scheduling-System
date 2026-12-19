"""Exercise the same routes used to import, analyze, and export on the local site."""
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

import pytest

from allocations import KINDS, example
from bridge import read_csv
from scenario import pairs, replay
from wfla.room_swap import swap_example
from wfla.io import csv_bytes
from wfla.web import create_app, project_archive

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(tmp_path):
    return create_app(tmp_path / "lab.db", testing=True)


@pytest.fixture
def client(app):
    return app.test_client()


def csrf(client):
    client.get("/lab")
    with client.session_transaction() as session:
        return session["csrf"]


def output(response):
    assert response.status_code == 200
    data = re.search(r'<script type="application/json" id="output">(.*?)</script>', response.text, re.S)
    return json.loads(data[1])


def upload(name):
    return BytesIO((ROOT / "bridge" / "synthetic" / (name + ".csv")).read_bytes()), name + ".csv"


def test_site_and_read_only_workflow(app, client):
    for path in ("", "/log", "/brief", "/pairs", "/od", "/swap", "/route"):
        res = client.get("/lab" + path)
        assert res.status_code == 200 and res.cache_control.no_store
    assert client.get("/lab/log?download=1").data == (ROOT / "WFLA_Corridor_Log.html").read_bytes()
    assert client.get("/lab/samples/classes.csv").data == upload("classes")[0].read()
    assert client.get("/lab/samples/other.csv").status_code == 404
    assert client.get("/lab/other").status_code == 404
    assert client.post("/lab/route").status_code == 400
    assert app.extensions["store"].list_datasets() == []


def test_route_editor_shifts_and_rejects_bad_input(client):
    sample = output(client.get("/lab/route"))
    assert sample["source"] == "synthetic" and sample["best"] == 5
    token = csrf(client)
    data = dict(replay.example(), delays=[0])
    data["stops"]["Q"]["weights"].append(2)
    response = client.post("/lab/route", data={"csrf": token, "payload": json.dumps(data)})
    assert "+120 s" in response.text
    result = output(response)
    assert result["ties"] == [list("QPR")] and result["source"] == "local"
    for invalid in ("{", "null", '{"stops":{},"stops":{}}', '{"delays":[NaN]}', '{"a":1e999}'):
        r = client.post("/lab/route", data={"csrf": token, "payload": invalid})
        assert r.status_code == 422 and 'role="alert"' in r.text


@pytest.mark.parametrize("kind", KINDS)
def test_allocation_editor(client, kind):
    path = "/lab/" + kind
    case = example(kind)
    baseline = output(client.get(path))
    assert baseline["status"] == "OPTIMAL" and baseline["source"] == "synthetic"
    blob = json.dumps(case).encode("utf8")
    assert output(client.post(path, data={"case": (BytesIO(blob), "local.json"), "csrf": csrf(client)})) == baseline
    assert client.post(path, data={"payload": "null", "csrf": csrf(client)}).status_code == 422


def test_od_upload_class_override_and_no_lunch(client):
    token = csrf(client)
    response = client.post("/lab/od", data=dict(csrf=token, timetable=upload("timetable"),
                           students=upload("students"), classes=upload("classes"),
                           lunch=upload("overrides"), zones=upload("zones")))
    result = output(response)
    assert [d["有效OD"] for d in result["checks"]] == [8, 5]
    assert result["od"] == output(client.get("/lab/od"))["od"]
    partial = output(client.post("/lab/od", data=dict(csrf=token, timetable=upload("timetable"))))
    assert not partial["od"] and not partial["line"] and partial["checks"][0]["有效OD"] is None
    assert all(row["学生"] not in response.text for row in read_csv(upload("lunch")[0].read()))


@pytest.mark.parametrize("rid", ["", "missing", "0", "-1", "1", "9"*30])
def test_unknown_runs_do_not_show_demo_results(client, rid):
    for module in ("od", "swap"):
        r = client.get(f"/lab/{module}?run={rid}")
        assert r.status_code == 422 and 'id="output"' not in r.text


def test_approved_run_is_read_only_and_anonymous(app, client):
    d, r, spec = swap_example()
    store = app.extensions["store"]
    run_id = store.new_run(store.save(d))
    store.finish(run_id, r)
    before = store.run(run_id)
    path = "/lab/swap?run=" + str(run_id)
    assert spec["lessons"][0] in client.get(path).text
    opts = dict(csrf=csrf(client), lesson=spec["lessons"],
                lunch=(BytesIO(csv_bytes(spec["destinations"])), "lunch.csv"),
                zones=(BytesIO(csv_bytes(spec["zones"])), "zones.csv"))
    result = output(client.post(path, data=opts))
    assert result["before"]["crossings"] == 31 and result["after"]["crossings"] == 9
    assert result["source"] == "local" and result["run_id"] == run_id
    assert len(store.list_runs()) == 1 and store.run(run_id) == before
    assert not any(k in result for k in ("students", "destinations", "zones"))


def test_disclosure_never_drops_stop_or_mismatched_days():
    records = pairs.example_days()
    records[0]["stopped"] = True
    records[0]["reason"] = "合成中止"
    records[4]["date"] = "2026-11-14"
    result = pairs.evaluate(records)
    assert result["risks"] and len(result["excluded"]) == 2
    assert [p["配对"] for p in result["pairs"]] == list("CDE")
    with pytest.raises(ValueError):
        pairs.evaluate(records + [records[-1]])
    records[1]["source"] = "field"
    with pytest.raises(ValueError):
        pairs.evaluate(records)


def test_manual_adjustment_does_not_inherit_solver_claims(app, client):
    d, r, spec = swap_example()
    r.update(status="OPTIMAL", quality={"optimal": True, "room_cost": 0}, seconds=2,
             spread_probe=True, general_status="OPTIMAL")
    d["rooms"].append(dict(d["rooms"][0], id="OTHER", name="OTHER", preference=5))
    store = app.extensions["store"]
    rid = store.new_run(store.save(d))
    store.finish(rid, r)
    reply = client.post(f"/run/{rid}/adjust", data=dict(csrf=csrf(client), lesson=spec["lessons"][0],
                                                        day=1, period=4, room="OTHER"))
    assert reply.status_code == 302
    new = store.run(rid+1)["result"]
    assert new["method"] == "manual" and new["parent_run"] == rid
    assert not set(new) & {"quality", "seconds", "spread_probe", "general_status"}
    assert store.run(rid)["result"]["quality"]["optimal"]


def test_delayed_and_missing_paired_disclosures(client):
    result = output(client.get("/lab/pairs"))
    assert (result["improved"], result["median"], result["low"], result["high"]) == (4, -30, -40, 10)
    assert result["pairs"][3]["末班变化秒"] == 120
    for data in ({"minimum_pairs": 5}, {}, {"logs": (BytesIO(b"bad"), "bad.csv")}):
        assert client.post("/lab/pairs", data=dict(csrf=csrf(client), **data)).status_code == 422


def test_stress_loader_creates_isolated_snapshot(app, client):
    for size in ("264", "12"):
        response = client.post("/school/demo", data=dict(csrf=csrf(client), size=size))
        assert response.status_code == 302
        with client.session_transaction() as s:
            d = app.extensions["store"].get(s["dataset_id"])
        assert len(d["students"]) == int(size)
        assert d["config"]["quick_feasible"] is (size == "264")
    assert len(app.extensions["store"].list_datasets()) == 2


def test_portable_zip_has_all_examples_without_local_files():
    with ZipFile(BytesIO(project_archive())) as archive:
        assert archive.testzip() is None
        names = {p.split("/", 1)[1] for p in archive.namelist()}
        assert {"WFLA_Corridor_Log.html", "wfla/static/lab.js", "wfla/templates/lab/pairs.html", "wfla/static/timetable-demo.html",
                "bridge/synthetic/timetable.csv", "scenario/example.json", "allocations/examples/clubs.json",
                "tests/test_lab.py", "start.bat"} <= names
        assert not any(p.startswith(("tmp/", "instance/", "local/", "exports/", "uploads/", ".venv/"))
                       or p.endswith((".xlsx", ".sqlite3", ".db")) for p in names)
