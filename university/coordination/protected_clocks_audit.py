"""Independent campus replay, dated no-harm checks and paired workload reporting."""
from collections import Counter
from time import monotonic

from ..campus import metrics, rest
from ..campus.audit import audit
from ..campus.protocol import digest
from . import welfare_audit
from .oracle import require

ROLES = ("student", "instructor")
DAILY_LOWER = ("adjacent_high", "longest_run", "early", "late", "long_gaps", "fragmented_gaps",
               "gap_minutes", "missed_meals", "travel_minutes", "unpopular")
DAILY_FIXED = ("sessions", "class_minutes", "intensity_minutes", "high", "high_same_day", "sections",
               "building_changes", "campus_changes", "violated_preferences", "prep_variety", "prep_window")
TERM_FIXED = ("peak", "days", "class_minutes", "meetings", "prep_variety", "prep_window_min",
              "preference_rate", "async_minutes", "homework_minutes", "prep_minutes", "grading_minutes",
              "dated_work")
BURDENS = ("adjacent_high", "early", "long_gaps", "gap_minutes")


def changes(before, after):
    require(not list(rest.losses(before, after)), "At least one rest guard failed")
    report = {}
    for role in ROLES:
        old, now = (book[role]["people"] for book in (before, after))
        require(old.keys() == now.keys() and before[role]["active_ids"] == after[role]["active_ids"],
                "Changed active people")
        improved = Counter()
        profiles, changed = {}, []
        for uid, prior in old.items():
            current = now[uid]
            # Repeated schedules share immutable rows during this one comparison.
            key = id(prior), id(current)
            if key not in profiles:
                require(all(prior.get(k) == current.get(k) for k in TERM_FIXED)
                        and prior["daily"].keys() == current["daily"].keys(),
                        "Changed attendance, enrollment, workload or observed metadata")
                for day, baseline in prior["daily"].items():
                    candidate = current["daily"][day]
                    require(all(candidate.get(k) == baseline.get(k) for k in DAILY_FIXED)
                            and all(candidate[k] <= baseline[k] for k in DAILY_LOWER),
                            "A dated protection failed")
                profiles[key] = tuple(k for k in DAILY_LOWER if current[k] < prior[k])
            reduced = profiles[key]
            improved.update(reduced)
            if reduced:
                changed.append(uid)
        report[role] = dict(improved=dict(improved), improved_count=len(changed), distinct=digest(sorted(changed)),
                            worse=0)
    return report


def delta(before, after):
    return {k: sum(after[r]["all"][k]["total"] - before[r]["all"][k]["total"]
                   for r in ROLES) for k in BURDENS}


def inspect(doc, source, candidate, initial, reviewed):
    welfare_audit.protect(doc, source, candidate, initial, reviewed)
    by_id = {s["id"]: {o["id"]: o for o in s["options"]} for s in doc["sections"]}
    for s, prev in source["open"].items():
        before, after = by_id[s][prev], by_id[s][candidate["open"][s]]
        require({k: v for k, v in before.items() if k not in ("id", "pattern")} ==
                {k: v for k, v in after.items() if k not in ("id", "pattern")}, "New location or permission")
        old = sorted((d, b-a) for d, a, b, *_ in initial["events"][s])
        new = sorted((d, b-a) for d, a, b, *_ in reviewed["events"][s])
        require(old == new, "Different attendance dates or lengths")


def summaries(doc, checked, measured):
    by_role = {}
    for role in ROLES:
        raw = measured[role]
        packed = welfare_audit.profiles(raw["people"])
        by_role[role] = dict(identities=digest(sorted(raw["people"])), active_ids=digest(raw["active_ids"]),
                             n=len(raw["people"]), active=len(raw["active_ids"]),
                             all=raw["all"], active_metrics=raw["active"], profiles=packed["digest"])
    return dict(roles=by_role, groups=welfare_audit._groups(doc, checked, measured),
                checked=digest(checked), K=checked["K"], N=checked["N"], hard_violations=checked["hard_violations"],
                assignments=digest(checked["outcomes"]), teaching=digest(checked["taught"]), pass_95=None)


def paired(initial, reviewed, before, after):
    protections = changes(before, after)
    report = metrics.comparison(initial, reviewed, before, after)
    require(report["no_loss_guard"] and not report["both_primary_improved"],
            "Missing protection or impossible peak claim")
    for role in ROLES:
        row = report[role]
        row["delta_hash"] = digest(row.pop("deltas"))
        del row["all_before"], row["all_after"]
        for item in row["paired"].values():
            if not item["difference"]["n"]:
                for key in ("improved", "worse", "higher", "lower"):
                    item[key] = None
        row["daily_guard"] = protections[role]
    return report


def evaluate(doc, source, prior, before, candidate, evidence):
    start = monotonic()
    checked = audit(doc, candidate)
    inspect(doc, source, candidate, prior, checked)
    ready = monotonic()
    after = metrics.measure(doc, checked, daily=True)
    proposal = summaries(doc, checked, after)
    observed = delta(before, after)
    edits = {sid: v for sid, v in candidate["open"].items() if source["open"][sid] != v}
    require(edits == evidence["changes"] and dict(observed, edits=len(edits)) == evidence["delta"],
            "Observed daily burden or timetable edits differ")
    comparison = paired(prior, checked, before, after)
    end = monotonic()
    return dict(verified=proposal, comparison=comparison), dict(candidate_audit_s=ready-start,
                                                               candidate_workload_s=end-ready)
