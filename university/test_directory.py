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
    data=by_school("reach13")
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
    data=by_school("reach13")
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


def test_release_14_replays_both_earlier_exports_and_binds_115_reviews_by_id():
    from .directory import v13, v14, previous, RELEASES
    from .catalogs.pathways.reach14 import decisions
    import pytest
    assert RELEASES["previous"] is RELEASES["reach12"] is previous
    assert RELEASES["reach13"] is v13 and RELEASES["reach14"] is v14
    current, older = by_school("reach14"), by_school("reach13")
    assert all(row["directory_version"]==v14.VERSION for row in current.values())
    assert all(row["directory_version"]==v13.VERSION for row in older.values())
    assert [sum(row["counts"][m] or 0 for row in older.values()) for m in METRICS]==[4217,3017,1409,1062,607]
    assert [sum(row["counts"][m] or 0 for row in current.values()) for m in METRICS]==[4322,3069,1416,1069,611]
    checked=decisions.index()
    seen=set()
    for school in current.values():
        for p in school["programs"]:
            if p["id"] not in checked:
                continue
            seen.add(p["id"])
            info=p["edition"]
            assert info["batch"]=="reach14" and info["finding"]==checked[p["id"]]["finding"]
            assert bool(info["references"])==(checked[p["id"]]["status"]=="linked")
            for metric,indices in zip(METRICS,p["links"],strict=True):
                assert {p["urls"][i] for i in indices or ()}=={x["url"] for x in info["references"] if metric in x["metrics"]}
    assert seen==checked.keys()
    assert sum(r.get("new_editions",{}).get("added",0) for r in current.values())==105
    with pytest.raises(ValueError,match="Mixed or unknown"):
        sheets({**current,"cmu.edu":older["cmu.edu"]})


def test_release_14_workbook_separates_credits_from_exclusions_and_future_dates():
    book=sheets(by_school("reach14"))
    dated, log=book["逐项年版"],book["复核依据"]
    assert len(log)==244 and len(dated)==165
    rows=[dict(zip(dated[0],row,strict=True)) for row in dated[1:]]
    credit=[row for row in rows if row["核对版本"]=="reach14" and row["校方网址"]]
    assert len(credit)==122 and len({r["专业 ID"] for r in credit})==105
    assert len([r for r in rows if r["核对版本"]=="reach13"])==32
    assert len([r for r in rows if not r["校方网址"]])==10
    assert sum(r["材料学年或日期"]=="拟 2027 春" for r in credit)==3
    assert all(r["计入指标"] is None for r in (dict(zip(log[0],row,strict=True)) for row in log[1:])
               if r["读取方式"] in {"http_404","index"})
    assert all(r["核对说明"] for r in credit)
    assert all(r["材料学年或日期"] for r in credit)


def test_release_15_separates_rechecks_and_ordinal_plans():
    from .directory import RELEASES, followup, v14
    assert RELEASES["current"] is RELEASES["reach15"] is RELEASES[reach.VERSION] is reach
    assert RELEASES["reach14"] is RELEASES[v14.VERSION] is v14
    current, prior = by_school(), by_school("reach14")
    assert all(s["directory_version"]==reach.VERSION for s in current.values())
    assert {k for k in current if current[k]["counts"]!=prior[k]["counts"]}=={"usc.edu"}
    assert [sum(row["counts"][m] or 0 for row in current.values()) for m in METRICS]==[4323,3070,1416,1069,611]
    assert all("semester_check" not in p for s in prior.values() for p in s["programs"])
    totals=Counter()
    for s in current.values():
        totals.update(s.get("new_editions",{}))
    assert [totals[k] for k in ("reviewed","added","followup","newly_linked","semester_checks")]==[115,106,10,1,3]
    updates={p["id"]:p for s in current.values() for p in s["programs"]
             if p.get("edition",{}).get("batch")=="reach15"}
    assert updates.keys()==followup.index().keys()
    assert all(p["edition"]["review"]==followup.index()[pid]["review"] for pid,p in updates.items())
    target=updates[followup.usc.PID]
    assert flags(target)==[True,True,False,False,False]
    assert target["semester_check"]["fall"]["gap"]["minutes"]==10
    assert sum(bool(p["urls"]) for p in updates.values())==1
    assert len([p for p in updates.values() if p["edition"].get("reason")])==9


def test_release_15_workbook_preserves_all_observations_and_conditional_permissions():
    latest=sheets(by_school())
    prior=sheets(by_school("reach14"))
    assert "学期学分核对" not in prior and "秋季课号核查" not in prior
    assert len(latest["逐项年版"])==165 and len(latest["复核依据"])==254
    traces=latest["复核依据"]
    assert [r for r in traces if r[3]!="reach15"]==prior["复核依据"]
    assert len([r for r in traces if r[3]=="reach15" and r[-2]])==1
    terms=latest["学期学分核对"][1:]
    assert len(terms)==26 and Counter(r[-2] for r in terms)=={"相符":23,"差异待核":2,"在区间内":1}
    assert {r[2] for r in terms}=={"BArch","BSAS","BSA+IT"}
    rows=latest["秋季课号核查"][1:]
    assert len(rows)==21 and sum(bool(r[6]) for r in rows)==8
    assert all(r[9:12]==[None,None,None] for r in rows)
    assert {r[5] for r in rows if r[-1]}=={"ARCH 581","ARCH 521","ARCH 588"}
    assert all(len(row)==len(tab[0]) for tab in latest.values() for row in tab)
