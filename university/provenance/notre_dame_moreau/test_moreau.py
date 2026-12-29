"""Offline evidence checks and adversarial round trips. No enrollment data or network."""
from __future__ import annotations

from copy import deepcopy
import json

import pytest

from . import audit, pilot, report, review, routing, supplement
from .extension import assemble


@pytest.fixture(scope="module")
def snapshot():
    return assemble()


@pytest.fixture(scope="module")
def sources(snapshot):
    return snapshot["base"]["sources"]


def test_independent_reconstruction(snapshot):
    assert audit.verify(snapshot) == dict(sections=122,events=145,pairs=17690,
                                          overlaps=425,occupied_minutes=24495,pass_95=None)
    stats = snapshot["base"]["sections"]
    assert (stats["meetings"],stats["minutes"],stats["peak_concurrent"]) == (1342,100650,14)
    assert stats["peak_clocks"] == [["M","15:30","16:45"]]
    assert sum(v["agreed"] for v in snapshot["sections"]) == 117
    assert [v["section"] for v in snapshot["sections"] if not v["agreed"]] == [20,21,22,69,70]
    assert len({(r["section"],r["topic"],r["choice"]) for r in snapshot["conflicts"]}) == 425


def test_release_round_trip(snapshot,tmp_path):
    out = report.tabs(snapshot)
    out["README.md"] = report.compose(snapshot,json.loads(out["checks.json"]))
    report.compare(out)
    sub = tmp_path/"proof"
    report.write(out,sub)
    with pytest.raises(FileExistsError):
        report.write(out,sub)
    with (sub/"sections.jsonl").open("a",encoding="utf-8") as stream:
        stream.write("{}\n")
    with pytest.raises(ValueError):
        report.compare(out,sub)
    def records(label):
        return [json.loads(line) for line in out[label].splitlines()]
    sources = records("sources.jsonl")
    assert len(sources)==48 and len(set(v["url"] for v in sources))==48
    assert [v["key"] for v in sources if v["method"]=="indexed_only"] == ["theatre_listing"]
    activities = {(r["topic"],r["choice"]):r for r in records("activities.jsonl")}
    sections = {r["section"]:r for r in records("sections.jsonl")}
    assert len(activities) == 147 and len(sections)==122
    assert len(records("pilot_rows.jsonl")) == 17
    for row in records("clashes.jsonl"):
        assert row["day"] == activities[row["topic"],row["choice"]]["day"]
        assert row["day"] == sections[row["section"]]["days"][row["session"]-1]
    check = json.loads(out["checks.json"])
    assert check["evidence_type"] == "real_partial" and check["holdout_eligible"] is False
    for key in ("available_seats","validated_assignments","K","N","hard_violations","pass_95"):
        assert check[key] is None


def test_separate_denominators(snapshot):
    timing=snapshot["base"]["timing"]
    assert timing["fixed_nonoverlap_pairs"]==10404
    assert timing["distinct_topic_fixed_pairs"]==8575
    assert timing["ranges"]["pairs_excluding_title_discrepancy"]==[6994,8100]
    assert timing["ranges"]["pairs_with_recommended_early_event"]==[5022,5976]
    assert timing["ranges"]["distinct_topic_pairs"]==[7318,8483]
    assert timing["ranges"]["pairs_allowing_topic_repeat"]==[8879,10260]
    assert timing["ranges"]["overlaps"]==[1,11]
    assert timing["volunteer_slots"]==53
    assert timing["section_volunteer_pairs"] == 6466
    assert timing["end_after_class_starts"]==1067
    assert timing["predeadline_with_overlap"]==136
    assert timing["predeadline_no_overlap"]==5263
    assert timing["predeadline_walk_sensitivity"]==5025
    assert timing["section_volunteer_pairs"] == (timing["end_after_class_starts"]
            + timing["predeadline_with_overlap"] + timing["predeadline_no_overlap"])
    v=snapshot["timing_variants"]
    assert (v["volunteer_earlier_day"],v["volunteer_same_day"]) == (5249,14)
    assert (v["signature_sameday"],v["signature_shortest_gap"]) == (25,40)
    assert v["retreat_sameday_sections"]==13 and v["peer_buffer_additional_overlaps"]==138
    assert [r["section"] for r in v["by_section"] if r["drop_in_no_overlap"]==3] == [5,44,100]
    detail=snapshot["base"]["events"]
    assert {n["event"] for n in detail["exceptions"]} == {1,14,20,21,25}
    assert {n["event"] for n in detail["details"] if n["nominal_subtotal"] is None} == {1,13,18,21}
    assert detail["nominal_by_population"] == {"first_year_students":1070,"students":2880,"attendees":460}
    assert detail["details"][24]["nominal_subtotal"] == 250


def test_three_sets_no_omission(sources):
    disputed={"01":[],"02":[20,21,22],"03":[69,70],"04":[69,70],"05":[]}
    for key,group in zip(disputed,sources["groups"],strict=True):
        r = routing.screen_route(sources,"first_year_degree",tag=key,member=group["members"][0])
        assert r["disputed_candidates"] == disputed[key]
        assert sorted(r["outside"]+r["disputed_candidates"]+r["agreed_candidates"]) == list(range(1,123))
        assert not r["blocked"]
        assert all(r[k] is None for k in ("booking","available_seats","final_eligibility"))
    assert routing.tag_for_member(sources,None) is None
    assert routing.tag_for_member(sources,"unlisted") is None


