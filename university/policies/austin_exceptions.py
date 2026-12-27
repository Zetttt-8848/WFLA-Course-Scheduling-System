"""P98. UT UGS Fall 2026: dated cancellations, new clocks, alternate meeting sites."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json

from . import austin, austin_neuro, austin_revisions

ROOT = austin_revisions.ROOT
# All sets transcribed from the public index, never expand an unspecified range.
A = ("67700", "67705", "67710", "67715", "67720", "67725")
B = ("68050", "68055", "68060", "68065", "68070", "68075", "68080", "68085", "68090")
C = ("68095", "68100", "68105", "68110", "68115", "68120", "68125", "68130", "68135")
D = ("68290", "68295", "68300")
E = ("69000", "69005")
F = ("69010", "69015", "69020")
OMISSIONS = (
    (("67385",), "17371293", 5, 1, ("09-03",)),
    (("67525",), "17364072", 5, 1, ("10-29",)),
    (("67565",), "17724607", 3, 1, ("11-03",)),
    (A, "17361755", 10, 2, ("08-28",)),
    (A, "17361755", 11, 1, ("09-28",)),
    (A, "17361755", 12, 2, ("11-20",)),
    (B, "17370572", 3, 2, ("08-24",)),
    (C, "17361525", 3, 1, ("10-09",)),
    (C, "17361525", 4, 1, ("11-20",)),
    (D, "17374774", 8, 1, ("09-03",)),
    (E, "17370884", 9, 1, ("09-14",)),
    (E, "17370884", 10, 1, ("09-28", "10-19", "11-02", "11-04")),
    (E, "17370884", 11, 1, ("11-30",)),
    (E, "17370884", 11, 2, ("11-20",)),
    (F, "17375543", 10, 2, ("09-08",)),
)
# Lecture clock/source slots only. No propagation of old locations to changed times.
REVISED = (
    (("67480",), "17386645", "TR 09:30 11:00 CAL 419", "MW 08:30 10:00 GDC 2.502", None),
    (("67535",), "17401178", "MWF 11:00 12:00 RLP 1.108", "MW 11:00 12:00 RLP 4.102", None),
    (E, "17370884", "MW 11:00 12:00 BUR 130", "MW 09:00 10:00 BUR 112", "09:50"),
    (("67565",), "17724607", "TR 09:30 11:00 RLP 0.120", "TR 11:00 12:30 - -", None),
    (A, "17361755", "MW 15:00 16:00 UTC 4.110", "MW 16:00 17:00 - -", None),
)


def omissions():
    for ids, doc, page, index, dates in OMISSIONS:
        for u in ids:
            for md in dates:
                yield dict(unique=u, component=index, date="2026-"+md, source=ROOT+doc+"/", page=page)


def revised():
    for ids, doc, old, new, contact_end in REVISED:
        for u in ids:
            yield dict(unique=u, source=ROOT+doc+"/", page=1, old=old.split(),
                       new=[None if x == "-" else x for x in new.split()], contact_end=contact_end,
                       asynchronous_fridays=u == "67535", old_room_reconfirmed=None)


def exceptions():
    """One-day locations replace only those days. Early arrival is a student constraint."""
    sites = (
        ("67480", "09-23", "RLP", "4.102", None, None, "17386645", 2),
        ("67480", "09-30", None, None, None, "Blanton Museum entrance", "17386645", 2),
        ("67480", "10-21", None, None, "08:25", "PCL Learning Lab 2", "17386645", 2),
        ("67535", "10-14", None, None, "10:50", "field trip", "17401178", 5),
        ("67565", "10-08", "MEZ", "1.306", None, None, "17724607", 3),
    )
    for u, md, bldg, room, early, note, doc, page in sites:
        yield dict(unique=u, component=1, date="2026-"+md, building=bldg, room=room,
                   arrival=early, site_note=note, return_time=None, source=ROOT+doc+"/", page=page)


def _lookup(rows, docs):
    target = {e["unique"]: e["source"] for group in (omissions(), revised(), exceptions()) for e in group}
    links = {r["unique"]: r for r in docs}
    printed = {r["unique"]: r for r in rows}
    if len(printed) != len(rows):
        raise ValueError("Duplicate print rows")
    for u, url in target.items():
        if u not in links or u not in printed:
            raise ValueError("Missing UGS number")
        q = links[u]
        if (q["term"] != "2026-fall" or q["course"] not in ("UGS 302", "UGS 303")
                or q["url"] != url or q["course"] != printed[u]["course"]):
            raise ValueError("Changed UGS identifiers")
    return target


def overlay(rows, docs, *, clocks):
    """Select explicit cancellation-only or later clock scenario. Use dated() for site exceptions."""
    if clocks not in ("print", "syllabus"):
        raise ValueError("Choose print or syllabus")
    rows = list(rows)
    target = _lookup(rows, docs)
    updated = {r["unique"]: deepcopy(r) for r in rows if r["unique"] in target}
    if clocks == "syllabus":
        for edit in revised():
            u = edit["unique"]
            r = updated[u]
            main = r["meetings"][0]
            keys = ("days", "start", "end", "building", "room")
            if [main[k] for k in keys] != edit["old"]:
                raise ValueError("Check original UGS times")
            main.update(zip(keys, edit["new"]))
            main.update(document=edit["source"], document_page=1,
                        contact_end=edit["contact_end"], staffing_reconfirmed=None)
            main["dates"] = austin.regular_dates(main["days"])
            if "candidate_dates" in main:
                main["candidate_dates"] = list(main["dates"])
            if u in E:
                r["meetings"][1]["contact_end"] = "08:50" if u == "69000" else "09:50"
            r["weekly_delivery_change"] = edit
    for e in omissions():
        m = updated[e["unique"]]["meetings"][e["component"]-1]
        for key in ("dates", "candidate_dates"):
            if key in m:
                if not m[key] or e["date"] not in m[key]:
                    raise ValueError("Calendar changed or exception already applied")
                m[key] = [t for t in m[key] if t != e["date"]]
        m.setdefault("omissions", []).append(e)
    if clocks == "syllabus":
        for e in exceptions():
            m = updated[e["unique"]]["meetings"][e["component"]-1]
            if e["date"] not in m["dates"]:
                raise ValueError("Exception outside date set")
            m.setdefault("date_exceptions", []).append(e)
    for r in updated.values():
        for m in r["meetings"]:
            if "omissions" in m or "date_exceptions" in m or "document" in m:
                m["date_basis"] = "ugs_document_scenario"
                if "candidate_dates" in m:
                    m["candidate_basis"] = "ugs_document_scenario"
        r.update(internal_overlap=list(austin_neuro.conflicts(r)), change_authorized=None,
                 missing_locations=[m["index"] for m in r["meetings"] if not m["room"]])
    return [updated.get(r["unique"], r) for r in rows]


def dated(row):
    """Expand ONE scenario row and apply location exceptions before any resource checks."""
    for m in row["meetings"]:
        special = {s["date"]: s for s in m.get("date_exceptions", [])}
        for day in m.get("candidate_dates", m.get("dates")) or ():
            x = special.get(day)
            yield dict(unique=row["unique"], index=m["index"], date=day, start=m["start"], end=m["end"],
                       student_start=x["arrival"] if x and x["arrival"] else m["start"],
                       contact_end=m.get("contact_end"), exception=x,
                       building=x["building"] if x else m["building"], room=x["room"] if x else m["room"],
                       site_confirmed_for_all_dates=None)


def summary():
    e = list(omissions())
    return dict(affected_numbers=len({r["unique"] for r in (*e, *revised())}),
                omitted_number_dates=len(e), by_component=dict(Counter(str(r["component"]) for r in e)),
                weekly_edits=len(list(revised())), weekly_sites_unconfirmed=sum(not r["new"][3] for r in revised()),
                site_exceptions=len(list(exceptions())), confirmed_room_release=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_ugs_date_exceptions",
               run_id="austin-exceptions-p98-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_EXCEPTIONS.md", status="reference_only",
               blocker="time_changes_lacking_room_confirmation_and_ambiguous_cancellations", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
