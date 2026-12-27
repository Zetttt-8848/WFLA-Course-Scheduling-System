"""Tiny physical, registration and peer-only changes under the raw campus checker."""
from ..campus import fixtures as f
from ..campus.audit import audit
from ..campus.protocol import digest
from . import physical_changes as model


def example():
    raw = f.system("position", 2)
    raw["patterns"]["copied"] = [f.slot("M", "09:00", "10:00")]
    raw["teachers"] = [f.staff("A", ["X"]), f.staff("B", ["X"])]
    raw["courses"] = [f.course("X")]
    raw["rooms"] = [f.building("base", 4), f.building("near", 4),
                    f.building("far", 4, "Annex", "Remote")]
    raw["students"] = [f.person("P" + str(i), ["X"]) for i in range(2)]
    openings = [
        f.option("original", "M1", "base", "A", 2), f.option("copied", "copied", "base", "A", 2),
        f.option("retimed", "M2", "base", "A", 2), f.option("nearby", "M1", "near", "A", 2),
        f.option("remote", "M1", "far", "A", 2), f.option("replacement", "M1", "base", "B", 2),
        f.option("larger", "M1", "base", "A", 3)]
    raw["sections"] = [f.section("only", "X", openings, required=False)]
    schedules = {}
    for key in [*(v["id"] for v in openings), "closed"]:
        closed = key == "closed"
        choices = {p["id"]: {} if closed else {"R1": [dict(course="X", sections=["only"])]}
                   for p in raw["students"]}
        plan = dict(input_hash=digest(raw), open={} if closed else {"only": key}, assignments=choices)
        schedules[key] = model.build(raw, plan, audit(raw, plan))
    return schedules


def paired_sections():
    d = f.system("discussion", 4)
    d["teachers"] = [f.staff(tid, ["X"]) for tid in ("lead", "D0", "D1")]
    d["rooms"] = [f.building(id_, 4) for id_ in ("hall", "left", "right")]
    d["students"] = [f.person("P" + str(i), ["X"]) for i in range(4)]
    permitted = [dict(id="paired" + str(i), sections=["L", "D" + str(i)], source="Synthetic linkage")
                 for i in range(2)]
    d["courses"] = [f.course("X", components=["LEC", "DIS"], registration_sets=permitted)]
    d["sections"] = [
        f.section("L", "X", [f.option("class", "M1", "hall", "lead", 4)]),
        f.section("D0", "X", [f.option("class", "M2", "left", "D0", 2)], component="DIS"),
        f.section("D1", "X", [f.option("class", "M2", "right", "D1", 2)], component="DIS")]
    schedules = []
    for groups in ((0, 0, 1, 1), (0, 1, 0, 1)):
        choices = {p["id"]: {"R1": [dict(course="X", sections=["L", "D" + str(group)])]}
                   for p, group in zip(d["students"], groups, strict=True)}
        plan = dict(input_hash=digest(d), open={s["id"]: "class" for s in d["sections"]}, assignments=choices)
        schedules.append(model.build(d, plan, audit(d, plan)))
    return schedules


def exercises():
    plans = example()
    result = {k: model.paired(plans["original"], view) for k, view in plans.items()}
    result["missing"] = model.paired(plans["original"], None)
    result["linked"] = model.paired(*paired_sections())
    return result
