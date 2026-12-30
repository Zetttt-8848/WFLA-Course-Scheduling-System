"""HTTP and independent file regressions for adding to an issued timetable."""
from copy import deepcopy
from io import BytesIO
import json
from zipfile import ZipFile

from openpyxl import load_workbook
import pytest

from . import service
from .exports import pack
from .test_web import desk, sample
from .verify import verify
from ..access import engine
from ..access.example import example
from ..campus.protocol import digest
from ..campus.schema import Invalid


def test_guarded_fill_and_switch_back(desk):
    _, _, post, download = desk
    opened = post("demo", sample("issued"))
    prior = json.loads(download("plan.json"))
    assert opened["stats"]["label"] == "issued" and opened["stats"]["K"] == 3
    assert opened["access_counts"] == dict(zero=19, one=12, partial=12)
    post("solve", dict(mode="fill", guard=False), 422)
    d = post("solve", dict(mode="fill", protect=False))
    assert d["fill"]["guard"] and d["fill"]["finished"]
    assert d["fill"]["first_service"] == 12 and d["fill"]["new_complete"] == 21
    assert d["stats"]["K"] == 24 and d["stats"]["threshold"] is d["stats"]["pass_95"] is None
    assert not d["paired"]["lost"] and d["fill"]["risks"]["peak"] == 12
    assert d["access_counts"] == dict(zero=7, one=3, partial=3)
    assert not set(d["fill"]).intersection({"modified_ids", "issued", "prior", "first_service_ids"})
    replay = verify(download("bundle.zip"))
    assert replay["zero_before"] == 19 and replay["zero_after"] == 7
    assert replay["first_service"] == 12 and replay["new_complete"] == 21 and replay["previous_awards_preserved"]
    data = load_workbook(BytesIO(download("summary.xlsx")), read_only=True, data_only=True)
    roster = list(data["补排逐人"].values)[1:]
    assert len(roster) == 34 and sum(r[4] for r in roster) == 12 and sum(r[5] for r in roster) == 21
    assert sum(r[3] for r in roster) == 33 and min(r[3] for r in roster) == 0
    assert next(iter(data["补排分组"].values))[0] == "维度"
    data.close()
    prev = post("previous")
    assert prev["stats"] == opened["stats"] and "fill" not in prev
    assert json.loads(download("plan.json")) == prior and "first_service" not in verify(download("bundle.zip"))
    assert post("previous")["fill"] == d["fill"]
    again = post("solve", dict(mode="fill"))
    assert again["fill"]["changed"] == 0 and again["stats"]["K"] == 24
    assert verify(download("bundle.zip"))["new_complete"] == 0


def test_uploaded_plan_must_pass_before_additions(desk):
    _, _, post, download = desk
    doc, plan = example()
    post("import", pack(doc))
    post("solve", dict(mode="fill"), 422)
    bad = deepcopy(plan)
    bad["assignments"].pop("S00028")
    post("activate", dict(table=bad), 422)
    post("activate", dict(table=plan))
    v = post("solve", dict(mode="fill"))
    assert v["identity"]["kind"] == "local" and v["fill"]["before"]["K"] == 3
    assert verify(download("bundle.zip"))["K"] == 24


@pytest.mark.parametrize("which", ["issued", "receipt", "additions", "missing"])
def test_invalid_additions_archive_even_after_rehash(desk, which):
    _, _, post, download = desk
    post("demo", sample("issued"))
    post("solve", dict(mode="fill"))
    with ZipFile(BytesIO(download("bundle.zip"))) as z:
        docs = {name[:-5]: json.loads(z.read(name)) for name in z.namelist()}
    report = docs.pop("report")
    if which == "issued":
        docs["issued"]["assignments"]["S00005"].pop("R1")
    elif which == "receipt":
        docs["receipt"]["seconds"] += 1
    elif which == "additions":
        docs["additions"]["new_complete"] += 1
    else:
        for item in ("issued", "receipt", "additions"):
            del docs[item]
    report["hashes"] = {k: digest(v) for k, v in docs.items()}
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        for name, value in {**docs, "report": report}.items():
            z.writestr(name+".json", pack(value))
    with pytest.raises(Invalid):
        verify(stream.getvalue())


def test_additions_do_not_replace_prior_on_timeout_or_during_disruption(monkeypatch):
    state = service.select_builtin(sample("issued"))
    with pytest.raises(Invalid):
        service.optimize(dict(state, incident={"active": True}), dict(mode="fill"))
    monkeypatch.setattr(engine, "peak_mib", lambda: 100000)
    output = service.optimize(state, dict(mode="fill"))
    assert output["normal"] is state["normal"] and output["action"] == "no_candidate"
    assert output["attempt"]["status"] == "OVER_BUDGET"
