"""End-to-end checks for the public, offline edition."""
from collections import Counter
from itertools import product
import json
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup
import pytest

from . import data, sources
from .__main__ import PUBLIC, artifacts, literal, script_hash


@pytest.fixture(scope="module")
def published():
    return data.build()


def test_edition_matches_archive_exactly(published):
    expected = artifacts(published)
    assert set(expected) == {"week.svg", "recovery.svg", "schools.md", "index.html"}
    for name, content in expected.items():
        assert (PUBLIC / name).read_text(encoding="utf-8") == content, "Run python -m university.showcase"
        assert not re.search(r"sim-\d{3}-\d{5}|file://|[A-Za-z]:\\|localhost|127\.0\.0\.1", content)
        assert not re.search(r"@@[A-Z_]+@@", content)


def test_every_registered_cancellation_and_both_goals(published):
    m = published["matrix"]
    assert m["events"] == 3114
    assert m["pass_95"] is None and m["evidence_type"] == "public_simulation"
    assert len(set(s["id"] for s in m["sections"])) == 173
    assert all(urlsplit(s["url"]).hostname == "classes.berkeley.edu" for s in m["sections"])
    assert len(m["panels"]) == 18
    assert {(p["share"], p["walk"], p["room"]) for p in m["panels"]} == set(product(
        (0, 50, 100), (0, 10, 15), ("isolate", "lower_reported")))
    reasons, totals = Counter(), Counter()
    for panel in m["panels"]:
        assert panel["n"] + panel["paired"] == 5431 and panel["paired"] == panel["share"] * 606 // 100
        assert len(panel["rows"]) == 173
        for row in panel["rows"]:
            r = dict(zip(m["headers"], row, strict=True))
            reasons[m["reasons"][r["bound_reason"]]] += 1
            n = r["affected"]
            assert r["local"] <= r["global"] == r["upper"] <= n
            assert 0 <= panel["complete"] - n + r["global"] + r["new"] <= panel["n"]
            assert 0 <= r["r95"] <= r["r100"] == r["max_with_extra"] <= n
            for label in ("local", "global", "r95"):
                totals[label] += int(n > 0 and 100 * r[label] >= 95 * n)
            for goal in ("95", "100"):
                assert r["extra" + goal] + r["as_is"] == r["r" + goal]
                assert 0 <= r["ease" + goal] <= r["harm" + goal] <= r["r" + goal]
    assert reasons == Counter(no_exposure=242, seat_shortfall=1748, timing_or_walk=480, not_proven_below=644)
    assert published["totals"] == dict(exposed=2872, empty=242, short=552, local=628, **{"global": 644}, r95=2320)
    assert all(totals[k] == published["totals"][k] for k in totals)


def test_same_people_and_different_denominators(published):
    example = published["example"]
    panel, row = data.pick(published["matrix"], example["when"])
    assert (row["affected"], row["r95"], row["extra95"], row["global"]) == (24, 23, 23, 0)
    assert (panel["complete"], panel["n"]) == (4685, 5128)
    assert row["harm95"] == row["days95"] == 23 and row["ease95"] == 0
    assert (panel["complete"] - 24 + 23) * 100 < panel["n"] * 95
    assert row["r95"] * 100 >= row["affected"] * 95
    assert example["hashes"]["nine"] == example["hashes"]["approval"] != example["hashes"]["eight"]
    assert example["variants"] == {
        "compact": {"peak": 100, "days": 40, "sections": ["26164", "26165"]},
        "spread": {"peak": 50, "days": 54, "sections": ["26164", "26169"]},
        "before": {"peak": 50, "days": 54, "sections": ["26164", "26166"]},
    }
    for k, values in (("ripple", (30, 0, 30, 30, 29)), ("shortage", (30, 0, 0, 0, 10)),
                      ("empty", (0, 0, 0, 0, 0))):
        _, r = data.pick(published["matrix"], published["links"][k])
        assert tuple(r[f] for f in ("affected", "local", "global", "moved", "r95")) == values