@pytest.mark.parametrize("kind,key,member,expected",[
    ("first_year_degree",None,None,"check_preassigned_tag"),
    ("first_year_degree","1",None,"check_preassigned_tag"),
    ("first_year_degree","03","Walsh Hall","check_membership"),
    ("first_year_degree","01","unlisted","check_membership"),
    ("first_year_degree","04","Holy Cross Gateway program","check_admission_with_partner"),
    ("degree_seeking_transfer","01",None,"transfer_exemption"),
    ("formal_cooperative_transfer","04",None,"check_cooperative_agreement"),
    ("holy_cross_gateway_first_year","02",None,"check_partner_tag"),
    ("holy_cross_gateway_first_year","04","Dillon Hall","check_admission_with_partner"),
    ("unresolved","04",None,"unknown_admission"),
])
def test_reviews_do_not_authorize(sources,kind,key,member,expected):
    row=routing.screen_route(sources,kind,tag=key,member=member)
    assert row["screening"]==expected
    assert not row["agreed_candidates"] and row["final_eligibility"] is None


def test_single_date_and_buffer(sources):
    def blocks(*dates,pad=0):
        answer=routing.screen_route(sources,"first_year_degree",tag="02",
                                    commitments=dates,gap_minutes=pad)
        return {k["section"]:k["commitments"] for k in answer["blocked"]}
    assert 23 in blocks(["2026-09-07","08:15","08:16"])
    assert 23 not in blocks(["2026-10-19","08:15","08:16"])
    assert 23 not in blocks(["2026-11-16","08:15","08:16"])
    just_between=["2026-08-24","09:15","09:30"]
    assert not blocks(just_between)
    assert {23,24} <= blocks(just_between,pad=1).keys()
    assert blocks(["2026-08-24","08:00","09:15"],just_between,
                  ["2026-11-09","09:14","09:15"])[23] == [1,3]
    assert 20 in blocks(["2026-08-28","11:30","11:31"])


@pytest.mark.parametrize("triplet",[
    ["20260824","10:05","10:15"],["2026-08-24","09:05","09:05"],
    ["2026-08-24","11:00","10:00"],["2026-08-24","00:00","24:00"],
    ["2026-08-24","10:30"],["2026-09-31","09:05","10:05"],
])
def test_bad_commitment(sources,triplet):
    with pytest.raises(ValueError):
        routing.screen_route(sources,"first_year_degree",tag="02",commitments=[triplet])


@pytest.mark.parametrize("pad",[-1,1440,True,10.5,None])
def test_bad_buffer(sources,pad):
    with pytest.raises(ValueError):
        routing.screen_route(sources,"first_year_degree",tag="02",gap_minutes=pad)


def test_writing(snapshot):
    unknown,ordinary,advanced = snapshot["writing"]
    assert unknown["second"] is None
    assert ordinary["second"]["one_of"] == ["WR 13100","WR 13200","WR 13300","WR 13500"]
    assert ordinary["second"]["first_year_required"] and ordinary["known_order"]=="either_order"
    assert advanced["second"] == {"attribute":"WRIT","first_year_required":False}
    assert ordinary["second"]["dated_outside_minutes"] is None
    with pytest.raises(ValueError):
        routing.writing_rules(snapshot["extra"],advanced_writing_credit=1)


def test_route_examples_require_activity(sources):
    result=review.credit_route(sources,(14,),signature_conflict=True)
    assert result["remaining_units"]==1 and result["signature"]=="check_conflict"
    assert result["final_credit"] is None
    assert review.credit_route(sources,(1,14))["remaining_units"]==0
    assert review.credit_route(sources,(1,13))["called_path"]=="independent"
    assert review.credit_route(sources,(1,13),called_assignment=True)["called_path"]=="associated_assignment"
    assert review.credit_route(sources,(1,18))["called_path"]=="volunteer"
    for vector,flags in (((1,1),{}),((1,7),{"called_assignment":True}),((True,),{}),
                         ((1,),{"signature_conflict":True}),((29,),{}),((1,),{"called_assignment":0})):
        with pytest.raises(ValueError):
            review.credit_route(sources,vector,**flags)


@pytest.mark.parametrize("path,replacement",[
    (("K",),0),
    (("base","pass_95"),True),
    (("base","available_seats"),2399),
    (("base","holdout_eligible"),True),
    (("base","sections","due_by_section",1,"letter"),"2026-12-31"),
    (("base","events","details",12,"nominal_subtotal"),400),
    (("base","timing","section_screens",6,"overlaps"),0),
    (("base","conditional_examples","conflict","remaining_units"),0),
    (("sections",19,"agreed"),True),
    (("conflicts",0,"minutes"),0),
    (("timing_variants","theatre_venue_finish"),"23:00"),
    (("routes","holy_cross_gateway_first_year","booking"),"confirmed"),
    (("pilot","rows",8,"crn"),"00000"),
    (("writing",2,"second","first_year_required"),True),
])
def test_reject_modified_results(snapshot,path,replacement):
    tampered=deepcopy(snapshot)
    cursor=tampered
    for key in path[:-1]:
        cursor=cursor[key]
    assert cursor[path[-1]] != replacement
    cursor[path[-1]]=replacement
    with pytest.raises(ValueError):
        audit.verify(tampered)


