"""Independent finite graph, membership and raw timetable tests for teaching cuts."""
from itertools import combinations, product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from . import duty_cases, faculty_cut as cut, fresh_audit, new_offerings_audit as synthetic
from .oracle import require


def graphs():
    count = 0
    for n, m in product(range(4), repeat=2):
        for membership in product((0, 1), repeat=n * m):
            edges = {i: tuple(j for j in range(m) if membership[i*m + j]) for i in range(n)}
            counts = set()
            for row in product(*[(None, *edges[i]) for i in range(n)]):
                counts.add(tuple(row.count(t) for t in range(m)))
            for limits in product(range(3), repeat=m):
                caps = dict(enumerate(limits))
                exact = max(sum(row) for row in counts if all(x <= y for x, y in zip(row, limits, strict=True)))
                proof = cut.matching(edges, caps)
                cut.verify_matching(edges, caps, proof)
                require(len(proof["assignment"]) == exact, "Capacity matching not maximal")
                count += 1
    return count


def unions():
    count = 0
    for n, m in product(range(4), repeat=2):
        for membership in product((0, 1), repeat=n * m):
            roster = [{sid for sid in range(m) if membership[u*m + sid]} for u in range(n)]
            for k in range(m + 1):
                exact = min(sum(not r.isdisjoint(missing) for r in roster)
                            for missing in combinations(range(m), k))
                estimate = cut.union_floor(range(m), k, roster)
                require(0 <= estimate["min_unserved"] <= exact, "Union lower bound too large")
                count += 1
    return count


def redundant():
    """Two interchangeable offerings for one course, with just one staff position."""
    d = f.system("redundant", 3)
    d["courses"] = [f.course("X")]
    d["rooms"] = [f.building("R", 3)]
    d["teachers"] = [f.staff("T", ["X"], max_sections=1)]
    d["students"] = [f.person(f"P{i}", ["X"]) for i in range(3)]
    d["sections"] = [f.section("X" + str(i), "X", [f.option("a", "M1", "R", "T", 3)]) for i in range(2)]
    return d


def variants():
    yield "redundant", redundant(), set(), None
    yield "alternative", duty_cases.sharing("alternative"), set(), None
    for key in ("term", "daily", "weekly", "variable", "withdrawal", "finished", "lock", "team", "duplicate"):
        d = fresh_audit.miniature("safe")
        x, y = d["sections"]
        a, b = d["teachers"]
        x["required"] = y["required"] = False
        y["options"][0].update(pattern="M2", teachers=["T0"])
        absent, effective = set(), None
        if key in ("term", "daily", "weekly", "variable"):
            limit = dict(term="max_minutes", daily="max_daily", weekly="max_weekly", variable="max_daily")[key]
            a[limit] = 120 if key == "term" else 60
            if key == "variable":
                y["options"].append(f.option("Tuesday", "T1", "H1", "T0", 1))
        elif key == "team":
            y["options"][0]["teachers"].append("T1")
            a["max_sections"] = 1
        elif key == "lock":
            d["students"][0]["locked_sections"] = ["S-X"]
            a["max_sections"] = 1
        elif key == "duplicate":
            d["students"] = [f.person(f"P{i}", ["X", "Y"]) for i in range(3)]
            a["max_sections"] = 0
        elif key in ("withdrawal", "finished"):
            y["options"][0]["teachers"] = ["T1"]
            absent = {"T0"}
            effective = "2026-09-14" if key == "finished" else "2026-09-07"
            if key == "finished":
                d["patterns"]["M1"] = [dict(date="2026-09-07", start="09:00", end="10:00")]
        yield key, d, absent, effective


def enumerate_raw(d, absent, effective, exposed):
    # Apply actual future unavailability so the independent checker enforces
    # the raw incident. The cut only reads the original offers.
    trial = dict(d, teachers=[dict(t, unavailable=[f.slot("MTWRFSU", "00:00", "24:00", first=effective)])
                              if t["id"] in absent else t for t in d["teachers"]])
    seats = list(synthetic.people_options(trial))
    options = [[None, *(v["id"] for v in s["options"])] for s in trial["sections"]]
    checked = valid = 0
    top = best = None
    complete_positions = set()
    initial = digest(trial)
    for positions, enrollment in product(product(*options), product(*seats)):
        chosen = {s["id"]: x for s, x in zip(d["sections"], positions, strict=True) if x}
        rows = {p["id"]: choices for p, choices in zip(d["students"], enrollment, strict=True)}
        answer = audit(trial, dict(input_hash=initial, open=chosen, assignments=rows), affected=exposed)
        checked += 1
        if not answer["valid"]:
            continue
        valid += 1
        k = answer["K"]
        top = max(k, top or 0)
        missing = {u for u, code in answer["outcomes"].items() if not code["complete"]}
        if missing <= exposed:
            best = max(best or 0, len(exposed) - len(missing))
        if k == answer["N"]:
            complete_positions.add(tuple(sorted(chosen)))
    return dict(trials=checked, valid=valid, maximum=top, intact_maximum=best, full_grids=len(complete_positions))


def miniatures():
    results = []
    for key, doc, absent, cutoff in variants():
        exposed = {"P1", "P2"}
        bound = cut.diagnose(doc, absent=absent, cutoff=cutoff, affected=exposed)
        actual = enumerate_raw(doc, absent, cutoff, exposed)
        methods = {}
        for mode, data in bound["methods"].items():
            limits = data["limits"]
            require(actual["valid"] and limits["overall_upper"] >= actual["maximum"],
                    "Actual coverage exceeds the staffing limit")
            if actual["intact_maximum"] is not None:
                require(limits["protectable_by_cut"] and limits["affected_upper"] >= actual["intact_maximum"],
                        "A protected student was wrongly excluded")
            methods[mode] = dict(deficit=data["proof"]["deficit"], **limits)
        results.append(dict(name=key, **actual, methods=methods, omitted=bound["omitted"], pass_95=None))
    return results


def exhaustive():
    return dict(graphs=graphs(), rosters=unions(), schedules=miniatures(), pass_95=None)