def test_do_not_promote_simulations_or_partially_observed_campuses(published, monkeypatch):
    scope = published["scope"]
    schools = scope["schools"]
    assert len(schools) == len(set(s["id"] for s in schools)) == 41
    assert scope["unverified"] == len(scope["scenarios"]) * len(schools) == 902
    assert all(s["real_rate"] is None for s in schools)
    assert sum(s["system"] == "quarter" for s in schools) == 9
    assert [s["id"] for s in schools if not s["last"]] == ["uchicago.edu"]
    assert sum(s["entries"] for s in schools) == 4332
    assert scope["directory"] == "reach15"
    assert sum(s["links"] for s in schools) == 4323
    assert sum(s["samples"] or 0 for s in schools) == 1416
    assert sum(s["four_year"] or 0 for s in schools) == 611
    assert sum(s["samples"] is None for s in schools) == 6
    assert sum(s["samples"] == 0 for s in schools) == 7
    result = PUBLIC.joinpath("schools.md").read_text(encoding="utf-8")
    assert result.count("\n| [") == 41
    for school in schools:
        assert school["name"] in result and school["calendar"][0] in result
    invalid = {"school_id":"berkeley.edu", "evidence_type":"real_full", "status":"unverified",
               "term":scope["term"], "run_id":"evidence-gap-v1", "K":4684, "N":5128, "pass_95":False}
    monkeypatch.setattr(data, "lines", lambda: [json.dumps(invalid)])
    with pytest.raises(ValueError, match="full-campus"):
        data.study()


def test_self_contained_html_and_safe_inline_json(published):
    html = PUBLIC.joinpath("index.html").read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    scripts = soup.find_all("script")
    assert len(scripts) == 2 and scripts[0]["id"] == "evidence"
    assert scripts[0]["type"] == "application/json" and json.loads(scripts[0].string) == published
    assert all(t["src"].startswith("data:image/svg+xml;base64,") for t in soup.select("[src]"))
    assert not soup.select("script[src],iframe,form,object,embed,video,audio,link[rel=stylesheet]")
    assert not re.search(r"@import|\burl\(", soup.find("style").string)
    assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|localStorage)\b", scripts[1].string)
    csp = soup.select_one('meta[http-equiv="Content-Security-Policy"]')["content"]
    assert "default-src 'none'" in csp
    assert all(script_hash(t.string) in csp for t in scripts)
    assert script_hash(scripts[1].string + " ") not in csp
    ids = [t["id"] for t in soup.select("[id]")]
    assert len(ids) == len(set(ids))
    assert all(a["href"][1:] in ids for a in soup.select('a[href^="#"]'))
    assert all(soup.find("label", attrs={"for": t["id"]}) for t in soup.select("select"))
    example = {"probe": "</script><img src=evil>&"}
    assert "<" not in literal(example) and json.loads(literal(example)) == example


def test_source_review_preserves_all_original_addresses_and_exact_scopes(published):
    scope = published["scope"]
    report = sources.atlas.build()
    sources.atlas.verify(report)
    assert scope["atlas"]["urls"] == len(report["sources"]) == 202
    assert scope["atlas"]["observations"] == len(report["observations"]) == 203
    assert scope["atlas"]["status"] == "reference_only"
    assert scope["atlas"]["evidence_type"] == "real_partial"
    from university.catalogs.pathways.reach14 import decisions
    from university.catalogs.pathways.reach15 import decisions as latest
    entries = {**decisions.index(), **latest.index()}
    assert scope["added_program_editions"] == latest.summary(latest.index())
    assert scope["review_cohort"] == dict(reviewed=115, schools=14, linked=106, current=21, future=3)
    programs = [item for school in scope["schools"] for item in school["programs"]]
    assert {p["id"] for p in programs} == set(entries) and len(programs) == 115
    assert all(len({p["name"] for p in s["programs"]}) == len(s["programs"]) for s in scope["schools"])
    assert sum(bool(p["references"]) for p in programs) == 106
    assert sum(len(p["references"]) for p in programs) == 123
    assert all(("candidate" in p) == (not p["references"]) for p in programs)
    assert all(p["candidate"]["url"] == latest.index()[p["id"]]["review"]["url"]
               for p in programs if "candidate" in p)
    assert sum(len(r["sample"]) for p in programs for r in p["references"]) == 41
    for p in programs:
        assert not any("\u4e00" <= ch <= "\u9fff" for ch in p["caption"])
        assert [r["url"] for r in p["references"]] == [r["url"] for r in entries[p["id"]]["references"]]
    actual = set()
    links = []
    markdown = (PUBLIC / "schools.md").read_text(encoding="utf-8")
    assert markdown.count("<details>") == len(scope["schools"]) == markdown.count("</details>")
    for school in scope["schools"]:
        assert school["timing"] in markdown and school["need"] in markdown
        assert school["formal"] == dict(N=None, K=None, hard_violations=None, pass_95=None)
        assert school["status"] == ("confirmed" if school["last"] else "partial")
        for page in school["pages"]:
            links.append(page["url"])
            assert data.link(page["url"]) == page["url"] and "(<" + page["url"] + ">)" in markdown
            if len(page["notes"]) > 1:
                assert page["url"] == sources.atlas.LARC and school["id"] == "umich.edu"
            for note in page["notes"]:
                assert note["text"] in markdown and not re.search("[\u4e00-\u9fff]", note["text"])
                actual.add((school["id"], page["source_id"], page["url"], note["area"]))
    assert len(set(links)) == len(links) == 202
    assert actual == {(x["school_id"], x["source_id"], x["url"], x["area"]) for x in report["observations"]}


