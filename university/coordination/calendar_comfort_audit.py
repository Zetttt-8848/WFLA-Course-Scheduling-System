"""Independent finite walk and dated checks for prepublication multi-person exchanges."""
from __future__ import annotations

from collections import Counter
from fractions import Fraction
from itertools import product
from math import prod

from ..campus import metrics, rest
from ..campus.audit import _calendar, _expand, audit
from ..campus.protocol import digest
from . import calendar_comfort as method, new_offerings_audit, physical_changes
from .oracle import require

DATED_COST = ("intensity_minutes", "adjacent_high", "high_same_day", "longest_run", "missed_meals",
              "long_gaps", "gap_minutes", "fragmented_gaps", "early", "late", "unpopular",
              "travel_minutes", "building_changes", "campus_changes", "violated_preferences")
DATED_GAIN = ("meal_window", "prep_window")


def setbacks(before, after):
    for role in method.ROLES:
        a, b = before[role], after[role]
        require(a["active_ids"] == b["active_ids"] and a["people"].keys() == b["people"].keys(),
                "The original comparison roster changed")
        for uid, x in a["people"].items():
            y = b["people"][uid]
            if (x["meetings"], x["class_minutes"]) != (y["meetings"], y["class_minutes"]):
                yield role, uid, "contact"
            for key in dict.fromkeys((*rest.CAPPED, *method.ADDITIONAL, *rest.FLOORED)):
                if (x[key] is None) != (y[key] is None):
                    yield role, uid, "measurement_" + key
                elif x[key] is not None and ((y[key] < x[key]) if key in rest.FLOORED else (y[key] > x[key])):
                    yield role, uid, key
            if x["days"] != y["days"] and x["pace"] != ("compact" if x["days"] > y["days"] else "spread"):
                yield role, uid, "days"


def safe(before, after):
    return next(setbacks(before, after), None) is None


def work_checks(doc, source, target):
    """Independently compare partially measured work by walking the section roster."""
    for teacher in doc["teachers"]:
        uid = teacher["id"]
        duties = [set(r["taught"][uid]) for r in (source, target)]
        for field in ("prep_minutes", "grading_minutes"):
            def values(sec):
                if field in sec:
                    return "term", sec[field]
                partial = [r[field] for r in sec.get("dated_work", ()) if field in r]
                return ("dated", sum(partial)) if partial else ("missing", None)
            a, b = ([values(sec) for sec in doc["sections"] if sec["id"] in ids] for ids in duties)
            if Counter(k for k, v in a) != Counter(k for k, v in b):
                yield "instructor", uid, "coverage_" + field
            elif sum(v for k, v in a if v is not None) < sum(v for k, v in b if v is not None):
                yield "instructor", uid, "measured_" + field


def daily(before, after):
    """Count starts, stops, same-date changes and overlaps under the full-term guards."""
    require(before.keys() == after.keys(), "Different individuals")
    common = added = dropped = unchanged = improved_only = worse_only = mixed = 0
    lower, higher, absent = Counter(), Counter(), Counter()
    changed = set()
    for uid, x in before.items():
        a, b = x["daily"], after[uid]["daily"]
        added += len(b.keys() - a.keys())
        dropped += len(a.keys() - b.keys())
        for day in sorted(a.keys() & b.keys()):
            common += 1
            better = worse = False
            for key in (*DATED_COST, *DATED_GAIN):
                old, new = a[day].get(key), b[day].get(key)
                if old is None or new is None:
                    absent[key] += 1
                    continue
                if old == new:
                    continue
                changed.add((uid, day))
                if (new > old) == (key in DATED_GAIN):
                    lower[key] += 1
                    better = True
                else:
                    higher[key] += 1
                    worse = True
            mixed += worse and better
            worse_only += worse and not better
            improved_only += better and not worse
            unchanged += not (better or worse)
    require(common == unchanged + worse_only + improved_only + mixed and
            len(changed) == mixed + worse_only + improved_only, "Daily double counting")
    counts = {k: dict(n=common - absent[k], unknown=absent[k],
                      worse=higher[k] if absent[k] < common else None,
                      improved=lower[k] if absent[k] < common else None)
              for k in (*DATED_COST, *DATED_GAIN)}
    return dict(before=common + dropped, after=common + added, added=added, dropped=dropped,
                common=common, worse_only=worse_only, improved_only=improved_only,
                improved_and_worse=mixed, unchanged=unchanged, changed=digest(sorted(changed)), by_metric=counts)


