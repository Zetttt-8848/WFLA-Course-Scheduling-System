"""Reconstruct each displayed comparison from the published archives, offline.

There is no solver import or local record input. Source-specific replays remain
separate. The projections here independently check the arithmetic used by the UI.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
PATHS = {
    "berkeley": ROOT / "berkeley" / "transfer_followup" / "results.json",
    "austin": ROOT / "longhorn" / "neuro_follow" / "events" / "results.json",
    "mobility": ROOT / "longhorn" / "neuro_follow" / "mobility" / "results.json",
    "control": ROOT / "longhorn" / "neuro_follow" / "results.json",
    "irvine": ROOT / "provenance" / "irvine_term" / "snapshots.json",
}
HASHES = {
    "berkeley": "11b766e4bdf73d74c7c95384cce26060005d09ce7e231c10fc1ad41c1a88720e",
    "austin": "56226d74e1670d31e5afba8b62394e9b2efe6bb4344a623c9a2d9f3cb33b5b97",
    "mobility": "6e3a720127509b98663a557ffec6f2c4656d5530c1a58fd92978a0dd77fe7d21",
    "control": "6123f692d9edc90d18daee740f8f5242b581c2c7d047414213f66f44d936a9d6",
    "irvine": "5b65034003d64f1e21a1f2ad74fd784b45992efe29683afc1950a446d4f1223e",
}
OFFICIAL = dict(N=None, K=None, hard_violations=None, pass_95=None, status="unverified")
CLOCKS = (1020, 1110, 1200)
STAGES = ("freeze", "ugs", "reselect", "residual")
METRICS = ("long_gaps", "missed_lunch", "continuous", "outside_9_17",
           "building_changes", "days", "peak", "adjacent")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False,
                             ensure_ascii=False).encode("utf-8")).hexdigest()


def read(name):
    doc = json.loads(PATHS[name].read_text("utf-8"))
    data = doc.get("payload", doc)
    check(digest(data) == HASHES[name] and (name == "irvine" or
          doc.get("hash", doc.get("sha256")) == HASHES[name]), "Unreviewed " + name + " release")
    return data


def take(row, keys):
    return {k: row[k] for k in keys.split()}


def cutoff(n):
    return (95 * n + 99) // 100


def proposals(control):
    for day, a, m in product(("MW", "W"), CLOCKS, CLOCKS):
        if day == "W" and a == 1020 and m == control:
            continue  # one unchanged reference per parent
        yield f"{day}-{a}-{m}", a, m, day
    for move in ("to_evans_648", "to_wheeler_150"):
        yield move, 1020, control, "room"


def clock_row(origin, raw, trial):
    code, a, m, days = trial
    key, outcome, attempt = raw["identity"], raw["result"], raw["attempt"]
    veto, flow = attempt["veto"], attempt["flow"]
    check(key["parent"] == origin["source_row"] and key["proposal"] == code and
          all(block[k] is None for block in (key, outcome) for k in ("K", "pass_95"))
          and key["permissions"] is None and raw["in_budget"] is True,
          "Mismatched Berkeley comparison")
    crossing = days != "room"
    gap = a + 10 - 1020
    rooms = (26 if days == "MW" else 13) if a == m else (13 if code == "to_evans_648" else 0)
    transfers = 13 if crossing and gap < 15 else 0
    check(gap == outcome["gap"] and crossing == outcome["crossing"] and
          rooms == sum(veto["rooms"].values()) and transfers == sum(veto["staff"].values())
          and not veto["staff_guard"], "Clock, room or staff gate drift")
    state = ("room_overlap" if rooms else "teaching_conflict" if transfers else
             "outside_eligibility_unknown" if not crossing else
             "membership_shortfall" if outcome["deficit"] else "conditional_only")
    check(outcome["state"] == state and (flow is not None) == (state in
          {"conditional_only", "membership_shortfall"}), "Incorrect priority of vetoes")
    count = outcome["conditional_K"]
    student = None
    if state == "conditional_only":
        check(count == origin["complete"] and outcome["assignment_hash"] == origin["allocation"] and
              outcome["no_measured_loss"] is False and not outcome["changed_discussions"] and
              outcome["staff_long_gap_change"] == 13, "Conditional protections changed")
        student = take(outcome, "students_later students_more_long_gaps students_adverse "
                         "students_peak_p95 groups_below changed_students changed_discussions")
        check(0 <= student["students_more_long_gaps"] <= student["students_adverse"] <= count and
              0 < student["students_later"] <= student["students_adverse"], "Wrong student margin")
    else:
        check(count is outcome["no_measured_loss"] is None and "students_later" not in outcome,
              "Missing outcome was scored")
    match = None
    if flow is not None:
        deficit = outcome["deficit"]
        check(0 <= outcome["no_option"] <= deficit and
              sum(v[-1] for v in flow["changes"] if not v[1]) == deficit, "Unreconciled shortage")
        match = dict(**take(outcome, "deficit no_option fixed_attendance fixed_guard"),
                     matched=flow["cardinality"], required=flow["cardinality"] + deficit)
    return dict(code=code, days=days, a=a, m=m, action=key["treatment"], state=state,
                earlier_veto=key["former_veto"], rooms=rooms, transfers=transfers, crossing=crossing,
                gap=gap, conditional=count, student=student, match=match, staff_adverse=veto["staff_adverse"],
                **take(outcome, "staff_later staff_long_gap_change staff_peak_p95"))


def berkeley(archive):
    inputs = archive["registration"]["inputs"]
    records = iter(archive["rows"])
    parents, totals = [], Counter()
    for source in inputs["origins"]:
        match = re.fullmatch(r"econ-(000|050|100)-walk15-(isolate|lower_reported)", source["case"])
        check(match and source["N"] == 5431 - int(match[1])*606//100 and
              0 <= source["complete"] <= source["N"], "Changed Berkeley denominator")
        timing, original = source["pair"].split("__")
        control = {"MW1830": 1110, "MW2000": 1200}[original]
        trials = [clock_row(source, next(records), p) for p in proposals(control)]
        check(len(trials) == 19 and len({x["code"] for x in trials}) == 19
              and [x["earlier_veto"] for x in trials if x["earlier_veto"]] ==
              ([source["source_veto"]] if source["source_veto"] else []), "Incomplete origin")
        totals.update(t["state"] for t in trials)
        parents.append(dict(id=source["source_row"], N=source["N"], before=source["complete"],
                            target=cutoff(source["N"]), mode=source["mode"], paired=int(match[1]),
                            policy=match[2], earlier=timing, control=control, trials=trials))
    check(next(records, None) is None and len({s["id"] for s in parents}) == len(parents) == 54,
          "Lost parent or trial")
    return dict(parents=parents, states=dict(totals), count=sum(totals.values()),
                with_option=sum(any(r["conditional"] is not None for r in p["trials"]) for p in parents),
                formal=OFFICIAL.copy(), permissions=None, evidence_type="public_simulation", term="2026-fall")


def expand(blocks, size):
    check(all(type(n) is int and n > 0 for n, _ in blocks) and sum(n for n, _ in blocks) == size,
          "Incomplete ordinal cohort")
    return [route for n, route in blocks for _ in range(n)]


def demand(panel, prior, i):
    cell = prior["cells"][i]
    before = expand(cell["policies"]["all"]["value"]["blocks"], cell["N"])
    first = expand(prior["cert"]["controls"][i]["first"], cell["N"])
    support = {tuple(r["pair"]): r for r in panel["evidence"]["support"]}
    check(len(support) == len(panel["evidence"]["support"]) and
          all((x is None) == (y is None) for x, y in zip(before, first, strict=True)),
          "Baseline coverage mismatch")
    return [None if x is None else support[x, y] for x, y in zip(before, first, strict=True)]


def cuts(persons, q):
    """Directly enumerate every subset of the three shared C S 312 pools."""
    masks = [person["restricted"][0] for person in persons if person is not None]
    check(all(0 <= m < 8 for m in masks), "Pool support changed")
    losses = [sum(m | subset == subset for m in masks) - q * subset.bit_count() for subset in range(8)]
    deficit = max(losses)
    return dict(upper=len(masks) - deficit, excluded=deficit, mask=losses.index(deficit)), masks.count(0)


def tickets(persons, record):
    windows = [p["event"] for p in persons if p and p["event"] is not None]
    demand = len(windows)
    check(record["requested"] == demand and record["observed_allocation"] is None and
          record["no_window"] == 0 and all(0 < r["mask"] < 16 and r["protected"] == 0 and
          r["outside_floor"] == 60 for r in windows), "Unexpected event sensitivity")
    quota = max(((sum(r["mask"] | m == m for r in windows) + m.bit_count()-1) // m.bit_count()
                 for m in range(1, 16)), default=0) if demand else None
    check(record["uniform"] == quota, "Ticket threshold mismatch")
    trials = []
    for entry in record["trials"]:
        q = entry["q"]
        matrix = entry["matrix"]
        count = Counter(v["mask"] for v in windows)
        check(len(matrix) == len(count) and {v[0] for v in matrix} == set(count) and
              all(len(v) == 5 and sum(v[1:]) <= count[v[0]] and
                  all(k >= 0 and (not k or v[0] & (1 << j)) for j, k in enumerate(v[1:])) for v in matrix)
              and all(sum(v[i] for v in matrix) <= q for i in range(1, 5)), "Invalid clock assignment")
        matched = sum(sum(v[1:]) for v in matrix)
        check((matched == demand) == (not demand or q >= quota), "Unmet ticket threshold")
        trials.append([q, matched])
    return dict(demand=demand, quota=quota, trials=trials, protected=0, real_supply=None)


def workload(routes, pairs):
    """Matched recovered positions only. Sums stay integral until display."""
    if not pairs:
        return None
    groups = []
    for i in range(len(METRICS)):
        values = [[routes[j]["metrics"][i] for j in triple] for triple in pairs]
        check(all(v[2] <= v[1] for v in values), "Incumbent protection lost")
        groups.append(dict(first=sum(v[0] for v in values), before=sum(v[1] for v in values),
                           after=sum(v[2] for v in values), worse=sum(v[2] > v[0] for v in values),
                           better=sum(v[2] < v[0] for v in values),
                           improved=sum(v[2] < v[1] for v in values)))
    return groups


def phase(people, routes, trial, old, q, stage):
    evidence, result = trial["witness"], trial["result"]
    after = expand(evidence["blocks"], len(people))
    held = evidence["held"]
    check(evidence["hard"] == held["modified_periods"] == 0 and not trial["log"]["expired"]
          and evidence["N"] == len(people) and evidence["q"] == q and
          held["verified_staff"] is held["available_seats"] is None,
          "Unverified or invalid Austin stage")
    again, retained, filled, changes, affected = [], 0, 0, 0, 0
    reasons = Counter()
    for i, (person, route) in enumerate(zip(people, after, strict=True)):
        if person is None:
            filled += int(route is not None)
            check(route is None or stage == "residual", "Premature first service")
            continue
        current, first = person["pair"]
        if not person["flags"]:
            check(route == current, "Unrelated move")
            retained += 1
        else:
            affected += 1
            if route is not None:
                again.append((first, current, route))
                reasons.update(person["flags"])
        if old is not None:
            check(old[i] == route, "A residual placement displaced an incumbent")
        if route is not None:
            changes += sum(x != y for x, y in zip(routes[current]["keys"], routes[route]["keys"], strict=True))
            check(all(x <= y for x, y in zip(routes[route]["metrics"], routes[current]["metrics"], strict=True)),
                  "Unprotected returning workload")
    recovered = len(again)
    total = retained + recovered + filled
    pools = Counter(routes[j]["pool"] for j in after if j is not None)
    check(total == evidence["K"] == sum(pools.values()) and max(pools.values(), default=0) <= q and
          evidence["upper"] == min(len(people), 3*q), "Invalid CS quotas")
    expected = dict(affected=affected, unaffected=retained, recovered=recovered,
                    unresolved=affected-recovered, first_service=filled, switched_registrations=changes,
                    unrelated_changed=0, newly_unserved=0, held_over=retained+recovered,
                    historically_unserved=len(people)-affected-retained)
    check(all(result[k] == v for k, v in expected.items()), "Service was recategorized")
    missing = evidence["missing_finals"] - sum(routes[j]["later"]["p99_home"] for j in after if j is not None)
    check(missing >= 0, "Negative outstanding finals")
    return dict(complete=total, recovered=recovered, first=filled, pending=affected-recovered, switches=changes,
                missing_finals=missing, external_pairs=held["external_component_pair_days"],
                resolved=dict(reasons)), after, again


def austin_cell(panel, prior, i):
    cell = panel["cells"][i]
    n, q = cell["N"], cell["q"]
    people = demand(panel, prior, i)
    routes = panel["cert"]["routes"]
    check(len(people) == n and prior["cells"][i]["q"] == q, "Changed Austin grid")
    before = sum(p is not None for p in people)
    affected = sum(bool(p and p["flags"]) for p in people)
    flags = Counter(t for p in people if p for t in p["flags"])
    bound, empty = cuts(people, q)
    check(bound == cell["ceilings"]["restricted_retained"], "Restricted cut failed")
    stages = {}
    old = None
    for key in STAGES:
        summary, after, again = phase(people, routes, cell["stages"][key], old, q, key)
        if key == "reselect":
            old = after
        stages[key] = summary
    residual = stages["residual"]
    limit = min(n-before, min(n, 3*q)-bound["upper"])
    check(residual["recovered"] + before - affected == bound["upper"] and
          0 <= residual["first"] <= limit and 0 <= empty <= bound["excluded"] and
          stages["freeze"]["recovered"] == stages["ugs"]["recovered"] == 0,
          "Unreconciled Austin stages")
    edition, rotation, walk = panel["key"]
    return dict(edition=edition, rotation=rotation, walk=walk, N=n, q=q, before=before,
                affected=affected, flags=dict(flags), bound=bound, empty=empty,
                ticket=tickets(people, cell["ticket"]), stages=stages, work=workload(routes, again),
                first_limit=limit)


def austin(archive, control):
    check(archive["source"]["v1b"] == HASHES["control"] and
          tuple(control["fields"]) == METRICS and
          archive["pass_95"] is control["pass_95"] is None and
          archive["evidence_type"] == control["evidence_type"] == "public_simulation",
          "Unreviewed Austin reference")
    keys = product(("print", "direct", "index", "syllabus"),
                   ("calendar_week", "meeting_index"), (0, 10, 15))
    cells = []
    for current, prior, key in zip(archive["panels"], control["panels"], keys, strict=True):
        check(current["key"] == prior["key"] == list(key) and
              current["cert"]["controls"] == prior["cert"]["controls"] and
              current["cert"]["routes"][:len(prior["cert"]["routes"])] == prior["cert"]["routes"] and
              [(c["N"], c["q"]) for c in current["cells"]] ==
              list(product((12, 48, 120), (1, 8, 16))), "Missing or repeated Austin panel")
        for i in range(9):
            cells.append(austin_cell(current, prior, i))
    totals = {k: sum(c[k] for c in cells) for k in ("N", "before", "affected", "empty", "first_limit")}
    totals.update({k: sum(c["stages"]["residual"][k] for c in cells)
                   for k in ("recovered", "pending", "first", "complete")})
    totals["tight"] = sum(c["stages"]["residual"]["first"] == c["first_limit"] for c in cells)
    totals["worse"] = sum(c["work"][0]["worse"] for c in cells if c["work"])
    check(totals["worse"] == totals["recovered"], "Original long-gap comparison changed")
    return dict(cells=cells, totals=totals, formal=OFFICIAL.copy(), evidence_type="public_simulation",
                term="2026-fall", real_seats=None, verified_staff=None, metrics=list(METRICS))


def irvine(source):
    check(source["term"] == "2014-spring" and source["evidence_type"] == "real_partial" and
          source["status"] == "reference_only" and all(source[k] is None for k in
          ("N", "K", "hard_violations", "pass_95")), "Changed Irvine scope")
    dates = []
    for snapshot, date in zip(source["archive"],
                              ("2014-02-14", "2014-02-21", "2014-02-28", "2014-05-02"), strict=True):
        pages, total = snapshot["by_page"], snapshot["total"]
        check(snapshot["date"] == date and len(pages) == 124, "Incomplete date or page index")
        info = take(total, "codes ug requests own below wl_sum queue_visible queue_off queue_na")
        for k, expected in info.items():
            values = [v[k] for v in pages if v[k] is not None]
            check((sum(values) if values else None) == expected, "Page mismatch for " + k)
        linked = snapshot["links"]["undergraduate"]
        flags = linked["declared_flags"]
        check(linked["authorized_free_seats"] is None and
              (total["wl_sum"] is None) == (total["queue_visible"] == 0) and
              linked["closed"] == sum(linked["size"].values()) and
              linked["closed_codes"] == sum(int(k)*n for k, n in linked["size"].items()) and
              linked["closed"] - linked["aligned_max"] == flags["different_cap"] and
              linked["aligned_repeated_sum"] >= 2*linked["aligned_once_sum"] > 0 and
              total["queue_visible"] + total["queue_off"] + total["queue_na"] == total["ug"],
              "Inconsistent cross-list groups")
        dates.append(dict(date=date, **info, **take(linked, "closed closed_codes aligned_max "
                          "aligned_repeated_sum aligned_once_sum authorized_free_seats size"),
                          mismatch=flags["different_cap"], residual=flags.get("enrollment_residual", 0)))
    sample = source["reservations"]
    feb, may, model = (sample[k] for k in ("february", "may", "model"))
    check(sample["authorized_capacity"] is None and sample["page"] == 94 and
          sample["course"] == "7" and sample["component"] == "Sem" and
          feb["codes"] == may["codes"] == 12 and feb["max_histogram"] == {"20": 12} and
          feb["max_sum"] == 240 and feb["held_each"] == 10 and
          may["max_histogram"] == {"10": 12} and may["max_sum"] == 120 and
          may["held_each"] is None, "Changed seminar sample")
    bins = feb["by_status_enrollment"]
    status = Counter()
    # Every possible count of new enrollees in each OPEN section is feasible
    # under the illustrative reservation rule alone. Keep all reachable totals.
    space = {(0, 0)}
    for code, n, copies in bins:
        status[code] += copies
        if code == "OPEN":
            for _ in range(copies):
                space = {(x+new, y+max(0, 20-n-max(0, 10-new)))
                         for x, y in space for new in range(n+1)}
    lo, hi = model["continuing_min"], model["continuing_max"]
    check(status == feb["statuses"] == {"NewOnly": 3, "OPEN": 9} and
          max(n for code, n, _ in bins if code == "OPEN") == 8 and
          all(n == 10 for code, n, _ in bins if code == "NewOnly") and
          feb["enrollments"] == sum(n*m for _, n, m in bins) and
          space == {(x, lo+x) for x in range(hi-lo+1)}, "Reservation bounds changed")
    return dict(dates=dates, feb=take(feb, "codes max_sum enrollments requests held_each "
                "by_status_enrollment"), may=take(may, "max_sum enrollments requests above_max held_each"),
                lo=lo, hi=hi, formal=OFFICIAL.copy(), evidence_type=source["evidence_type"],
                term=source["term"], authorized_capacity=None)


def add_bound(austin_result, source):
    """Join the later protection test without overwriting the four historical stages."""
    check(source["source"]["earlier"]["parent"] == HASHES["austin"]
          and source["pass_95"] is None and source["evidence_type"] == "public_simulation",
          "Mobility release lost its original reference")
    later = [(p["key"], c) for p in source["panels"] for c in p["cells"]]
    for current, (key, record) in zip(austin_result["cells"], later, strict=True):
        row = record["analysis"]
        end = current["stages"]["residual"]
        q = current["q"]
        spare = current["first_limit"] - end["first"]
        check(key == [current["edition"], current["rotation"], current["walk"]] and
              q == record["q"] and row["N"] == current["N"] and row["K"] == end["complete"]
              and (row["affected"], row["recovered"], row["unresolved"], row["old_first"]) ==
              (current["affected"], end["recovered"], end["pending"], end["first"])
              and spare == record["headroom"] and
              record["upper"] == row["extra"] == row["newly_unserved"] == row["switches"] ==
              record["audit"]["hard_violations"] == 0 and not record["edits"],
              "The later Austin check does not preserve the earlier assignment")
        current["mobility"] = dict(arithmetic_spare=spare, additional_bound=record["upper"],
                                   added=row["extra"], moves=row["switches"])
        if spare:
            proof = record["proof"]["selected"]
            check(proof["floors"] == [2, 1, 1] and proof["support"] == [17, 58, 1142]
                  and proof["stock"] == 3*q and row["retained"] == row["old_first"] == q
                  and (proof["stock"]-sum(proof["floors"][:2])*q)//proof["floors"][2]
                  == proof["upper"] == record["upper"], "Invalid Austin bound")
            current["mobility"].update(minimum_claims=proof["floors"], stock=proof["stock"])
        else:
            check(record["proof"] is None, "Unexpected second bound")
    return austin_result


def build():
    result = add_bound(austin(read("austin"), read("control")), read("mobility"))
    return dict(berkeley=berkeley(read("berkeley")), austin=result,
                irvine=irvine(read("irvine")), releases=HASHES.copy())
