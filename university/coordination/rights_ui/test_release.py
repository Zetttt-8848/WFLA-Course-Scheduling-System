"""Offline study release checks. Source reconstruction has its own full replay command."""
from copy import deepcopy
from hashlib import sha256
import json
import re

import pytest

from . import data
from .__main__ import PUBLIC, embedded, files, hashed, render


@pytest.fixture(scope="module")
def study():
    return data.build()


def test_standalone_and_markdown_are_derived_from_verified_sources(study):
    expected = files(study)
    for path, content in expected.items():
        assert (PUBLIC/path).read_text("utf8") == content
    assert embedded(expected["index.html"]) == study
    assert set(re.findall(r"!\[.*?\]\((.+?)\)", expected["README.md"])) == {"comparison.png", "workload.png"}
    for name in ("comparison.png", "workload.png"):
        raw = (PUBLIC/name).read_bytes()
        assert raw.startswith(b"\x89PNG\r\n\x1a\n") and len(raw) > 20_000
        assert int.from_bytes(raw[16:20], "big") >= 1100
        assert int.from_bytes(raw[20:24], "big") >= 450


def test_no_person_data_or_remote_execution(study):
    html = render(study)
    tags = re.findall(r"<script\b([^>]*)>(.*?)</script>", html, re.S)
    assert len(tags) == 2
    assert all(hashed(body) in html for _, body in tags)
    assert "connect-src 'none'" in html and "form-action 'none'" in html
    assert re.findall(r'<(?:script|img)\b[^>]*src="([^"]*)"', html)[0].startswith("data:image/svg+xml;base64,")
    assert not re.search(r"<(?:iframe|object|embed|script|form)\b[^>]*(?:src|action)=", html, re.I)
    assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|eval|localStorage|innerHTML)\b", tags[-1][1])
    blob = json.dumps(study)
    assert not re.search(r'"(?:student_id|instructor_id|roster|proof|personal|assignments|zlib|outcomes)"\s*:', blob)
    assert not re.search(r'\bG\d+-\d{3}\b', blob)
    assert all(v["official"] == data.UNVERIFIED for v in study["schools"].values())


def test_every_declared_label_is_checked_by_membership(study):
    panel = study["schools"]
    assert set(panel) == {s["domain"] for s in data.population()}
    assert sum(len(s["groups"])-1 for s in panel.values()) == 943
    assert sum(len(x) for s in panel.values() for x in s["fixed"].values()) == 820
    assert sum(s["summary"]["attempts"] for s in panel.values()) == 7
    assert sum(s["split"] == "transfer" for s in panel.values()) == 12
    assert panel["uchicago.edu"]["dates"]["inferred_end"]
    assert panel["caltech.edu"]["dates"]["assumed"] == panel["caltech.edu"]["dates"]["templates"]
    assert all(len(s["plans"]) >= len(data.METHODS) for s in panel.values())
    for school in panel.values():
        assert all(p["student"]["missing"]["homework_minutes"] == school["summary"]["N"]
                   for p in school["plans"].values())
    case = panel["illinois.edu"]
    s = case["summary"]
    assert (s["N"],s["target"],s["raw"],s["old_verified_K"]) == (128,122,72,72)
    assert (s["below"],s["A_can_gain"],s["others_can_gain"]) == (11,7,0)
    assert [g["people"]["maximum"] for g in case["groups"]] == [g["K"] for g in case["groups"]]
    year = next(g for g in case["groups"] if g["axis"] == "year" and g["labels"] == ["3"])
    stream = next(g for g in case["groups"] if g["labels"] == ["Design stream 3"])
    assert year["index"] == stream["index"]
    assert year["total"]["maximum"] == 32 and year["others"]["maximum"] == 0


def test_reference_to_choice_direction_and_individual_harms(study):
    case = study["schools"]["illinois.edu"]
    plans = case["plans"]
    published = plans["published"]
    assert (published["count"][0],published["gained"][0],published["lost"][0]) == (64,32,40)
    assert plans["coverage"]["student"]["trends"]["peak"] == {"higher":46, "lower":48}
    target, = [g for g in case["groups"] if [g["axis"],*g["labels"]] == study["focus"]]
    winner = plans[target["total"]["plan"]]
    assert (winner["count"][0],winner["gained"][0],winner["lost"][0]) == (72,32,32)
    assert (target["K"],target["total"]["maximum"],target["people"]["maximum"]) == (2,34,2)
    assert winner["lower"] == 11 and winner["fewer_mandatory"] == 56
    assert case["reference"]["required"] == 256
    assert case["reference"]["choice_total"] == 384
    assert case["reference"]["approved_alternatives"] == 16
    assert winner["totals"]["request_units"] == 216
    assert all(p["hard_violations"] == 0 for s in study["schools"].values() for p in s["plans"].values())
    assert winner["student"]["trends"]["adjacent_high"]["higher"] == 64
    assert winner["instructor"]["peak"]["p95"] == 560
    assert winner["instructor"]["trends"]["peak"]["higher"] == 4
    assert plans["blind"]["instructor"]["peak"]["p95"] == 620


def test_fixed_grid_uses_a_single_audited_plan(study):
    case = study["schools"]["illinois.edu"]
    p = case["plans"]
    def result(mode, field):
        return p[case["fixed"][mode][field]["plan"]]
    add = result("P","request_units")
    swap = result("Q","credits")
    assert [q["totals"]["request_units"] for q in [p["blind"], add, swap]] == [316,328,328]
    assert add["people"]["removed_items"] == 0
    assert add["student"]["trends"]["peak"]["higher"] == 12
    assert add["student"]["peak"]["p95"] == p["blind"]["student"]["peak"]["p95"] == 860
    assert swap["totals"]["credits"] == 1080
    assert swap["people"]["lost_mandatory"] == swap["people"]["gained_mandatory"] == 24
    assert swap["student"]["trends"]["peak"]["higher"] == 36
    for mode in ("P+", "Q+"):
        for key in study["criteria"]:
            assert result(mode,key) is p["blind"]


@pytest.mark.parametrize("case",["roster", "direction", "ceiling", "mix", "group", "harm",
                                  "source", "claim", "missing", "denominator", "violations"])
def test_integrity_checks_fail_closed(study, case):
    changed = deepcopy(study)
    campus = changed["schools"]["illinois.edu"]
    if case == "roster":
        campus["summary"]["N"] -= 1
    elif case == "direction":
        campus["plans"]["published"]["gained"][0] = 40
    elif case == "ceiling":
        campus["groups"][1]["total"]["maximum"] += 1
    elif case == "mix":
        campus["fixed"]["P"]["credits"]["plan"] = "Q-credits"
    elif case == "group":
        campus["groups"].pop()
    elif case == "harm":
        campus["plans"]["P-credits"]["people"]["removed_items"] = 1
    elif case == "source":
        changed["releases"]["conditional-groups"] = sha256(b"different").hexdigest()
    elif case == "claim":
        campus["official"]["pass_95"] = True
    elif case == "missing":
        campus["plans"]["blind"]["student"]["missing"]["homework_minutes"] = -1
    elif case == "denominator":
        campus["reference"]["choice_total"] = 315
    elif case == "violations":
        campus["plans"]["coverage"]["hard_violations"] = 1
    with pytest.raises(ValueError):
        data.verify(changed)
