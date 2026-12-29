"""Fast offline regression tests. The exhaustive browser test is opt-in."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
import re
from urllib.parse import urlsplit

import pytest

from . import data
from .__main__ import BRANCH, EMBED, PROJECT, PUBLIC, encode, note, prepare, render


@pytest.fixture(scope="module")
def casebook():
    return data.build()


def test_published_files_match_the_archives(casebook):
    page = (PUBLIC / "index.html").read_text("utf8")
    article = (PUBLIC / "README.md").read_text("utf8")
    assert render(casebook) == page
    assert note(casebook) == article
    assert json.loads(EMBED.search(page)[1]) == casebook
    assert len(page.encode("utf8")) < 1_000_000
    for name in re.findall(r"\]\(([^)]+)\)", article):
        if not urlsplit(name).scheme:
            assert (PUBLIC / name).exists(), name
    for filename in ("berkeley.png", "austin.png", "irvine.png"):
        png = (PUBLIC / filename).read_bytes()
        assert png.startswith(b"\x89PNG\r\n\x1a\n") and len(png) > 20000
        assert int.from_bytes(png[16:20], "big") == 1280
        assert int.from_bytes(png[20:24], "big") >= 600
    prefix = PROJECT + "/blob/" + BRANCH + "/"
    for href in re.findall(r'href="([^"]+)"',page):
        if href.startswith(prefix):
            assert (data.ROOT.parent / href[len(prefix):]).is_file(), href


def test_no_remote_execution_contacts_or_approval(casebook):
    page = render(casebook)
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", page, re.S)
    assert len(scripts) == 2 and scripts[1][0] == ""
    assert scripts[0][0] == ' type="application/json" id="records"'
    assert "'sha256-" + encode(sha256(scripts[1][1].encode()).digest()) + "'" in page
    assert "connect-src 'none'" in page and "default-src 'none'" in page
    assert not re.search(r"<(?:iframe|object|embed|script|form)\b[^>]*(?:src|action)=", page, re.I)
    assert not re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|eval|localStorage)\b", scripts[1][1])
    assert not re.search(r"(?:mailto:|[\w.+-]+@[\w.-]+\.\w+|[A-Z]:[\\/]Users)", page, re.I)
    assert all(href.startswith("data:") for href in re.findall(r'\bsrc="([^"]+)"', page))
    assert not re.search(r'"(?:student_id|instructor_id|assignment_hash|blocks|route_hash|pair|allocation)"\s*:', scripts[0][1])
    assert "<" not in prepare({"input": "</script>"})
    for key in ("berkeley", "austin", "irvine"):
        assert casebook[key]["formal"] == dict(N=None, K=None, hard_violations=None,
                                                 pass_95=None, status="unverified")
    assert casebook["berkeley"]["permissions"] is casebook["austin"]["real_seats"] is None
    assert casebook["austin"]["verified_staff"] is casebook["irvine"]["authorized_capacity"] is None


def test_all_berkeley_blocks_and_missing_scores(casebook):
    b = casebook["berkeley"]
    rows = [t for p in b["parents"] for t in p["trials"]]
    assert len(rows) == 1026 and b["with_option"] == 38
    assert Counter(t["state"] for t in rows) == b["states"] == {
        "room_overlap": 378, "teaching_conflict": 162, "membership_shortfall": 296,
        "outside_eligibility_unknown": 54, "conditional_only": 136}
    assert sum(bool(r["transfers"] and r["rooms"]) for r in rows) == 108
    assert sum(r["match"] is not None for r in rows) == 432
    assert len({r["earlier_veto"] for r in rows if r["earlier_veto"]}) == 24
    for p in b["parents"]:
        assert p["target"]-1 < p["N"]*0.95 <= p["target"]
        for t in p["trials"]:
            if t["state"] == "conditional_only":
                assert t["conditional"] == p["before"]
                assert t["staff_long_gap_change"] == 13
                assert t["student"]["changed_discussions"] == 0
            else:
                assert t["conditional"] is t["student"] is None
    ref = next(p for p in b["parents"] if p["id"] == 222)
    assert (ref["N"], ref["before"], ref["target"]) == (4825,4565,4584)
    tests = {t["code"]: t for t in ref["trials"]}
    for key, gap, later, breaks in [("W-1200-1110",190,450,60), ("W-1110-1200",100,673,120)]:
        t = tests[key]
        assert (t["gap"], t["student"]["students_later"], t["student"]["students_more_long_gaps"]) == (gap,later,breaks)
    assert tests["W-1110-1020"]["match"]["deficit"] == 90
    assert tests["MW-1020-1110"]["transfers"] == 13


def test_austin_totals_bounds_and_cohort_accounting(casebook):
    a = casebook["austin"]
    grid = set(product(["print","direct","index","syllabus"], ["calendar_week","meeting_index"],
                       [0,10,15], [12,48,120], [1,8,16]))
    assert {(c["edition"], c["rotation"], c["walk"], c["N"], c["q"]) for c in a["cells"]} == grid
    assert a["totals"] == dict(N=12960,before=4248,affected=3416,empty=2662,first_limit=1540,
                              recovered=652,pending=2764,first=1400,complete=2884,tight=192,worse=652)
    assert [sum(c["stages"][s]["complete"] for c in a["cells"]) for s in data.STAGES] == [832,832,1484,2884]
    assert sum(c["stages"]["residual"]["missing_finals"] for c in a["cells"]) == 11422
    assert sum(c["ticket"]["demand"] for c in a["cells"]) == 1056
    for c in a["cells"]:
        for key,s in c["stages"].items():
            assert s["complete"] == c["before"] - s["pending"] + s["first"]
            assert s["pending"] + s["recovered"] == c["affected"]
            assert not s["first"] or key == "residual"
            if s["recovered"]:
                assert c["work"][0]["worse"] == s["recovered"]
                assert all(row["after"] <= row["before"] for row in c["work"])
        t = c["ticket"]
        assert t["real_supply"] is None and t["protected"] == 0
        if t["demand"]:
            assert t["trials"][-1] == [t["quota"],t["demand"]]
        else:
            assert t["quota"] is None


def test_dates_and_reservation_bounds(casebook):
    u = casebook["irvine"]
    fields = ("closed","aligned_max","aligned_repeated_sum","aligned_once_sum","wl_sum")
    assert [tuple(d[k] for k in fields) for d in u["dates"]] == [
        (378,377,51445,21665,0), (381,380,49807,21225,0),
        (383,379,49679,21146,2097), (368,340,51778,21758,None)]
    assert sum(d["codes"] for d in u["dates"]) == 42917
    assert all(d["authorized_free_seats"] is None for d in u["dates"])
    assert u["dates"][-1]["below"] == 776
    assert u["may"]["held_each"] is None and u["may"]["above_max"] == 11
    seats = [n for status,n,count in u["feb"]["by_status_enrollment"] if status=="OPEN" for _ in range(count)]
    assert len(seats) == 9 and sum(seats) == 54 and (u["lo"],u["hi"]) == (36,90)
    for x in range(55):
        # A concrete split of x newly enrolled students among nine sections.
        remaining, total = x, 0
        for n in seats:
            new = min(remaining,n)
            remaining -= new
            total += 20 - n - (10 - new)
        assert remaining == 0 and total == 36+x


def test_reject_changed_scores_and_misclassified_service():
    raw = data.read("berkeley")
    origin = raw["registration"]["inputs"]["origins"][0]
    first = next(data.proposals(1110))
    trial = deepcopy(raw["rows"][0])
    trial["result"]["K"] = 0
    with pytest.raises(ValueError,match="Mismatched Berkeley"):
        data.clock_row(origin,trial,first)
    panel = data.read("austin")["panels"][0]
    prior = data.read("control")["panels"][0]
    panel["cells"][0]["stages"]["residual"]["result"]["first_service"] += 1
    with pytest.raises(ValueError,match="recategorized"):
        data.austin_cell(panel, prior, 0)
    snapshot = data.read("irvine")
    snapshot["archive"][-1]["total"]["wl_sum"] = 0
    with pytest.raises(ValueError,match="Page mismatch"):
        data.irvine(snapshot)


def test_austin_mobility_certificate_has_no_remaining_room(casebook):
    a = casebook["austin"]
    gaps = [c["mobility"] for c in a["cells"] if c["mobility"]["arithmetic_spare"]]
    assert len(gaps) == 24 and sum(g["arithmetic_spare"] for g in gaps) == 140
    assert all(g["added"] == g["additional_bound"] == 0 for g in gaps)
    src = data.read("mobility")
    broken = next(c for p in src["panels"] for c in p["cells"] if c["headroom"])
    broken["proof"]["selected"]["floors"][0] -= 1
    with pytest.raises(ValueError, match="Invalid Austin bound"):
        data.add_bound(deepcopy(a), src)
