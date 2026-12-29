"""Separate the conditional model, changes, clearance gates and retained failures."""
from __future__ import annotations

from ...campus.runner import read
from ..linked_followup.report import save_csv
from .archive import RELEASE, quick, replay
from .panel import CFG


def fields(origin, arm, row):
    s, a, key = row["result"], row["attempt"], row["identity"]
    state = s["state"] if row["in_budget"] else "over_budget"
    return dict(
        case=origin.case, policy=origin.mode, prior_lectures=origin.pair, parent=origin.index,
        relinked_veto=key["former_veto"], proposal=arm.code, treatment=key["treatment"],
        monday_100a=1020 if arm.days == "W" else arm.a, monday_140=origin.control if arm.days == "W" else arm.m,
        wednesday_100a=arm.a, wednesday_140=arm.m, state=state, N=len(origin.roster),
        prior_conditional=sum(map(bool, origin.assignments)),
        conditional_K=s["conditional_K"] if row["in_budget"] else None,
        rooms=sum(a["veto"]["rooms"].values()), transfers=sum(a["veto"]["staff"].values()),
        wednesday_gap=s["gap"], crosses_buildings=s["crossing"], instructors_adverse=a["veto"]["staff_adverse"],
        instructor_guard=a["veto"]["staff_guard"], instructors_later=s["staff_later"],
        staff_extra_long_gaps=s["staff_long_gap_change"], weak_nonworsening=s["no_measured_loss"] if row["in_budget"] else None,
        **{name: s.get(name) for name in ("fixed_attendance", "fixed_guard", "no_option", "deficit",
                  "groups_below", "students_adverse", "students_later", "students_more_long_gaps",
                  "changed_students", "changed_discussions", "students_peak_p95", "staff_peak_p95")},
        engine_s=(a["flow"] or {}).get("engine_s"), elapsed_s=a["elapsed"], independent_s=row["audit_s"],
        peak_mib=row["peak_mib"], within_budget=row["in_budget"], authorized=None, K=None, pass_95=None)


def progress_rows():
    for origin, arm, row in quick(read(RELEASE)):
        record = fields(origin, arm, row)
        proposed = record["conditional_K"] is not None
        state = record["state"]
        yield dict(
            school_id=CFG["school_id"], term=CFG["term"], evidence_type=CFG["evidence_type"],
            scenario_id=f"{origin.case}-{origin.pair}-{arm.code}", run_id=CFG["version"]+"-"+origin.mode,
            N=record["N"], K=None, hard_violations=None, pass_95=None,
            student_load_p95=record["students_peak_p95"] if proposed else None,
            instructor_load_p95=record["staff_peak_p95"] if proposed else None,
            runtime_s=record["elapsed_s"], status="screened" if state in (
                 "room_overlap", "teaching_conflict", "teaching_guard") else "no_witness",
            blocker="provisional_staff_and_unapproved_meetings" if proposed else state,
            coverage={k: record[k] for k in ("parent", "relinked_veto", "treatment", "state", "prior_conditional",
                "conditional_K", "rooms", "transfers", "wednesday_gap", "crosses_buildings", "fixed_attendance",
                "fixed_guard", "no_option", "deficit", "groups_below", "students_adverse", "instructors_adverse",
                "changed_students", "changed_discussions", "weak_nonworsening", "within_budget")},
            artifact_path="university/berkeley/transfer_followup/results.json")


def export(archive, folder):
    folder.mkdir(parents=True, exist_ok=True)
    main, groups, pairs, cuts = [], [], [], []
    for origin, arm, row, detail in replay(archive):
        item = fields(origin, arm, row)
        main.append(item)
        index = {k: item[k] for k in ("parent", "proposal", "state", "within_budget")}
        if "cut" in detail:
            c = detail["cut"]
            cuts.append({**index, **c, "reachable": " ".join(c["reachable"])})
        for g in detail.get("groups", []):
            groups.append({**index, **g, "courses": " + ".join(g["courses"])})
        for population in ("teachers", "students"):
            for name, m in detail.get(population, {}).items():
                for point in ("before", "after", "delta"):
                    pairs.append(dict(**index, population=population, metric=name, phase=point,
                                      **m[point], better=m["better"], worse=m["worse"]))
    for name, rows in (("cases", main), ("groups", groups), ("paired", pairs), ("cuts", cuts)):
        save_csv(folder, name+".csv", rows)
        print(name, len(rows))
