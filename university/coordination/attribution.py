"""Exact accounting of people, unmet requests, overlapping groups and paired changes.

Only the complete original independent audit can supply service. A failed
search leaves the entire population unclassified. The individual graph ceiling
H describes a relaxation of that method's eligibility domain. A reachable
graph terminal need not remain usable when people compete for shared resources.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from ..campus.protocol import at_least, digest
from .allocation import memberships
from .oracle import require

STATES = ("complete", "partial", "unassigned", "unresolved")
AXES = ("campus", "year", "major", "major_year", "discipline", "affected")


def groups(people, affected):
    require(set(affected) <= people.keys(), "Unknown affected person")
    members = defaultdict(set)
    for uid, person in people.items():
        for label in memberships(person, uid in affected):
            members[label].add(uid)
    return dict(sorted(members.items()))


def classify(people, review):
    if review is None:
        return {uid: "unresolved" for uid in people}
    require(review["valid"] and review["hard_violations"] == 0 and
            review["N"] == len(people) and review["outcomes"].keys() == people.keys(),
            "Invalid or incomplete independent ledger")
    states = {}
    for uid, row in review["outcomes"].items():
        require(type(row["complete"]) is bool and row["complete"] == (not row["reasons"]),
                "Inconsistent completion flag")
        states[uid] = "complete" if row["complete"] else ("partial" if row["assigned"] else "unassigned")
    require(review["K"] == sum(state == "complete" for state in states.values()),
            "Individual records do not reproduce K")
    return states


def _units(people, review):
    total, required = {}, {}
    for uid, person in people.items():
        requests = person.get("requests", ())
        total[uid] = sum(r.get("count", 1) for r in requests)
        required[uid] = sum(r.get("count", 1) for r in requests if r.get("mandatory", True))
        if review is None:
            continue
        row = review["outcomes"][uid]
        require(row["required"] == required[uid] and
                0 <= row["required_met"] <= min(required[uid], row["assigned"]) and
                row["assigned"] == row["first_choices"] + row["approved_alternatives"] and
                0 <= row["assigned"] <= total[uid], "Incorrect individual request accounting")
    return total, required


def _paths(rows, members):
    if rows is None:
        return None, {}
    cells = {tuple(k): (n, h) for k, n, h in rows}
    require(len(cells) == len(rows) and cells.keys() == members.keys(), "Different eligibility groups")
    for label, ids in members.items():
        n, h = cells[label]
        require(type(h) is int and 0 <= h <= n == len(ids), "Invalid individual group bound")
    totals = Counter()
    for label, (_, h) in cells.items():
        totals[label[0]] += h
    require(totals["campus"] == totals["year"] and totals["major"] == totals["major_year"],
            "Inconsistent path totals across aligned axes")
    return totals["campus"], {key: h for key, (_, h) in cells.items()}


def _account(label, ids, states, units, outcomes, h, prior):
    n = len(ids)
    counts = Counter(states[u] for u in ids)
    categories = {name: counts[name] for name in STATES}
    require(sum(categories.values()) == n and counts["unresolved"] in (0, n), "Mixed or missing outcomes")
    known = outcomes is not None
    k = counts["complete"] if known else None
    target = (95 * n + 99) // 100
    requests = sum(units[0][uid] for uid in ids)
    required = sum(units[1][uid] for uid in ids)
    if h is not None:
        require((k is None or k <= h) and 0 <= h <= n, "K or H outside the frozen denominator")
    result = dict(axis=label[0], labels=list(label[1:]), N=n, K=k, H=h,
                  statuses=categories, target=target, share=(k / n if n and known else None),
                  local_95=at_least(k, n) if known else None, pass_95=None,
                  gap_count=max(0, target - k) if known else None,
                  one_more_crosses=bool(k == target - 1) if known else None,
                  one_loss_breaks=bool(n and k == target) if known else None,
                  graph_only_deficit=None if h is None else max(0, target - h),
                  no_individual_path=None if h is None else n - h,
                  path_without_full=None if h is None or not known else h - k,
                  request_units=requests, mandatory_units=required)
    if prior is not None:
        incumbents = ids & prior
        result["before"] = prior_k = len(incumbents)
        if known:
            preserved = sum(states[uid] == "complete" for uid in incumbents)
            lost = prior_k - preserved
            new = k - preserved
            never = n - prior_k - new
            require(min(preserved, lost, new, never) >= 0 and preserved + lost + new + never == n and
                    prior_k - lost + new == k, "Prior and revised identities do not reconcile")
            result["retention"] = dict(preserved=preserved, lost=lost, new=new, neither=never)
    if not known:
        result.update(unserved=None, reasons=None, exclusive_reasons=None, assigned_units=None,
                      unmet_units=None, mandatory_met=None, mandatory_unmet=None,
                      first_choices=None, alternatives=None)
        return result
    require(k + counts["partial"] + counts["unassigned"] == n, "Wrong service categories")
    if h is not None:
        require(n - h + h - k == n - k, "Unmatched eligibility groups")
    reasons = Counter()
    profiles = Counter()
    demand = Counter()
    for uid in ids:
        x = outcomes[uid]
        for metric in ("assigned", "required_met", "first_choices", "approved_alternatives"):
            demand[metric] += x[metric]
        if states[uid] != "complete":
            signature = tuple(sorted(set(x["reasons"])))
            require(signature, "Unexplained incomplete enrollment")
            profiles[signature] += 1
            reasons.update(signature)
    require(sum(profiles.values()) == n - k and
            sum(len(key) * count for key, count in profiles.items()) == sum(reasons.values()),
            "Overlapping reasons were not reconciled")
    require(demand["first_choices"] + demand["approved_alternatives"] == demand["assigned"] <= requests and
            demand["required_met"] <= required, "Unmatched request totals")
    result.update(unserved=n - k, reasons=dict(sorted(reasons.items())),
                  exclusive_reasons=[dict(reasons=list(key), people=count) for key, count in sorted(profiles.items())],
                  assigned_units=demand["assigned"], unmet_units=requests - demand["assigned"],
                  mandatory_met=demand["required_met"], mandatory_unmet=required - demand["required_met"],
                  first_choices=demand["first_choices"], alternatives=demand["approved_alternatives"])
    return result


def _axis(axis, members, results, states, people, affected):
    labels = [key for key in members if key[0] == axis]
    multiplicity = Counter(uid for key in labels for uid in members[key])
    unique = set(multiplicity)
    require(unique == (set(affected) if axis == "affected" else people.keys()), "Missing group membership")
    weighted = Counter()
    distinct = Counter()
    for uid, count in multiplicity.items():
        weighted[states[uid]] += count
        distinct[states[uid]] += 1
    overlap = {name: weighted[name] - distinct[name] for name in STATES}
    for name in STATES:
        require(sum(results[key]["statuses"][name] for key in labels) == weighted[name] and
                overlap[name] >= 0, "Group outcomes do not reconcile to membership multiplicity")
    total = sum(results[key]["N"] for key in labels)
    require(total == sum(multiplicity.values()) == sum(weighted.values()) and
            len(unique) == sum(distinct.values()) and sum(overlap.values()) == total - len(unique),
            "Incorrect deduplication")
    if axis in ("year", "campus", "affected"):
        require(total == len(unique), "Unexpected repeated single-axis membership")
    below = [k for k in labels if results[k]["local_95"] is False]
    unresolved = sum(results[k]["local_95"] is None for k in labels)
    met = sum(results[k]["local_95"] is True for k in labels)
    require(len(below) + unresolved + met == len(labels), "Incorrect group counts")
    ids = {uid for k in below for uid in members[k] if states[uid] in ("partial", "unassigned")}
    worst = min((k for k in labels if results[k]["K"] is not None),
                key=lambda k: (results[k]["share"], -results[k]["N"], k), default=None)
    return dict(groups=len(labels), below=len(below), met=met, unresolved=unresolved,
                unique_people=len(unique), membership_count=total,
                extra_memberships=total - len(unique), multiple_groups=sum(v > 1 for v in multiplicity.values()),
                extra_by_status=overlap, unique_by_status={k: distinct[k] for k in STATES},
                distinct_unserved_in_below_groups=len(ids) if not unresolved else None,
                worst_group=list(worst[1:]) if worst else None)


def report(people, review, paths=None, *, affected=(), prior=None, incident=None):
    require(people and (prior is None or prior <= people.keys()), "Unknown original recipient")
    members = groups(people, affected)
    states = classify(people, review)
    units = _units(people, review)
    h, ceiling = _paths(paths, members)
    outcomes = review["outcomes"] if review else None
    whole = _account(("overall",), set(people), states, units, outcomes, h, prior)
    results = {key: _account(key, ids, states, units, outcomes, ceiling.get(key), prior)
               for key, ids in members.items()}
    if review:
        for local, global_key in (("K", "K"), ("request_units", "choice_total"),
                                  ("mandatory_units", "required"), ("mandatory_met", "required_met"),
                                  ("first_choices", "first_choices"), ("alternatives", "approved_alternatives")):
            require(whole[local] == review[global_key], "Different global raw total")
        audited = {(g["axis"], *g["labels"]): g for g in review["groups"]}
        require(audited.keys() == results.keys(), "Raw audit group set differs")
        for key, result in results.items():
            raw = audited[key]
            for ours, theirs in (("K", "K"), ("N", "N"), ("share", "rate"), ("local_95", "threshold_met"),
                                 ("reasons", "reasons")):
                require(result[ours] == raw[theirs], "Different group awards or reasons")
    axes = {axis: _axis(axis, members, results, states, people, affected)
            for axis in AXES if axis != "affected" or affected}
    for label in ("membership_count", "unique_people", "extra_memberships", "extra_by_status"):
        require(axes["major"][label] == axes["major_year"][label], "Major membership changes by year")
    body = dict(overall=whole, axes=axes, groups=list(results.values()), state_hash=digest(states))
    if incident:
        hit = set(affected)
        intact = set(people) - hit
        require(len(hit) == incident["affected"] and len(intact) == incident["intact"] and
                digest(sorted(hit)) == incident["affected_hash"], "Changed incident identities")
        impacts = dict(affected=len(hit), intact=len(intact), offline=None, by_deadline=None,
                       lost_intact=None, delivered_late_or_over_memory=None)
        if review:
            restored = sum(states[x] == "complete" for x in hit)
            unaffected = sum(states[x] == "complete" for x in intact)
            by_deadline = restored if incident["within_deadline"] else 0
            require(restored == incident["recovered_offline"] and by_deadline == incident["recovered_by_deadline"]
                    and restored + unaffected == whole["K"] and
                    len(intact) - unaffected == incident["newly_unserved"], "Changed incident accounting")
            impacts.update(offline=restored, by_deadline=by_deadline, lost_intact=len(intact) - unaffected,
                           offline_missing=len(hit) - restored, delivered_late_or_over_memory=restored - by_deadline)
            require(impacts["offline_missing"] + impacts["delivered_late_or_over_memory"] +
                    impacts["by_deadline"] == len(hit), "Inconsistent affected population")
        body["incident"] = impacts
    return body, states


def paired(left, right, *, people=None, affected=()):
    """Account for every transition, even when a method returned no timetable."""
    a, x = left
    b, y = right
    require(x.keys() == y.keys(), "Different paired populations")
    grid = Counter((status, y[uid]) for uid, status in x.items())
    for state in STATES:
        require(sum(grid[state, v] for v in STATES) == a["overall"]["statuses"][state] and
                sum(grid[v, state] for v in STATES) == b["overall"]["statuses"][state],
                "Paired transition marginals differ")
    comparable = not any("unresolved" in pair for pair in grid)
    moved_in = moved_out = None
    if comparable:
        moved_in = sum(v for (u, w), v in grid.items() if w == "complete" and u != "complete")
        moved_out = sum(v for (u, w), v in grid.items() if u == "complete" and w != "complete")
        require(a["overall"]["K"] + moved_in - moved_out == b["overall"]["K"], "Mismatched complete count")
    crossings = []
    for first, second in zip(a["groups"], b["groups"], strict=True):
        require((first["axis"], first["labels"], first["N"]) == (second["axis"], second["labels"], second["N"]),
                "Different group labels or population")
        if comparable and first["local_95"] != second["local_95"]:
            crossings.append(dict(axis=first["axis"], labels=first["labels"], N=first["N"],
                                  target=first["target"], before=first["K"], after=second["K"]))
    require(sum(grid.values()) == len(x), "Unaccounted person")
    overlap = None
    if comparable and people is not None:
        require(people.keys() == x.keys(), "Different overlap roster")
        belonging = groups(people, affected)
        changed = {uid for uid in x if (x[uid] == "complete") != (y[uid] == "complete")}
        require(len(changed) == moved_in + moved_out, "Wrong number of changed awards")
        counts = Counter(uid for row in crossings
                         for uid in belonging[(row["axis"], *row["labels"])] & changed)
        overlap = dict(changed_awards=len(changed), distinct_in_crossings=len(counts),
                       memberships_in_crossings=sum(counts.values()),
                       multiple_crossings=sum(v > 1 for v in counts.values()))
    return dict(comparable=comparable, gained=moved_in, lost=moved_out, crossings=crossings if comparable else None,
                crossing_overlap=overlap,
                matrix={state: {other: grid[state, other] for other in STATES} for state in STATES},
                pass_95=None)
