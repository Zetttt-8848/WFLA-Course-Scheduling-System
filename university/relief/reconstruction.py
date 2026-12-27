"""Cold reconstruction of effects and paired welfare for every reported branch."""
from __future__ import annotations

from ..campus.metrics import measure, METRICS
from ..campus.protocol import digest
from ..campus.runner import save
from ..campus.schema import check
from ..confirmation import publication
from .experiment import BRANCHES, verify_slot
from .inputs import arms, prepare, published
from .outcomes import baseline_welfare, comparison, verify_choice


def labels(groups):
    result = {}
    for g in groups:
        category = g["axis"]
        item = result.setdefault(category,dict(total=0,below=0,worst=g))
        item["total"] += 1
        item["below"] += int(not g["threshold_met"])
    return result


def report_details(state, selection, baseline, *, capped):
    review, report = verify_choice(state, selection,capped=capped)
    after = measure(state["changed"],review,daily=True)
    welfare = comparison(baseline,after)
    staff = {t:{k:after["instructor"]["people"][t][k]-old[k]
                for k in METRICS if old[k] is not None and after["instructor"]["people"][t][k] is not None}
             for t,old in baseline["instructor"]["people"].items()}
    full = dict(student_ids=sorted(after["student"]["active_ids"]),
                instructor_ids=sorted(after["instructor"]["active_ids"]),
                failures={u:r["reasons"] for u,r in review["outcomes"].items() if not r["complete"]},
                groups=review["groups"],group_peaks=after["groups"],welfare=welfare,staff=staff,
                individuals={k:after[k]["people"] for k in ("student","instructor")})
    return report, after, full


def short(record, after, details, previous):
    keys = ("K","N","incumbent_K","new_N","new_K","affected","recovered","newly_unserved",
            "overall","recovery","newcomers","edited","within_edits","open_count","candidate_sections",
            "teachers_used","additional_duty_minutes","extra_room_meetings","unused_duties",
            "required","required_met","first_choices","approved_alternatives","hard_violations")
    fields = {k:record[k] for k in keys}
    people = record["population"]
    fields.update(added=len(record["additional_opened"]), changed_students=len(people["updated"]),
                  spillover=len(people["undisturbed_but_changed"]),
                  staff_spillover=len(people["previously_unaffected_teachers"]),
                  affected_staff_measured=len(record["staff"]), group_counts=labels(details["groups"]),
                  missed_groups=sum(not u["threshold_met"] for u in details["groups"]),
                  newly_saved=len(set(people["recovered"])-previous),
                  lost_again=len(previous-set(people["recovered"])))
    for role in ("student","instructor"):
        r = details["welfare"][role]
        fields[role] = dict(matched_peak=r["matched"]["peak"],
                            all_peak=after[role]["all"]["peak"],
                            active_peak=after[role]["active"]["peak"],
                            p95=after[role]["all"]["peak"]["p95"],
                            active_p95=after[role]["active"]["peak"]["p95"],
                            paired=r["common"], lower=r["matched"]["peak"]["lower"],
                            higher=r["matched"]["peak"]["higher"],
                            delta_sum=r["matched"]["peak"]["difference"]["total"],
                            adjacent_higher=r["matched"]["adjacent_high"]["higher"],
                            workload_increased=r["matched"]["class_minutes"]["higher"],
                            longer_run=r["matched"]["longest_run"]["higher"],
                            more_gaps=r["matched"]["gap_minutes"]["higher"],
                            less_travel=r["matched"]["travel_minutes"]["lower"],
                            preference_losses=r["matched"]["preference_rate"]["worse"])
    return fields


def analyze(archive, directory=None):
    """Never recompute timestamps. Compare previous arms only after freezing the new candidate."""
    source = published()
    _, report = publication.contents()
    if directory is not None:
        directory.mkdir(parents=True,exist_ok=False)
    rows = []
    for i,(unit,entry) in enumerate(zip(arms(source[2]),archive["results"],strict=True)):
        if entry["error"] != "interrupted":
            verify_slot(entry,unit,source)
        context = prepare(source,unit)
        original = report["choices"][unit.unit]
        check(sorted(context["affected"])==sorted(original["affected_ids"]) and
              len(context["changed"]["students"])==original["N"] and
              len(context["entrants"])==original["new_N"], "Unmatched original cohort")
        previous = {v["arm"]:{k:v.get(k) for k in ("K","raw_recovered","new_K","changed_sections",
                    "within_change_limit","runtime_s","within_budget","status","newly_unserved")}
                    for v in report["arms"] if v["scenario_id"]==unit.unit}
        check(set(previous)=={"none","local","global"}, "Missing control")
        item = dict(name=unit.name,arm=unit.record(),cap=context["ceiling"],
                    N=original["N"],affected=len(context["affected"]),new_N=len(context["entrants"]),
                    elapsed_ns=entry.get("elapsed_ns"),peak_mib=entry.get("peak_mib"),
                    in_time=entry["within_budget"],error=entry["error"],pass_95=None,previous=previous,
                    required=original["required_unit"],branches={})
        rows.append(item)
        if entry["error"] is not None:
            continue
        contents = entry["response"]
        item["ceiling"] = {k:v for k,v in contents["ceiling"].items() if k not in BRANCHES}
        item["delivery"] = entry["receipt"]
        prior = baseline_welfare(context)
        decoded = {}
        full = {}
        for branch in BRANCHES:
            chosen = contents["proposed"][branch]
            review = contents["audits"][branch]
            offset = contents["ceiling"][branch]
            part = dict(status=review["status"],score_matched=review["exact"],bound=offset)
            item["branches"][branch] = part
            if chosen is None:
                if branch.endswith("entrants") and unit.treatment!="pair":
                    part["status"]="not_applicable"
                continue
            signature = digest(chosen["plan"])
            if signature not in decoded:
                decoded[signature] = report_details(context,chosen,prior,capped=branch.startswith("capped"))
            rec, after, details = decoded[signature]
            check(digest(rec) == digest(review["report"]),"Effects differ")
            part.update(short(rec,after,details,set(original["recovered_ids"])))
            part.update(plan=signature, details=digest(details), absolute_K_exact=review["absolute_K_exact"],
                        service=bool(entry["within_budget"] and rec["within_edits"] and rec["overall"]
                                     and rec["recovery"] is not False and rec["newly_unserved"]==0))
            full[signature] = details
        item["by_edits"] = contents["proposed"]["by_edits"]
        if directory is not None:
            save(directory/f"{i:03}.json", dict(summary=item, original=prior, results=full),pretty=True)
    return rows