def _rank(loads, primary, edits, weights):
    """Recalculate exact means and nearest-rank P95 directly from all personal rows."""
    objective = [int(not primary)]
    for measure in method.TIERS[1:-1]:
        weighted = 0
        for role, weight in zip(method.ROLES, weights, strict=True):
            data = loads[role]
            ids = data["active_ids"] if measure == "peak_p95_active" else data["people"]
            if not ids:
                weighted = None
                break
            if measure.startswith("peak_p95"):
                scores = sorted(data["people"][i]["peak"] for i in ids)
                value = scores[(95 * len(scores) - 1) // 100]
            else:
                value = Fraction(sum(data["people"][i][measure] for i in ids), len(ids))
            weighted += weight * value
        objective.append(weighted)
    return (*objective, edits)


def winner(doc, blind, previous, old, before, entry):
    opened = entry["open"]
    require(previous["open"].keys() == opened.keys() and previous["input_hash"] == digest(blind),
            "Changed list of opened classes")
    plan = dict(previous, open=opened)
    review = audit(blind, plan)
    original = new_offerings_audit.dual(doc, plan, review)
    require(review["valid"] and review["outcomes"] == old["outcomes"] and
            review["K"] == old["K"] and review["occupancy"] == old["occupancy"] and
            all(len(old["taught"].get(t["id"], ())) == len(review["taught"].get(t["id"], ()))
                for t in doc["teachers"]), "Award, contact, seat or instructor count changed")
    after = metrics.measure(doc, review, daily=True)
    require(safe(before, after) and not next(rest.losses(before, after), None) and
            not next(work_checks(doc, old, review), None), "Individual deterioration")
    result = metrics.comparison(old, review, before, after)
    require(not result["lost"] and not result["mandatory_losses"] and
            (result["no_loss_guard"] or any(not before[role]["active_ids"] for role in method.ROLES)) and
            result["both_primary_improved"] == entry["primary"], "Incorrect personal gains")
    changes = physical_changes.paired(physical_changes.build(blind, previous, old),
                                      physical_changes.build(blind, plan, review))
    roles = {}
    for role in method.ROLES:
        pair = result[role]
        all_people = {k: metrics.paired(before[role]["people"], after[role]["people"],
                                       sorted(before[role]["people"]), k) for k in metrics.METRICS}
        for cells in (pair["paired"], all_people):
            for row in cells.values():
                if row["difference"]["n"] == 0:
                    row.update(improved=None, worse=None, higher=None, lower=None)
        roles[role] = dict(before=digest(before[role]["people"]), after=digest(after[role]["people"]),
                           population=all_people, common_active=pair["paired"], active_n=pair["common"],
                           day_counts=daily(before[role]["people"], after[role]["people"]))
    return dict(K=review["K"], N=review["N"], hard_violations=review["hard_violations"], audit=original,
                open=opened, physical=changes, groups=after["groups"], primary=entry["primary"],
                roles=roles, pass_95=None), after


def _rejection(grid, contact, staff, students):
    duties = {t: [s for s, option in grid.items() if t in option["teachers"]] for t in staff}
    if any(len(ids) != staff[t][0] for t, ids in duties.items()):
        return "teaching_count"

    def totals(ids):
        moments = [minutes for sid in ids for minutes in contact[grid[sid]["pattern"]]]
        return len(moments), sum(moments)

    if any(totals(ids) != staff[t][1:] for t, ids in duties.items()):
        return "teaching_contact"
    if any(totals(ids) != target for ids, target in students.items()):
        return "student_contact"
    return None


def independent_walk(doc, plan, old, before, result, *, explain=False):
    """Second pass through the complete product, with a separate calendar expansion and accounting."""
    require(result["status"] in ("timeout", "complete"), "No enumerable result")
    calendar = _calendar(doc["calendar"])
    contact = {k: [b - a for _, a, b in _expand(slots, calendar)] for k, slots in doc["patterns"].items()}
    entries = {}
    for section in sorted(doc["sections"], key=lambda x: x["id"]):
        key = section["id"]
        if key not in plan["open"]:
            continue
        old_id = plan["open"][key]
        candidates = {o["id"]: o for o in section["options"]}
        cap = old["occupancy"][key]["capacity"]
        entries[key] = [candidates[old_id]] + [candidates[i] for i in sorted(candidates)
                       if i != old_id and candidates[i]["capacity"] == cap and section.get("locked") is None]
    count = prod(map(len, entries.values()))
    require(count == result["domain"] <= method.MAX_DOMAIN, "Different finite decision set")
    students = {}
    for uid, values in before["student"]["people"].items():
        classes = frozenset(old["outcomes"][uid]["sections"])
        students[classes] = values["meetings"], values["class_minutes"]
    teachers = {uid: (len(old["taught"].get(uid, ())), values["meetings"], values["class_minutes"])
                for uid, values in before["instructor"]["people"].items()}
    selected = {key: (_rank(before, False, 0, w), 0, plan["open"]) for key, w in method.WEIGHTS.items()}
    trail = []
    hard, losses = Counter(), Counter()
    strict = 0
    limit = result["proof"]["examined"]
    require(type(limit) is int and 0 <= limit <= count, "Impossible number of examined positions")
    for i, options in enumerate(product(*entries.values())):
        if i >= limit:
            break
        grid = dict(zip(entries, options, strict=True))
        label = _rejection(grid, contact, teachers, students)
        if label is not None:
            trail.append(label)
            continue
        opened = {sid: option["id"] for sid, option in grid.items()}
        check = audit(doc, dict(plan, open=opened))
        if not check["valid"]:
            hard.update({error["code"] for error in check["errors"]})
            trail.append("hard")
            continue
        loads = metrics.measure(doc, check, daily=True)
        vetoes = [*setbacks(before, loads), *work_checks(doc, old, check)]
        if vetoes:
            losses.update({r + "/" + key for r, _, key in vetoes})
            trail.append("personal_loss")
            continue
        trail.append("protected")
        strict_gain = all(before[role]["active_ids"] and
                          all(loads[role][part]["peak"]["p95"] < before[role][part]["peak"]["p95"]
                              for part in ("all", "active")) for role in method.ROLES)
        strict += strict_gain
        changes = sum(old_id != opened[k] for k, old_id in plan["open"].items())
        for key, weights in method.WEIGHTS.items():
            score = _rank(loads, strict_gain, changes, weights)
            if score < selected[key][0]:
                selected[key] = score, i, opened
    require(dict(method.digest_log(trail), primary=strict) == result["proof"] and
            (result["status"] != "complete" or len(trail) == count),
            "A rejected alternative or eligible outcome is missing")
    for key, (value, index, opened) in selected.items():
        require(result["winners"][key] == dict(index=index, objective=method.encoded(value), open=opened,
                                               primary=not bool(value[0])), "Unreproduced weighted minimum")
    return dict(hard=dict(hard), personal=dict(losses)) if explain else True