def test_usc_semester_evidence_does_not_award_seasonal_credit_or_permissions(published):
    from university.catalogs.pathways.reach15 import fall, ordinal
    target, = [s for s in published["scope"]["schools"] if s["id"] == "usc.edu"]
    programs = [p for p in target["programs"] if "semester_check" in p]
    assert len(programs) == 3 and all(not ref["sample"] for p in programs for ref in p["references"])
    checks = {p["id"]: p["semester_check"] for p in programs}
    for plan in ordinal.verify():
        check = checks[plan["program_id"]]
        assert check["source"] == plan["source"] and len(check["terms"]) == len(plan["terms"])
        for term, observed in zip(plan["terms"], check["terms"], strict=True):
            assert observed == dict(year=term["year"], semester=term["semester"], **ordinal.classify(term))
    example, = [p["fall"] for p in checks.values() if "fall" in p]
    assert example["courses"] == fall.matches()[1] and example["summary"] == fall.summary(example["courses"])
    assert example["gap"] == dict(day="Mon",year=4,semester=1,minutes=10,before="ARCH 588",after="ARCH 470A",
                                  end="12:50",start="13:00")
    assert example["summary"]["undergraduate_authorization"] is None
    assert example["summary"]["schedule_pass"] is None
    assert all(r["room"] is None and r["eligible"] is None and r["available_seats"] is None
               for r in example["courses"])
    assert len(example["examples"]) == 8 and example["policy"].endswith("#page=69")


def test_stale_or_unattributed_notes_fail_closed():
    report = sources.atlas.build()
    captions = json.loads(sources.NOTES.read_text(encoding="utf-8"))
    captions["schools"]["berkeley.edu"]["notes"].popitem()
    with pytest.raises(ValueError, match="annotation"):
        sources.project(report, captions, data.link)
    captions["atlas"] = "earlier"
    with pytest.raises(ValueError, match="captions"):
        sources.project(report, captions, data.link)
    report["sources"][0]["url"] = "https://example.org/"
    with pytest.raises(ValueError, match="atlas changed"):
        sources.project(report, captions, data.link)


def test_figures_have_descriptions_correct_bounds_and_no_external_content():
    ns = "{http://www.w3.org/2000/svg}"
    for stem in ("week", "recovery"):
        root = ET.parse(PUBLIC / f"{stem}.svg").getroot()
        assert all(t.tag.removeprefix(ns) in {"svg", "title", "desc", "rect", "line", "text"} for t in root.iter())
        assert root.find(ns + "title").text and root.find(ns + "desc").text
        for box in root.findall(ns + "rect"):
            for origin, size in (("x", "width"), ("y", "height")):
                assert 0 <= float(box.get(origin)) <= float(box.get(origin)) + float(box.get(size)) <= float(root.get(size))
    bars = ET.parse(PUBLIC / "recovery.svg").getroot().findall(ns + "rect")
    for rect, events in zip(bars[2::2], (628, 644, 2320), strict=True):
        assert float(rect.get("width")) == pytest.approx(535 * events / 2872, abs=.001)
