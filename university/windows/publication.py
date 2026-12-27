"""Verify archived receipts, incidence margins and person-level counts before releasing any row."""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
import json
from pathlib import Path
import zlib

from ..campus.protocol import digest
from ..campus.runner import read, save
from ..campus.schema import check
from ..relief.experiment import encode
from ..relief.outcomes import trial_gate
from .comparison import EXPERIMENT, analyze
from .experiment import HERE, VIEWS, load

INDEX = HERE / "effects.json"
TABLE = HERE / "RESULTS.md"
SUMMARY = "8cbec22b523cd093dbc83ca18fe9322e0bed941bc75094d88919b0d202c5138b"
LIMIT = 24_000_000


def verify(row, trial):
    packet = trial["response"]
    check(row["name"]==trial["name"] and row["policy"]==packet["policy"] and
          row["response"]==trial["receipt"] and row["control"]==packet["control"]
          and row["in_time"] is trial["in_time"] and row["peak_mib"]==trial["peak_mib"]
          and row["elapsed_ns"]==trial["elapsed_ns"] and row["pass_95"] is None
          and row["N"]==100+len(packet["new"]) and len(packet["new"])==row["new_N"]
          and row["affected"]==len(packet["affected"]) and len(packet["intact"])+row["affected"]==100
          and set(row["visits"])==set(VIEWS) and packet["cap"]==row["cap"],"Missing exposure")
    pop = row["exposure"]
    a,b = set(pop["original"]),set(pop["current"])
    check(sorted(b)==packet["affected"] and len(a)==row["control_affected"] and
          sorted(a-b)==pop["prevented"] and sorted(b-a)==pop["newly_injured"]
          and sorted(a&b)==pop["both"] and sorted(set(packet["intact"])-a)==pop["neither"],
          "Prevention cannot be scored as recovery")
    for key, branch in row["visits"].items():
        ref = packet["audits"][key]
        plan = packet["proposed"][key]
        check(branch["solver"]==plan["status"] and branch["status"]==ref["status"]
              and branch["bound"]==packet["ceiling"][key] and branch["terminal"] is ref["matched"]
              and branch["total_exact"] is ref["absolute"],"Optimizer receipt changed")
        report=ref["report"]
        if report is None:
            check(key=="capped" and branch["bound"] is None and
                  not ({"K","service","recovered","newly_unserved","student","hard_violations"}
                       & branch.keys()) and branch["paired"] is None and branch["solver"]=="INFEASIBLE"
                  and row["cap"]<packet["ceiling"]["floor"],"No plan credited")
            continue
        check(branch["plan"]==digest(plan["chosen"]["plan"]) and all(
              report[k]==branch[k] for k in report.keys()&branch.keys() if k!="staff")
              and branch["N"]==row["N"] and branch["K"]==100-branch["affected"]+branch["recovered"]
                    -branch["newly_unserved"]+branch["new_K"] and branch["hard_violations"]==0
              and branch["student"]["paired"]==branch["incumbent_K"]
              and branch["instructor"]["paired"]==11 and branch["K"]==branch["bound"]["upper"],
              "Unreconciled people or unmatched comparator")
        for label,num,den in (("overall","K","N"),("recovery","recovered","affected"),
                              ("newcomers","new_K","new_N")):
            check(branch[label] is trial_gate(branch[num],branch[den]),"Incorrect threshold")
        finite = branch["proof"]
        cut = finite["hall"]
        check(sum(finite["forced"].values())==packet["ceiling"]["floor"]
              and finite["original"] == -branch["bound"]["best"][3]
              and finite["edit_floor"]==branch["edited"]==finite["original"]+cut["deficiency"]
              and len(cut["slots"])+cut["deficiency"]==len(cut["obligations"]) and branch["minimum_edits"],
              "Unmatched edit bound")
        groups = branch["group_table"]
        check(digest(groups)==report["groups"] and all(g["threshold_met"] is trial_gate(g["K"],g["N"])
              for g in groups) and sum(not g["threshold_met"] for g in groups)==branch["missed_groups"],
              "Subgroups changed")
        paired = branch["paired"]
        if paired is not None:
            lost,gained = set(paired["lost"]),set(paired["gained"])
            failed = set(report["population"]["incomplete"])
            check(branch["K"] - branch["control"]["K"] == len(gained)-len(lost)
                  and gained.isdisjoint(failed) and lost==failed-set(paired["both_missed"])
                  and sorted(a-failed)==paired["previous_affected_but_now_served"]
                  and len(paired["both_served"])==branch["K"]-len(gained)
                  and branch["welfare"]["student"]["common"]==len(paired["both_served"]),
                  "Paired outcomes changed")
        else:
            check(branch["control"]["K"] is None and branch["welfare"] is None,
                  "A missing comparator cannot support a paired score")
        fits = branch["edited"] <= row["cap"]
        expected = bool(row["in_time"] and fits and branch["overall"]
                        and branch["recovery"] is not False and not branch["newly_unserved"])
        check((key!="capped" or fits) and fits is branch["within_edits"] and
              expected is branch["service"] and branch["group_service"] is
              (expected and branch["newcomers"] is not False and not branch["missed_groups"]),
              "Timing, subgroup or edit guard changed")


