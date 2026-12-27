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


def test_new_edition_table_deduplicates_ids_and_keeps_legacy_export_unchanged():
    import pytest
    from .directory import previous
    data=by_school()
    archived=by_school("previous")
    assert set(data)==set(archived)
    assert [sum(s["counts"][m] or 0 for s in archived.values()) for m in METRICS]==[4190,2991,1398,1051,602]
    assert {k for k in data if data[k]["counts"]!=archived[k]["counts"]}=={"cmu.edu","vanderbilt.edu"}
    legacy=sheets(archived)
    assert legacy["阅读说明"][1][1]==previous.VERSION and "新增年版" not in legacy
    assert not any("edition" in p for school in archived.values() for p in school["programs"])
    report=sheets(data)["新增年版"]
    rows=[dict(zip(report[0],row,strict=True)) for row in report[1:]]
    linked=[r for r in rows if r["校方网址"]]
    assert len(linked)==32 and len({r["专业 ID"] for r in linked})==27
    assert len(rows)-len(linked)==5 and all(r["保留原因"] for r in rows if not r["校方网址"])
    assert {r["材料角色"] for r in linked if r["招生项目"]=="Chinese Studies"}=={"旧版专业","专业方向"}
    ai,=[r for r in linked if r["招生项目"]=="AI Design and Practice"]
    assert ai["材料学年或日期"]=="最早 2027 秋" and ai["关联资料"] and not ai["具名课单"]
    with pytest.raises(ValueError,match="Unknown directory release"):
        by_school("missing")
    with pytest.raises(ValueError,match="Mixed or unknown"):
        sheets({**data,"cmu.edu":archived["cmu.edu"]})


def test_new_edition_links_match_metric_and_year_for_all_new_projects():
    data=by_school()
    for key,expected in (("cmu.edu",(11,1,0,5)),("vanderbilt.edu",(6,8,1,0))):
        info=data[key]["new_editions"]
        assert tuple(info[k] for k in ("current","historical_only","future_only","excluded"))==expected
        for program in data[key]["programs"]:
            if "edition" not in program:
                continue
            note=program["edition"]
            if note["scope"]=="excluded":
                assert note["reason"] and not program["urls"]
                continue
            for m,refs in zip(METRICS,program["links"],strict=True):
                assert {program["urls"][i] for i in refs}=={s["url"] for s in note["references"] if m in s["metrics"]}
            assert all(r["period"]=="current" or "sample" not in r["metrics"] for r in note["references"])
