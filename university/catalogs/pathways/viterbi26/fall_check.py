"""Independent weekly-screen replay using original section rows and a Boolean interval model."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from ortools.sat.python import cp_model

from ....policies import usc
from ...verify import require
from ..viterbi import records as old
from . import records as new


def times(section, gap):
    for span in section["intervals"]:
        a, b = span["start"].split(":"), span["end"].split(":")
        for day in span["days"]:
            base = 1500 * ord(day)
            yield base + 60 * int(a[0]) + int(a[1]), base + 60 * int(b[0]) + int(b[1]) + gap


def recover(c, raw):
    """A list of component-to-section maps for each named choice in this cell."""
    if c["kind"] not in ("single", "one_of", "menu"):
        return None
    numbers = list(map(float, c["units"].split("-")))
    choices = {}
    for title in c["codes"]:
        key = title.upper()
        if key not in raw:
            if not title.endswith("L"):
                continue
            key = key[:-1]
            if not any(r["component"] in ("Lecture/Lab", "Lab") for r in raw.get(key, [])):
                continue
        source = raw[key]
        tags = {r["component"] for r in source}
        if not (tags in ({"Lecture/Lab"}, {"Lecture/Discussion"}) or
                ("Lecture" in tags and tags <= {"Discussion", "Lab", "Lecture", "Quiz"})):
            continue
        if len({r["section"] for r in source}) < len(source) or any(r["identity_conflict"] for r in source):
            continue
        if any(r["units_max"] != 0 for r in source if "Lecture" not in r["component"]):
            continue
        pools = {tag: {} for tag in tags}
        for r in source:
            if not r["fixed"]:
                continue
            if "Lecture" in r["component"]:
                if r["units_min"] is None or r["units_min"] > max(numbers) or r["units_max"] < min(numbers):
                    continue
            pools[r["component"]][r["section"]] = r
        if all(pools.values()):
            choices[key] = pools
    return choices


def schedule(rebuilt, gap):
    """Use section booleans, not the driver's candidate products or bitset overlap test."""
    if not rebuilt:
        return None
    model = cp_model.CpModel()
    courses, seats, spans = defaultdict(list), defaultdict(list), []
    for i, choices in rebuilt.items():
        selected = []
        for key, pools in choices.items():
            flag = model.new_bool_var(f"{i}/{key}")
            selected.append(flag)
            courses[key].append(flag)
            for component, pool in pools.items():
                parts = []
                for sid, r in pool.items():
                    literal = model.new_bool_var(f"{i}/{component}/{sid}")
                    seats[sid].append(literal)
                    parts.append(literal)
                    # Consecutive blocks of the same listing need no travel to themselves.
                    blocks = []
                    for a, b in sorted(times(r, gap)):
                        if blocks and blocks[-1][1] >= a:
                            blocks[-1][1] = max(b, blocks[-1][1])
                        else:
                            blocks.append([a, b])
                    for a, b in blocks:
                        spans.append(model.new_optional_fixed_size_interval_var(a, b-a, literal, ""))
                model.add(sum(parts) == flag)
        if not selected:
            return False
        model.add_exactly_one(selected)
    for variables in [*courses.values(), *seats.values()]:
        if len(variables) > 1:
            model.add_at_most_one(variables)
    model.add_no_overlap(spans)
    run = cp_model.CpSolver()
    run.parameters.num_search_workers = 1
    run.parameters.random_seed = 261220
    run.parameters.max_time_in_seconds = 10
    status = run.solve(model)
    require(status in {cp_model.OPTIMAL, cp_model.FEASIBLE, cp_model.INFEASIBLE}, "independent check inconclusive")
    return status != cp_model.INFEASIBLE


def check_example(by_row, gap, sample):
    require(sample and set(map(int, sample)) == set(by_row), "missing row")
    seen, used, blocks = set(), set(), []
    for key, (label, ids) in sample.items():
        choices = by_row[int(key)]
        require(label not in seen and label in choices, "reused or inadmissible choice")
        seen.add(label)
        group = choices[label]
        require(len(ids) == len(set(ids)) == len(group), "wrong bundle size")
        for pool in group.values():
            hit = set(ids).intersection(pool)
            require(len(hit) == 1 and hit.isdisjoint(used), "component omitted or duplicated")
            sid = hit.pop()
            used.add(sid)
            blocks.extend((a, b, sid) for a, b in times(pool[sid], gap))
    for (a, b, i), (c, d, j) in combinations(blocks, 2):
        require(i == j or d <= a or b <= c, "interval collision")


def replay(terms, *, exhaustive=True):
    raw = defaultdict(list)
    for row in usc.sections("campus"):
        raw[row["course"]].append(row)
    expected = {}
    for p in old.load_paths() + new.load_paths():
        for t in p["terms"]:
            if t["season"] == "fall":
                found = {i: recover(c, raw) for i, c in enumerate(t["items"], 1)}
                expected[p["id"], t["year"]] = found
    require(len(terms) == len(expected), "incomplete term list")
    counts = Counter()
    for result in terms:
        key = result["path"], result["year"]
        require(key in expected, "duplicate or unknown term")
        cells = expected.pop(key)
        rows = {i: m for i, m in cells.items() if m is not None}
        require(result["outside_screen"] == [i for i in cells if i not in rows], "scope")
        require(result["cells"] == len(cells) and result["closed_labels"] == len(rows), "row count")
        require(all(result[k] is None for k in ("N", "K", "registration_approved")), "wrong evidence")
        for gap in (0, 15):
            branch = result[f"screen_{gap}"]
            example = result[f"weekly_example_{gap}"]
            conflict = result[f"conflict_{gap}"]
            nonempty = {int(k) for k, n in result[f"domain_counts_{gap}"].items() if n}
            require(set(map(int, result[f"domain_counts_{gap}"])) == set(rows), "wrong options")
            if branch == "weekly_witness":
                check_example(rows, gap, example)
            else:
                require(example is None, "unexpected example")
            if exhaustive:
                actual = {i: row for i, row in rows.items() if schedule({i: row}, gap)}
                require(nonempty == set(actual), "wrong active rows")
                fit = schedule(actual, gap)
                state = ("no_closed_label_rows" if not rows else "unresolved_rows" if len(actual) != len(rows)
                         else "weekly_witness" if fit else "no_weekly_combination")
                require(branch == state, "independent weekly feasibility check")
                require(bool(conflict) == (fit is False), "conflict mismatch")
                if conflict:
                    require(set(conflict) <= actual.keys() and len(set(conflict)) == len(conflict), "bad conflict")
                    require(schedule({i: actual[i] for i in conflict}, gap) is False, "spurious conflict")
                    for length in range(2, len(conflict)):
                        for sub in combinations(actual, length):
                            require(schedule({i: actual[i] for i in sub}, gap), "smaller conflict")
            counts[branch] += 1
    require(not expected, "missing path")
    return dict(counts)
