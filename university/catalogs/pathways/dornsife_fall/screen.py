"""Project chart rows onto the published Fall 2026 USC campus inventory without guessing credits."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations

from ....policies import usc
from ...verify import require
from ..dornsife import records
from ..viterbi26 import fall

GAPS = (0, 15)
ELIGIBLE_KINDS = ("course", "one")


def positions():
    for p in records.load_paths():
        if p["edition"] != records.LATEST:
            continue
        for t in p["terms"]:
            if t["season"] == "Fall":
                yield p, t


def exclusion(item):
    if item["kind"] not in ELIGIBLE_KINDS:
        return item["kind"]
    if item.get("special_session"):
        return "special_session"
    return None


def allowed(item):
    """Retain printed options only, excluding explicit spring annotations."""
    if item.get("season_note") == "Spring":
        return []
    return [v for v in item["labels"] if item.get("by_option", {}).get(v) != "Spring"]


def alternate_position(path, item):
    """Do not force a recommended slot or an explicit either-term slot in the sensitivity pass."""
    notes = path["notes"]
    return bool(item.get("recommended") or
                set(item["labels"]) & set(notes.get("either_or_both", {}).get("fall", [])) or
                notes.get("single_with_two_positions", {}).get("course") in item["labels"])


def diagnose(domain):
    if not domain or not all(domain.values()):
        return (*fall.restricted(domain), None)
    # A two-row contradiction suffices, even if the rest of the chart contains
    # millions of mutually interchangeable choices. Stop at the smallest obstruction.
    keys = sorted(domain)
    for n in range(2, len(keys)):
        for combo in combinations(keys, n):
            if not fall.witness({k: domain[k] for k in combo}):
                return "no_weekly_combination", None, list(combo)
    status, result = fall.restricted(domain)
    return status, result, None if result else keys


def fresh_exclusions(p, t):
    reasons = []
    if t["year"] != 1:
        reasons.append("later_column")
    if p["variant"].get("entry_parity") == "odd":
        reasons.append("odd_start")
    if p["review"]:
        reasons.append("needs_review")
    return reasons


def load_index():
    groups = defaultdict(list)
    for r in usc.sections("campus"):
        groups[r["course"]].append(r)
    panels = list(usc.courses("campus"))
    index = {x["course"]: x for x in panels}
    require(len(index) == len(panels) and index.keys() == groups.keys(), "panel mapping")
    return index, groups


def candidate_set(index, groups, label, units, gap):
    """No chart units means no unit filtering. Keep missing chart evidence explicit.

    Reuse the engineering screen on the union of all known *published* lecture
    units. The mathematical envelope keeps every lecture with known credits.
    It is never inserted into the chart or compared as a stated requirement.
    """
    course, _ = fall.match(label, index)
    requested = str(units) if units is not None else None
    if course and units is None:
        pairs = [(row["units_min"], row["units_max"]) for row in groups[course]
                 if row["component"].startswith("Lecture") and row["units_min"] is not None
                 and row["units_max"] is not None]
        if pairs:
            lo, hi = min(x for x, _ in pairs), max(y for _, y in pairs)
            require(0 <= lo <= hi and int(lo) == lo and int(hi) == hi, "unsupported credit scale")
            requested = f"{int(lo)}-{int(hi)}"
    record, alternatives = fall.options(index, groups, label, requested, gap)
    if units is None:
        record["credit"] = "chart_unstated" if course else None
    return record, alternatives


def verify_selection(witness, groups, index, rows, gap):
    """Replay a positive result using interval arithmetic, not bit masks."""
    require(set(witness) == set(rows), "missing row")
    seen, used = set(), set()
    by_day = defaultdict(list)
    for row, (key, ids) in witness.items():
        i = rows[row]
        require(key in {fall.match(x, index)[0] for x in allowed(i)}, "unsupported course")
        require(key not in used and seen.isdisjoint(ids), "shared section or repeated course")
        candidates = {s["section"]: s for s in groups[key]}
        selected = [candidates[s] for s in ids]
        required = {s["component"] for s in groups[key]}
        require(len(required) == len(ids) and required == {s["component"] for s in selected}, "component set")
        seen.update(ids)
        used.add(key)
        for r in selected:
            require(r["fixed"] and r["intervals"] and not r["identity_conflict"], "component timing")
            if r["component"].startswith("Lecture") and "units" in i:
                require(r["units_min"] <= i["units"][0] <= r["units_max"], "units")
            for slot in r["intervals"]:
                for day in slot["days"]:
                    start, end = fall.minute(slot["start"]), fall.minute(slot["end"])
                    require(0 <= start < end <= 1440, "interval")
                    by_day[day].append((start, end, r["section"]))
    for intervals in by_day.values():
        for a, b, s in intervals:
            for c, d, other in intervals:
                require(s == other or b + gap <= c or d + gap <= a, "time conflict")


def screen():
    index, groups = load_index()
    @lru_cache(maxsize=600)
    def lookup(label, units, gap):
        return candidate_set(index, groups, label, units, gap)

    terms, labels, items = [], [], []
    for p, t in positions():
        key = {"id": p["id"], "year": t["year"], "program_id": p["program_id"]}
        fresh = fresh_exclusions(p, t)
        term = {**key, "ref": p["ref"], "page": p["page"], "exclude_entry": fresh,
                "row_count": len(t["items"]), "outside": [], "chart": p["url"]}
        rows, spaces, relaxed = {}, {g: {} for g in GAPS}, []
        for i in t["items"]:
            n = i["row"]
            tagged = {**key, "row": n, "entry": not fresh}
            reason = exclusion(i)
            wanted = i.get("units", [None])[0]
            if reason:
                term["outside"].append(n)
            else:
                require(len(i.get("units", [])) <= 1 and i["labels"], "new cell structure")
                rows[n] = i
                if alternate_position(p, i):
                    relaxed.append(n)
                for g in GAPS:
                    spaces[g][n] = []
            options = allowed(i)
            for v in i["labels"]:
                info, _ = lookup(v, wanted, 0)
                include = not reason and v in options
                labels.append({**tagged, "units": wanted, "included": include, **info,
                               "nonoverlap_15": lookup(v, wanted, 15)[0]["nonoverlap"]})
                if include:
                    for g in GAPS:
                        spaces[g][n].extend(lookup(v, wanted, g)[1])
            items.append({**tagged, "kind": i["kind"], "labels": i["labels"], "outside": reason,
                          "units": wanted if not reason else None, "recommended": i.get("recommended", False),
                          "choices": options if not reason else []})
        term["closed"] = len(rows)
        term["sensitivity_remove"] = relaxed
        for g in GAPS:
            domain = spaces[g]
            status, decision, conflict = diagnose(domain)
            if decision:
                verify_selection(decision, groups, index, rows, g)
            sensitivity = status
            if relaxed:
                subset = {n: opts for n, opts in domain.items() if n not in relaxed}
                sensitivity, alternative, _ = diagnose(subset)
                if alternative:
                    verify_selection(alternative, groups, index, {n: rows[n] for n in subset}, g)
            term[f"gap{g}"] = {
                "status": status, "missing": [n for n, opts in domain.items() if not opts],
                "conflict": conflict, "sensitivity": sensitivity,
                "counts": {str(k): len(v) for k, v in domain.items()},
                "witness": {str(n): [k, list(ids)] for n, (k, ids) in decision.items()} if decision else None}
        require(term["gap15"]["status"] != "weekly_witness" or term["gap0"]["status"] == "weekly_witness",
                "non-monotone decision")
        terms.append(term)
    return {"terms": terms, "items": items, "labels": labels}


def summary(payload, entry):
    def filt(rows, name):
        return [r for r in rows if not entry or (not r["exclude_entry"] if name == "terms" else r["entry"])]
    terms = filt(payload["terms"], "terms")
    items = filt(payload["items"], "items")
    labels = filt(payload["labels"], "labels")
    d = {"programs": len({r["program_id"] for r in terms}), "paths": len({r["id"] for r in terms}),
         "columns": len(terms), "rows": len(items), "rows_checked": sum(r["closed"] for r in terms),
         "rows_checked_units_unknown": sum(not r["outside"] and r["units"] is None for r in items),
         "labels": len(labels), "distinct_labels": len({r["label"] for r in labels}),
         "checked_labels": sum(r["included"] for r in labels),
         "match": dict(Counter(r["match"] for r in labels)),
         "credit_when_matched": dict(Counter(r["credit"] for r in labels if r["course"])),
         "component_status": dict(Counter(r["status"] for r in labels))}
    for g in GAPS:
        k = f"gap{g}"
        d[k] = dict(Counter(r[k]["status"] for r in terms))
        d[k + "_sensitivity"] = dict(Counter(r[k]["sensitivity"] for r in terms))
        d[k + "_no_outside_rows_witness"] = sum(
            not r["outside"] and r[k]["status"] == "weekly_witness" for r in terms)
    d["lost_with_gap"] = sum(r["gap0"]["status"] == "weekly_witness" and
                             r["gap15"]["status"] != "weekly_witness" for r in terms)
    return d
