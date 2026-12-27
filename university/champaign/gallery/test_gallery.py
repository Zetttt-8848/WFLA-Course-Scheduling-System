"""The view and exported records are checked apart from the optimizer."""

from contextlib import contextmanager
from hashlib import sha256
import json
from xml.etree import ElementTree as ET

import pytest

from .__main__ import PUBLIC, cached, check, files, literal
from .story import selected
from .verify import mask, validate


@pytest.fixture(scope="module")
def release():
    return cached(PUBLIC / "illinois.html")


@contextmanager
def change(obj, key, value):
    old = obj[key]
    obj[key] = value
    try:
        yield
    finally:
        obj[key] = old


def test_public_story_and_attachments_rebuild(release):
    generated = files(release)
    check(PUBLIC, generated)
    for name, body in generated.items():
        if name.endswith(".svg"):
            root = ET.fromstring(body)
            assert root.find("{*}title").text and root.find("{*}desc").text
            assert not list(root.iter("{*}image"))
    assert "connect-src 'none'" in generated["illinois.html"]
    assert sha256(literal(release).encode()).hexdigest() == "24c1697bdba953b391e267bce084f8179dd2e56046d7ab069a9909dd386d457f"
    audit = validate(release)
    assert audit["policies"] == 1053 and audit["blocked_arcs"] >= 106
    test, groups, placements, missing = selected(release)
    assert [n for _, n in groups] == [92, 57, 36, 159, 6]
    assert (test["minutes"], len(placements), len(missing)) == (471195, 344, 6)
    assert test["runs"][2][-1][:5] == [344, 303570, 458895, 344, 1040]
    assert len([s for s in release["rooms"] if s["uncertain"]]) == 3
    assert release["events"]["all"]["pending"] == 9


def test_does_not_reclassify_or_overstate_the_evidence(release):
    for k, v in [("evidence", "real_campus"), ("pass_95", True), ("search_limit", 11)]:
        with change(release, k, v), pytest.raises(ValueError):
            validate(release)
    hostile = {"name": "</ScRipt><ScRiPt>run()</ScRiPt> & <a>"}
    assert "<" not in literal(hostile) and json.loads(literal(hostile)) == hostile


def test_cannot_invent_a_date_or_count_the_same_minute_twice():
    for i in (-1, 14, 89, 97, 108):
        with pytest.raises(ValueError, match="calendar"):
            mask([(540, 600, [i])])
    with pytest.raises(ValueError, match="Duplicated"):
        mask([(540, 585, [3, 10]), (575, 645, [10])])
    assert mask([(540, 585, [3]), (585, 645, [3])]).bit_count() * 5 == 105


def test_altered_assumptions_and_assignments_are_rejected(release):
    first = release["events"][release["default"]]
    runs = first["runs"][2]
    choice = next(b for b in release["blocks"] if b["moves"][2] is not None)
    for ref, field, value, reason in [
        (choice, "choices", [], "alternatives"),
        (choice["moves"], 2, choice["room"], "Forbidden"),
        (first, "count", first["count"] - 1, "denominator"),
        (runs[0], 7, True, "deadline"),
        (runs[2], 10, 1025, "deadline"),
        (runs[2], 9, False, "certificate"),
        (runs[2], 4, 1039, "Aggregates"),
    ]:
        with change(ref, field, value), pytest.raises(ValueError, match=reason):
            validate(release)
