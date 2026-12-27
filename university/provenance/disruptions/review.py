"""Reconcile event scopes, dates and measures without computing a recovery rate."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations import review as moves

HERE = Path(__file__).resolve().parent
FROZEN = "b5db38705e6923accd607cac5ce3b0ba84235b7ff84d05453b845485f7cf08bd"
QUALIFIERS = {
    "exact", "subset", "maximum", "at_most", "about", "greater_than", "at_least", "threshold",
    "reported", "planned", "confirmed_by", "conditional", "superseded",
}
require = moves.require


def load():
    return moves.read(HERE / "event_notes.json")


def _schools():
    root = HERE.parent.parent / "baseline"
    ranking, schools = moves.read(root / "ranking.json"), moves.read(root / "schools.json")
    cohort = {s["school_id"]: s["forward"] for s in ranking["ranks"]
              if s["forward"] <= ranking["threshold"]}
    require(all(s["forward"] == s["preps"] for s in ranking["ranks"]), "Rank controls changed")
    names = {s["domain"]: s["en"] for s in schools if s["domain"] in cohort and cohort[s["domain"]] == s["rank"]}
    require(names.keys() == cohort.keys(), "Project school mapping changed")
    return names


def check(data):
    names = _schools()
    require(len(data["screened_domains"]) == len(names) and set(data["screened_domains"]) == set(names),
            "Expected the project cohort with ties")
    links = set()
    dates = {"reported", "planned", "confirmed_by", "conditional", "superseded"}
    for case in data["events"].values():
        key = case["school_id"]
        require(key in names and re.fullmatch(r"\d{4}-(spring|summer|fall|winter)", case["term"]),
                "Unrecognized school or term")
        require(all(case.get(k) for k in ("observed", "limitation", "school_scope", "measures", "sources")),
                "Missing event context")
        for src in case["sources"]:
            url = src["url"]
            require(moves.official(key, url) and url not in links and src["locator"], "Unexpected reference")
            stamp = src["dated"]
            if stamp != "2019-spring":
                require(date.fromisoformat(stamp).isoformat() == stamp <= data["checked"], "Invalid source date")
            links.add(url)
        fields = set()
        for m in case["measures"]:
            require(set(m) == {"value", "unit", "source", "field", "qualifier"}, "Unknown measurement fields")
            require(m["qualifier"] in QUALIFIERS and m["unit"] and m["field"] not in fields,
                    "Duplicate or unqualified measurement")
            require(type(m["source"]) is int and 0 <= m["source"] < len(case["sources"]), "Missing citation")
            fields.add(m["field"])
            v = m["value"]
            if m["unit"] == "calendar date":
                require(isinstance(v, str) and date.fromisoformat(v).isoformat() == v
                        and v[:4] == case["term"][:4] and m["qualifier"] in dates, "Bad event date")
            else:
                require(type(v) is int and v > 0, "Expected a positive observation")
    require(digest(data) == FROZEN, "Unreviewed change to the event evidence")
    return names, links


def _value(case, key, unit, qualifier):
    row, = [x for x in case["measures"] if x["field"] == key]
    require(row["unit"] == unit and row["qualifier"] == qualifier, "Measurement basis changed")
    return row["value"]


def _elapsed(case, first, second):
    start = date.fromisoformat(_value(case, *first))
    end = date.fromisoformat(_value(case, *second))
    require(start <= end, "Unexpected event order")
    return (end - start).days


def contrasts(events):
    """Only use like-for-like units within an event. Retain date semantics."""
    duke = events["duke_west"]
    classes = _value(duke, "relocated", "classes", "exact")
    across = _value(duke, "east_to_west", "classes", "subset")
    require(0 <= across <= classes, "Campus subset exceeds relocated classes")
    return {
        "duke_east_to_west_classes": across, "duke_relocated_classes": classes,
        "duke_share_basis_points": (10000 * across) // classes,
        "bc_original_to_replacement_calendar_days": _elapsed(
            events["bc_snow"], ("original_day", "calendar date", "reported"),
            ("replacement_day", "calendar date", "reported")),
        "weaver_announced_restart_shift_calendar_days": _elapsed(
            events["weaver"], ("initial_return", "calendar date", "superseded"),
            ("revised_return", "calendar date", "planned")),
        "caltech_first_cancellation_to_mixed_return_calendar_days": _elapsed(
            events["eaton"], ("cancellation_start", "calendar date", "reported"),
            ("mixed_return", "calendar date", "reported")),
        "madison_notice_to_confirmation_calendar_days": _elapsed(
            events["madison_ecb"], ("closure_report", "calendar date", "reported"),
            ("return_confirmed_by", "calendar date", "confirmed_by")),
    }


def build():
    data = load()
    schools, links = check(data)
    cases = data["events"]
    moved = {r["school_id"] for r in moves.build()["rows"]}
    by_school = defaultdict(list)
    records = []
    for k, case in cases.items():
        sid = case["school_id"]
        by_school[sid].append(k)
        records.append(dict(case_id=k, **case, school=schools[sid], **moves.NONE))
    matrix = [dict(school_id=k, school=schools[k], contexts=by_school.get(k, []),
                   room_movement_evidence=k in moved, **moves.NONE) for k in schools]
    return dict(schema=data["schema"], checked=data["checked"], source_digest=FROZEN,
                evidence_type="real_partial", status="reference_only", matrix=matrix, cases=records,
                selected_campuses=len(by_school), selected_urls=len(links),
                campuses_including_movements=len(set(by_school) | moved),
                measurements=sum(len(r["measures"]) for r in records),
                qualifier_counts=dict(Counter(m["qualifier"] for r in records for m in r["measures"])),
                contrasts=contrasts(cases))


def progress_rows():
    report = build()
    for case in report["cases"]:
        yield dict(school_id=case["school_id"], term=case["term"], scenario_id="operational_context_" + case["case_id"],
                   run_id=report["schema"], coverage={"scope": case["school_scope"],
                   "sources": len(case["sources"]), "measures": case["measures"]},
                   evidence_type="real_partial", status="reference_only", **moves.NONE,
                   blocker="no_fixed_person_loss_and_recovery_cohort",
                   artifact_path="university/provenance/disruptions/README.md")
