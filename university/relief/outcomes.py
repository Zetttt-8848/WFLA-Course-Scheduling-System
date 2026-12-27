"""Compute audit and welfare from an exported joint schedule, independently of the search."""

from __future__ import annotations

from ..campus.audit import audit
from ..campus.metrics import METRICS, measure, paired
from ..campus.protocol import digest
from ..campus.schema import check
from .inputs import eligibility


def trial_gate(k, n):
    return 100*k >= 95*n if n else None


def verify_choice(state, selection, *, capped):
    plan = selection["plan"]
    doc = state["changed"]
    old = state["normal"]["open"]
    offered = plan["open"]
    original = state["normal"]["assignments"]
    check(set(plan["assignments"]) == set(original) | state["entrants"], "Altered demand")
    eligibility(state,plan)
    review = audit(doc,plan,affected=state["affected"])
    check(review["valid"] and review["hard_violations"] == 0, str(review.get("errors",[])[:3]))
    successful = {uid for uid,row in review["outcomes"].items() if row["complete"]}
    original_kept = state["intact"] & successful
    saved = state["affected"] & successful
    newly_kept = state["entrants"] & successful
    modified = {s for s in old.keys()|offered.keys() if old.get(s)!=offered.get(s)}
    intact_losses = state["intact"] - successful
    waste = sum(v["assigned"]==0 for v in review["occupancy"].values())
    score = [len(original_kept),len(saved),review["K"],-len(modified),-waste]
    check(score == selection["score"] and review["N"] == len(original)+len(state["entrants"])
          and review["K"] == len(original_kept)+len(saved)+len(newly_kept), "Incorrect projected counts")
    check(not capped or len(modified) <= state["ceiling"], "Edit limit bypassed")
    change = {key: [old.get(key),offered.get(key)] for key in sorted(modified)}
    # A change affects a person even if the printed class identifier is unchanged.
    updated = {u for u in original if original[u]!=plan["assignments"][u] or
               modified.intersection(state["before"]["outcomes"][u]["sections"])}
    moved = {t for t in review["taught"] if modified.intersection(
        state["before"]["taught"][t]+review["taught"][t])}
    extra_ids = sorted(offered.keys()-old.keys())
    extra_minutes = sum(b-a for k in extra_ids for day,a,b,*_ in review["events"][k])
    if extra_ids:
        check(extra_minutes == len(extra_ids)*120, "Partial late offering")
    hours = {}
    for employee, keys in review["taught"].items():
        if employee in moved or employee in state["staff"]:
            hours[employee] = dict(sections=keys, remaining=sum(
                b-a for key in keys for _,a,b,*_ in review["events"][key]))
    people = {k:sorted(ids) for k,ids in {
        "affected":state["affected"], "recovered":saved, "intact_losses":intact_losses,
        "new":state["entrants"], "new_served":newly_kept, "updated":updated,
        "undisturbed_but_changed":updated & state["intact"],
        "previously_unaffected_teachers":moved-state["staff"],
        "incomplete":set(plan["assignments"])-successful}.items()}
    count = {k:review[k] for k in ("K","N","hard_violations","required","required_met",
        "first_choices","approved_alternatives","candidate_sections","open_count","teachers_used")}
    return review, dict(**count, incumbent_K=review["K"]-len(newly_kept), new_N=len(state["entrants"]),
        new_K=len(newly_kept), affected=len(state["affected"]), recovered=len(saved),
        newly_unserved=len(intact_losses), overall=trial_gate(review["K"],review["N"]),
        recovery=trial_gate(len(saved),len(state["affected"])),
        newcomers=trial_gate(len(newly_kept),len(state["entrants"])), edited=len(modified),
        within_edits=len(modified)<=state["ceiling"], changes=change,
        additional_opened=extra_ids, additional_duty_minutes=extra_minutes,
        extra_room_meetings=sum(len(review["events"][s]) for s in extra_ids), staff=hours,
        unused_duties=waste, population=people, audit=digest(review), groups=digest(review["groups"]),
        pass_95=None)


def comparison(old, new):
    # Both schedules refer to the same remaining term, never a full term against one week.
    result = {}
    for role in ("student","instructor"):
        a,b = old[role], new[role]
        sample = (sorted(a["people"]) if role=="instructor"
                  else sorted(set(a["active_ids"]) & set(b["active_ids"])))
        check(set(sample) <= b["people"].keys(), "Welfare mismatch")
        result[role] = dict(common=len(sample), before_active=len(a["active_ids"]),
                            after_active=len(b["active_ids"]),
                            all_before=a["all"], all_after=b["all"],
                            matched={metric:paired(a["people"], b["people"], sample, metric)
                                     for metric in METRICS})
    return result


def baseline_welfare(state):
    """Project the original booking without the shock. Only history and future dates are changed."""
    from ..campus.horizon import remaining_term
    doc, plan = state["original"], state["normal"]
    remaining = remaining_term(doc,plan,state["event"]["cutoff"],state["before"])
    before = dict(plan,input_hash=digest(remaining))
    old = audit(remaining,before)
    check(old["valid"] and old["K"] == old["N"] == state["before"]["K"], "Invalid comparator")
    return measure(remaining,old)


def individual_loads(state, schedule, original):
    review, _ = verify_choice(state,schedule,capped=False)
    current = measure(state["changed"], review)
    return comparison(original,current)
