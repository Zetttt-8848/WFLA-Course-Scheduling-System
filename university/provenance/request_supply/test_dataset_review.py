"""Exercise the offline evidence inventory and drift checks."""

import json

import pytest

from . import dataset_review as d


def test_retrieval_totals_distinct_from_selected_cases():
    x = d.load()
    assert d.report(x) == d.DOC.read_text("utf8")
    assert len(x["reviewed"]) == 15 < x["distinct"]
    p = x["groups"]["pref"]
    assert len({row["reported"] for row in p["pages"]}) > 1
    assert sum(row["returned"] for row in p["pages"]) > p["distinct"]
    assert p["pages"][-1]["returned"] == 0
    assert all("title" not in row and "description" not in row for row in p["pages"])


def test_source_link_and_count_fail_closed():
    x = d.load()
    x["reviewed"]["10.7280/d11m5q"] = ["unverified"]
    with pytest.raises(ValueError):
        d.validate(x)
    x = d.load()
    x["groups"]["enroll"]["distinct"] = 9000
    with pytest.raises(ValueError):
        d.validate(x)
    with pytest.raises(ValueError):
        d.validate({**d.load(), "pass_95": True})


def test_page_replay_rejects_mixed_sources_and_normalizes_doi(tmp_path):
    path = tmp_path / "original-1.json"
    observed = {"when": d.DAY + "T11:30:00+00:00", "source": d.url(d.QUERIES["original"]),
                "reported": 2, "rows": [{"kind":"Dataset","id":s} for s in ("10.1/Abc", "10.1/ABC")]}
    path.write_text(json.dumps(observed), encoding="utf8")
    summary = d.summarize(tmp_path)
    assert summary["distinct"] == 1 and summary["groups"]["original"]["pages"][0]["returned"] == 2
    assert summary["groups"]["seats"]["pages"] == []
    observed["source"] = d.url(d.QUERIES["pref"])
    path.write_text(json.dumps(observed), encoding="utf8")
    with pytest.raises(ValueError):
        d.summarize(tmp_path)
