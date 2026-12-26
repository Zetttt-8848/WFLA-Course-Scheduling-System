"""Validate source-version-specific UT Austin aggregates or recalculate from authorized files."""
from __future__ import annotations

import argparse
from pathlib import Path

from ..campus.protocol import digest
from ..campus.runner import read,save
from ..policies import austin,austin_notes

HERE=Path(__file__).parent
FILE=HERE/"occupancy.json"
ID="austin-occupancy-2026-12-26"


def source():
    a=austin.manifest()
    b=austin_notes.manifest()
    if a["pdf_sha256"]!=b["pdf_sha256"] or a["projection_sha256"]!=b["print_projection_sha256"]:
        raise ValueError("Mixed print editions")
    return dict(version=ID,school_id="utexas.edu",term="2026-fall",source=austin.SOURCE,guide=austin.GUIDE,
                calendar=austin.CALENDAR,terms=austin.TERMS,pdf=a["pdf_sha256"],pages=[1,a["pages"]],
                projection=a["projection_sha256"],notes=b["notes_sha256"],retrieved_utc=a["retrieved_utc"],
                rotation_source="university/policies/AUSTIN_ROTATION.md",unit="posted_component_or_dated_resource_minute",
                procedure="P82 print, P83 dated exceptions, P85 complementary phases, half-open site and label occupancy",
                status="print_only_assumed_dates_not_live_supply")


def build(projection,notes):
    from .holds import audit
    from .verify_holds import verify
    data=austin_notes.sections(projection,notes)
    results=audit(data)
    verify(data,results)
    return dict(source=source(),report=results,sha256=digest([source(),results]))


def load():
    snapshot=read(FILE)
    data=snapshot["report"]
    if source()!=snapshot["source"] or digest([source(),data])!=snapshot["sha256"]:
        raise ValueError("Invalid occupancy or edition")
    all_ug=data["census"]["ALL"]
    for key in ("numbers","components","located","dated","instructor_listed","basic","unresolved_calendar"):
        if all_ug[key]!=sum(counts[key] for name,counts in data["census"].items() if name!="ALL"):
            raise ValueError("Unit count mismatch")
    for branch in (data["label"],*data["room"].values()):
        times=branch["time"]
        if (not times["ug_multiple_minutes"]<=times["ug_union_minutes"]<=times["ug_gross_minutes"]
            or times["mixed_minutes"]>times["ug_union_minutes"]
            or branch["ug_with_cross_level_overlap"]>branch["ug_with_overlap"]):
            raise ValueError("Invalid overlap statistics")
    return data


def summary():
    data=load()
    room=data["room"]["calendar_week"]
    labels=data["label"]
    return dict(**data["census"]["ALL"],room_time=room["time"],
                shared_room_ug=room["ug_with_cross_level_overlap"],
                shared_label_ug=labels["ug_with_cross_level_overlap"],
                print_internal_overlap=len(data["internal"]),
                same_phase_statistics=room==data["room"]["meeting_index"],
                confirmed_complete_requests=None,confirmed_active_staff=None)


def progress_rows():
    yield dict(school_id="utexas.edu",term="2026-fall",scenario_id="print_dated_resource_coverage",
               run_id=ID,evidence_type="real_partial",status="reference_only",coverage=summary(),
               blocker="room_and_teaching_label_coincidence_not_authoritative_capacity_or_coverage",
               artifact_path="university/longhorn/occupancy.json")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--projection",type=Path)
    parser.add_argument("--notes",type=Path)
    parser.add_argument("--write",type=Path)
    args=parser.parse_args()
    if args.projection or args.notes or args.write:
        if not args.projection or not args.notes:
            parser.error("Both authorized projections are needed")
        data=build(args.projection,args.notes)
        if args.write:
            save(args.write,data)
        if FILE.exists() and data!=read(FILE):
            raise ValueError("Changed room or label statistics")
    print(summary() if FILE.exists() else data["sha256"])
