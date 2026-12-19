"""Run the public four-table workflow without touching a school database."""
from base64 import b64decode
from io import BytesIO
import json
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from repair.__main__ import EXAMPLE
from repair.csv_io import load_csv
from repair import verify
from wfla.web import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    app = create_app(tmp_path / "test.sqlite", testing=True)
    client = app.test_client()
    work = tmp_path / "temp"
    work.mkdir()
    monkeypatch.setattr("wfla.portable.TemporaryDirectory",
                        lambda **kw: TemporaryDirectory(dir=work, **kw))
    assert client.get("/lab/portable").status_code == 200
    yield client
    assert not list(work.iterdir())
    store = app.extensions["store"]
    assert store.list_datasets() == [] and store.list_runs() == []


def form(client, demo=False):
    with client.session_transaction() as session:
        data = {"action": "demo" if demo else "upload", "csrf": session["csrf"]}
    if not demo:
        for key in ("calendar", "rooms", "events", "availability"):
            data[key] = (BytesIO((EXAMPLE / (key + ".csv")).read_bytes()), "../untrusted.csv")
    return data


def test_template_contains_exactly_four_approved_csv_files(client):
    response = client.get("/lab/portable/template.zip")
    assert response.status_code == 200
    with ZipFile(BytesIO(response.data)) as archive:
        assert sorted(archive.namelist()) == ["availability.csv", "calendar.csv", "events.csv", "rooms.csv"]
        for name in archive.namelist():
            assert archive.read(name) == (EXAMPLE / name).read_bytes()


@pytest.mark.parametrize("demo", [False, True])
def test_verified_result_and_downloads(client, demo):
    response = client.post("/lab/portable", data=form(client, demo))
    assert response.status_code == 200 and response.cache_control.no_store
    assert "INFEASIBLE" in response.text and "OPTIMAL" in response.text
    encoded = re.findall(r'base64,([^"]+)" download=', response.text)
    assert len(encoded) == 2
    changes, report = [b64decode(item, validate=True) for item in encoded]
    assert "L-20,直接影响,1,1,R-A,1,1,R-B" in changes.decode("utf-8-sig")
    assert verify(load_csv(EXAMPLE), json.loads(report)) == []


def test_csrf_and_missing_table(client):
    assert client.post("/lab/portable", data={"action": "demo"}).status_code == 400
    data = form(client)
    del data["calendar"]
    response = client.post("/lab/portable", data=data)
    assert response.status_code == 422 and "四张 CSV" in response.text
    assert "portable-result" not in response.text


def test_no_download_for_invalid_or_infeasible_case(client):
    data = form(client)
    data["availability"] = (BytesIO(b"\xff\xff"), "test.csv")
    assert client.post("/lab/portable", data=data).status_code == 422
    data = form(client)
    text = (EXAMPLE / "events.csv").read_text(encoding="utf-8").replace(",0\n", ",1\n")
    data["events"] = (BytesIO(text.encode()), "anything")
    response = client.post("/lab/portable", data=data)
    assert response.status_code == 200 and "INFEASIBLE" in response.text
    assert "portable-csv" not in response.text and "portable-json" not in response.text