@pytest.mark.parametrize("path,value",[
    (("groups",0,"rows",1,0),1),
    (("groups",1,"tag"),"01"),
    (("groups",2,"rows",1,3),"16:44"),
    (("groups",3,"members",0),"Walsh Hall"),
    (("week_starts",2),"2026-09-08"),
    (("week_starts",8),"2026-10-19"),
    (("weekly_minutes",),70),
])
def test_changed_section_source(sources,path,value):
    damaged=deepcopy(sources)
    cursor=damaged
    for key in path[:-1]:
        cursor=cursor[key]
    cursor[path[-1]]=value
    with pytest.raises(ValueError):
        review.build_groups(damaged)


def test_pilot_conflicts(snapshot):
    table=snapshot["pilot"]
    assert table["displayed"]==17 and table["restricted"]==13
    assert table["disputed_positions"]==[9,13,14,17]
    assert [r["section"] for r in table["rows"] if r["intended"]=="engineering"] == ["15","17"]
    p=pilot.pilot_data()
    assert pilot.cohort_condition(p,"open",{})=="condition_met"
    assert pilot.cohort_condition(p,"engineering",{})=="condition_met"
    assert pilot.cohort_condition(p,"mendoza",{})=="review"
    assert pilot.cohort_condition(p,"mendoza",{"in_mendoza":False})=="outside_cohort"
    assert pilot.cohort_condition(p,"science",{"in_science":True})=="condition_met"
    assert pilot.cohort_condition(p,"languages",{"study_abroad_rome":True})=="review"
    assert pilot.cohort_condition(p,"languages",{"study_abroad_rome":True,"rome_approval":True})=="condition_met"
    assert pilot.cohort_condition(p,"languages",{"italian_minor":True})=="condition_met"
    assert pilot.cohort_condition(p,"stanford",{"stanford_5_or_more_semesters":False})=="outside_cohort"
    assert pilot.cohort_condition(p,"stanford",{"stanford_5_or_more_semesters":True})=="review"
    assert pilot.cohort_condition(p,"theology",{"theology_major":True,"special_application":True})=="review"
    assert pilot.cohort_condition(p,"breen_phillips",{"breen_phillips_former":True})=="condition_met"
    for flag in ({"theology_major":1},{"permission":True},{"in_science":"yes"}):
        with pytest.raises(ValueError):
            pilot.cohort_condition(p,"science",flag)


def test_optional_live_parser_without_network():
    from . import replay

    assert replay.normalize(" a  – b ") == "a - b"
    assert replay.visible(b"<script>alert()</script> A <p>B</p>")=="A B"
    assert replay.parse_span("12-1pm")==["12:00","13:00"]
    assert replay.parse_span("11am-12pm")==["11:00","12:00"]
    assert replay.parse_span("7:30p")==["19:30",None]
    assert replay.parse_span("7:30p",60)==["19:30","20:30"]
    assert replay.convert("12am",None)==0
    assert replay.dates("Thursday, Oct 29 | 7:30p",20)==[["2026-10-29","19:30",None]]
    assert replay.limits("Registration is limited to 200 students.",13)==(200,"students","unspecified_two_dates")
    with pytest.raises(ValueError):
        replay.dates("Friday, Oct 29 | 7:30p",20)
    with pytest.raises(ValueError):
        replay.parse_span("7:30-8:30")
    with pytest.raises(ValueError):
        replay.convert("12:60pm",None)
    assert pilot.listed("MOR 40101-05 (team) CRN: 00001") == [("05","00001")]
    with pytest.raises(ValueError):
        pilot.listed("MOR 40101-05 (team) CRN: 1")
    assert supplement.role(" Associate  professor and director ")=="associate"
    assert supplement.role("assistant Professor emerita")=="emeritus_wording"
    assert supplement.role("assistant professor and associate professor")=="multiple_ranks"
    assert supplement.role("assistant director")=="other_title"
    assert supplement.role("professorial fellow")=="other_title"


def test_progress_row(snapshot):
    row,=review.progress_rows()
    assert row["artifact_path"]=="university/provenance/notre_dame_moreau/README.md"
    assert row["school_id"]=="nd.edu" and row["term"]=="Fall 2026"
    assert row["status"]=="reference_only" and row["evidence_type"]=="real_partial"
    assert all(row[k] is None for k in review.NONE)
    assert row["coverage"]["printed_sections"]==122
    assert row["coverage"]["contested_section_labels"]==5
    assert row["coverage"]["faculty_directory_cards"]==127
    assert row["coverage"]["peer_directory_cards"]==123
    assert row["coverage"]["reported_faculty_and_staff"]==129
    assert row["coverage"]["compared_section_event_pairs"]==17690
