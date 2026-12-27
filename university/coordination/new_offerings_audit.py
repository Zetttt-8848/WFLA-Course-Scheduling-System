"""Check exact offer equivalence, two raw audit inputs and tiny complete domains."""
from __future__ import annotations

from itertools import product

from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest, freeze
from . import duty_cases, fresh_audit, new_offerings as solver
from .oracle import require


def canonical(doc):
    data = {k: v for k, v in doc.items() if k != "published"}
    sections = sorted(doc["sections"], key=lambda x: x["id"])
    data["sections"] = [dict(sec, options=sorted(sec["options"], key=lambda o: o["id"])) for sec in sections]
    return digest(data)


def compare(original, blind):
    before = canonical(original)
    require(before == canonical(blind) and "published" not in blind, "Unauthorized input change")
    return dict(canonical=before, demand=digest(blind["students"]),
                resources=digest([blind["teachers"], blind["rooms"], blind["calendar"], blind["patterns"]]),
                options=sum(len(s["options"]) for s in blind["sections"]),
                published_removed=len(original.get("published", {})))


def dual(original, plan, checked):
    if plan is None:
        require(checked is None, "Audit result with no witness")
        return None
    restored = dict(plan, input_hash=digest(original))
    assessment = audit(original, restored)
    require(assessment["valid"] and checked["valid"] and not assessment["hard_violations"] and
            checked == assessment, "Original and blinded campus audits disagree")
    changes = sum(original.get("published", {}).get(sid) != oid for sid, oid in restored["open"].items())
    return dict(verified=True, fields=sorted(assessment), complete=digest(assessment),
                original_plan=digest(restored), outcomes=digest(assessment["outcomes"]),
                assignments=digest(restored["assignments"]), open=digest(restored["open"]),
                different_open_options=changes)


def altered(name):
    if name == "alternative":
        return duty_cases.sharing(name)
    if name == "directed":
        doc = f.joint_demo(2)
        doc["rooms"][1]["building"] = "North"
        doc["travel"] = {"Centre": {"North": 15}, "North": {"Centre": 0}}
        doc["sections"][1]["options"].append(f.option("later", "M3", "L", "U", 2))
        return doc
    doc = fresh_audit.miniature("safe")
    doc["school_id"] = "offers-" + name + ".example"
    x, y = doc["sections"]
    first, _, last = doc["students"]
    if name == "lock":
        x["locked"] = "only"
        x["options"].append(f.option("other", "M3", "H1", "T1", 2))
    elif name == "reservation":
        x["reserves"] = {"priority": 2}
        first["tags"] = ["priority"]
    elif name == "team":
        y["options"][0].update(teachers=["T0", "T1"], pattern="M2")
    elif name == "availability":
        doc["teachers"][0]["unavailable"] = [f.slot("M", "09:00", "10:00")]
        x["options"].append(f.option("later", "M2", "H0", "T0", 2))
    elif name == "pool":
        doc["seat_pools"] = [dict(id="shared", sections=["S-X", "S-Y"], capacity=2,
                                  source="Shared enrollment ceiling in a miniature")]
    elif name == "alias":
        doc["courses"][0]["aliases"] = ["X-OTHER"]
        first["requests"][0]["courses"] = ["X-OTHER"]
    elif name in ("empty", "blocked"):
        y["required"] = name == "blocked"
        doc["teachers"][1]["unavailable"] = [f.slot("M", "08:00", "12:00")]
    elif name in ("access0", "access1"):
        # These two cases have identical staffing and clock restrictions.
        # The physically admissible room changes only for one learner.
        y["options"][0]["pattern"] = "M2"
        y["options"].append(f.option("alternative", "M2", "H0", "T1", 1))
        last["features"] = ["level"]
        doc["rooms"][int(name[-1])]["features"] = ["level"]
    else:
        raise ValueError(name)
    return doc


EXTRA = ("lock", "reservation", "team", "availability", "pool", "alias", "alternative",
         "empty", "blocked", "directed", "access0", "access1")


def examples():
    for name in fresh_audit.TINY:
        yield name, fresh_audit.miniature(name)
    for name in EXTRA:
        yield name, altered(name)


def people_options(doc):
    """Only on the finite micro systems. Compare all mandatory or alternative package subsets."""
    names = {alias: c for c in doc["courses"] for alias in (c["id"], *c.get("aliases", ()))}
    for p in doc["students"]:
        requests = []
        for r in p["requests"]:
            require(r.get("count", 1) == 1, "Micro domain expects one unit per request")
            options = [None]
            for course in r["courses"]:
                spec = names[course]
                components = spec["components"]
                choices = [[s["id"] for s in doc["sections"] if
                            s["course"] == spec["id"] and s["component"] == component]
                           for component in components]
                options.extend((r["id"], [dict(course=course, sections=list(bundle))])
                               for bundle in product(*choices))
            requests.append(options)
        yield [dict(item for item in row if item is not None) for row in product(*requests)]


def enumerate_all(doc):
    menus = [[None, *(x["id"] for x in s["options"])] for s in doc["sections"]]
    packages = list(people_options(doc))
    h = digest(doc)
    valid = checked = 0
    best = None
    for opened, roster in product(product(*menus), product(*packages)):
        grid = {s["id"]: oid for s, oid in zip(doc["sections"], opened, strict=True) if oid}
        enrolled = {p["id"]: row for p, row in zip(doc["students"], roster, strict=True)}
        score = audit(doc, dict(input_hash=h, open=grid, assignments=enrolled))
        checked += 1
        if score["valid"]:
            valid += 1
            best = max(score["K"], best if best is not None else 0)
    return dict(trials=checked, valid=valid, K=best)


def exhaustive():
    rows = []
    for name, original in examples():
        blind = solver.without_hints(original)
        pair = compare(original, blind)
        expected = enumerate_all(original)
        m = freeze(blind, variant="stress")
        dispatch = solver.solve(blind, seed=m["seed"], **m["limits"])
        checked, summary, proof = solver.review(blind, m, dispatch)
        restored = dual(original, dispatch["plan"], checked)
        require(summary["K"] == expected["K"], "Exhaustive coverage differs in " + name)
        signal = dispatch["proposal"]
        rows.append(dict(name=name, pair=pair, **expected, solver=dispatch["status"],
                         route=dispatch["route"], proposed=signal["status"],
                         grid=signal["details"].get("positions"), verified=bool(restored),
                         fast_certificate=proof is not None, pass_95=None))
    pair = [r for r in rows if r["name"].startswith("access")]
    require(len(pair) == 2 and pair[0]["grid"] == pair[1]["grid"] and
            {r["route"] for r in pair} == {"constructed", "joint"} and
            all(r["K"] == 3 for r in pair), "The two symmetric access exercises must require different rooms")
    return rows