def confirm(summary, observed):
    check(digest(observed)==EXPERIMENT==summary["archive"] and summary["evidence_type"]=="synthetic"
          and summary["pass_95"] is None and summary["opening"]==digest(observed["initial"])
          and digest(summary)==SUMMARY and len(summary["rows"])==112, "Snapshot drift")
    for row,trial in zip(summary["rows"],observed["results"],strict=True):
        verify(row,trial)
    return summary


def decode(path=INDEX):
    check(path.stat().st_size < LIMIT,"Unrecognized summary size")
    wrapper = read(path)
    check(wrapper["sha256"]==SUMMARY and wrapper["evidence"]==EXPERIMENT
          and wrapper["evidence_type"]=="synthetic" and wrapper["pass_95"] is None, "Changed release")
    inflater = zlib.decompressobj()
    data = inflater.decompress(b64decode(wrapper["body"],validate=True),LIMIT)
    check(inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail
          and 0<len(data)<LIMIT, "Invalid compression")
    summary=json.loads(data)
    check(encode(summary)==data and digest(summary)==SUMMARY,"Summary checksum differs")
    return summary


def pack(data, path=INDEX):
    buf = encode(data)
    check(len(buf)<LIMIT and digest(data)==SUMMARY and not path.exists(),"Review this snapshot first")
    save(path,dict(sha256=SUMMARY,evidence=EXPERIMENT,evidence_type="synthetic",pass_95=None,
                   body=b64encode(zlib.compress(buf,9)).decode("ascii")))
    check(decode(path)==data,"Encoding failed")

def progress_rows():
    observed = load()
    summary = confirm(decode(),observed)
    for r in summary["rows"]:
        policy=r["policy"]
        for view in VIEWS:
            item = r["visits"][view]
            tag = "late" if policy["late_pair"] else "fixed"
            record = {k:item.get(k) for k in ("service","group_service","overall","recovery","newcomers",
                "edited","within_edits","total_exact","minimum_edits","open_count","candidate_sections",
                "teachers_used","required","required_met","first_choices","approved_alternatives",
                "incumbent_K","new_K","missed_groups","additional_duty_minutes","staff_spillover",
                "spillover","solver","status")}
            record.update(cap=r["cap"], peak_mib=r["peak_mib"], delivery=r["response"], new_N=r["new_N"],
                          old_affected=r["control_affected"], prevented=len(r["exposure"]["prevented"]),
                          now_affected=len(r["exposure"]["newly_injured"]), control=r["control"],
                          scope=view, within_budget=r["in_time"], required_case=r["required"])
            state = ("no_schedule_by_bound" if item["status"]=="no_schedule_by_bound"
                     else "timeout" if not r["in_time"] else "diagnostic" if view=="unrestricted"
                     else "observed_only" if item["service"] else "below_threshold")
            yield dict(school_id="contingency.example",term="2026-fall",scenario_id=policy["unit"],
                       run_id=".".join(("approved-windows-1",policy["rooms"],policy["start"],tag,view)),
                       evidence_type="synthetic",coverage=record,N=r["N"],K=item.get("K"),
                       hard_violations=item.get("hard_violations"),pass_95=None,
                       student_load_p95=item.get("student",{}).get("p95"),
                       instructor_load_p95=item.get("instructor",{}).get("p95"),
                       affected=r["affected"],recovered=item.get("recovered"),
                       newly_unserved=item.get("newly_unserved"),runtime_s=r["elapsed_ns"]/1e9,
                       status=state,blocker="synthetic_policy_comparison_only",
                       artifact_path="university/windows/dispatch.json")


def main():
    from .results import render
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay",action="store_true",help="Audit every plan and recompute the analysis")
    parser.add_argument("--out",type=Path,help="New directory for full individual and paired effects")
    parser.add_argument("--install",action="store_true",help="Create an absent, digest-verified release")
    args=parser.parse_args()
    data=load()
    packet=analyze(data,args.out) if args.replay or args.out or args.install else decode()
    confirm(packet,data)
    if args.install and not INDEX.exists():
        pack(packet)
    check(packet==decode(), "Different reconstruction")
    table=render(packet,data)
    if args.install and not TABLE.exists():
        TABLE.write_text(table,encoding="utf8",newline="\n")
    check(TABLE.read_text("utf8")==table,"Report does not match recorded outcomes")
    if args.out:
        save(args.out/"index.json",packet,pretty=True)
    print(digest(packet),len(packet["rows"]),"policy cases verified")


if __name__ == "__main__":
    main()
