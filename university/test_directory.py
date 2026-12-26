"""Recalculate row, source, and unknown-cell semantics without relying on report totals."""
from collections import Counter
from .directory import by_school,sheets,METRICS,flags,reach,read_json


def test_all_directory_flags_reproduce_the_linked_evidence_totals():
    data=by_school()
    totals=Counter()
    for k,row in data.items():
        programs=row["programs"]
        assert len(programs)==row["coverage"]["primary"]==len({p["id"] for p in programs})
        for p in programs:
            assert p["id"].startswith(k+"/") and len(p["links"])==len(METRICS)
            for metric,present,refs in zip(METRICS,flags(p),p["links"],strict=True):
                assert (present is None)==(row["counts"][metric] is None)
                if present:
                    totals[metric]+=1
                    assert all(p["urls"][j].startswith(("https://","http://")) for j in refs)
        assert sum(not p["links"][0] for p in programs)==row["counts"]["no_link_in_scope"]
    index=read_json(reach.SNAPSHOT)
    assert totals=={k:r["program_ids"] for k,r in index["summary"].items()}


def test_report_keeps_unknown_supply_and_outcomes_distinct_from_zero():
    rendered=sheets(by_school())
    for rows in rendered.values():
        assert all(len(row)==len(rows[0]) for row in rows)
    rows=rendered["逐校缺口"]
    for label in ("确认整专业建模","整专业参测","完整需求 N","本科可用教师工时","房间实际可用数","真实全校通过"):
        assert all(r[rows[0].index(label)] is None for r in rows[1:])
    s=rendered["专业明细"]
    year=s[0].index("同表四年课号")
    assert set(r[year] for r in s[1:])=={True,False,None}
    assert by_school()["jhu.edu"]["band"]["fall_year"]==2022


def test_single_panel_coverage_does_not_join_ai_specialty_fragments():
    courses=by_school()["usc.edu"]["programs"]
    ai,=[p for p in courses if p["name"]=="Artificial Intelligence (BS)"]
    assert flags(ai)[-3:]==[True,True,False]
    assert any("AI_Curriculum" in url for url in ai["urls"])
    assert sheets(by_school())["阅读说明"][1][1]==reach.VERSION


def test_three_usc_schools_do_not_duplicate_joint_degrees_or_replace_unknowns():
    data=by_school()["usc.edu"]
    assert len(data["programs"])==207
    totals=[sum(bool(flags(p)[j]) for p in data["programs"]) for j in range(len(METRICS))]
    assert totals[0]>=161 and totals[1]>=32 and totals[2]>=146 and totals[-1]>=92
    assert sum(bool(p["links"][-1]) for p in data["programs"] if "Music" in p["name"])>0
    assert data["coverage"]["modeled_programs"] is data["coverage"]["tested_programs"] is None

def test_entry_groups_are_not_assumed_to_be_class_years_or_rounded():
    import pytest
    from .census.entry import check
    snapshot = by_school()
    b = snapshot["berkeley.edu"]["entry"]
    assert b["all"] == [6687, 254, 26179, 393] and b["undergraduates"] == 33513
    assert b["uc_delta"] == -391 and b["degree_delta"] == 2
    assert snapshot["nyu.edu"]["entry"]["all"] == [None] * 4
    j = snapshot["jhu.edu"]["entry"]
    assert j["part_time"][:2] == [None, None] and j["all"][:2] == [None, None]
    assert sum(v["entry"]["unknown"] for v in snapshot.values()) == 56
    assert sum(v["entry"]["unknown"] == 0 for v in snapshot.values()) == 24
    assert {k for k, v in snapshot.items() if v["entry"]["term"] == "Fall 2024"} == {"bc.edu", "virginia.edu"}
    book = sheets(snapshot)
    assert len(book["CDS 核对明细"]) == 1 + len(snapshot) * 8
    assert len(book["CDS 本科分项"]) == 1 + len(snapshot)
    with pytest.raises(ValueError, match="Mixed attendance"):
        check({**j, "all": [1389, 3, *j["all"][2:]]})
    with pytest.raises(ValueError, match="population mismatch"):
        check({**b, "totals": [b["totals"][0] - 1, b["totals"][1]]})
