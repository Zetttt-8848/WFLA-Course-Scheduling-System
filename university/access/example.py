"""A small linked course, a shared seminar and existing registrations."""
from ..campus import fixtures as f
from ..campus.protocol import digest


def example():
    """Four cohorts use one physical pool. Two of five protected places are claimable."""
    doc = f.cross_listed(eligible=2)
    doc.update(school_id="additions.example")
    doc["courses"].append(f.course("SEM"))
    doc["teachers"].append(f.staff("W", ["SEM"]))
    doc["sections"].append(f.section("SEM1", "SEM", [f.option("writing", "W1", "R", "W", 24)],
                                     required=True))
    doc["published"]["SEM1"] = "writing"
    assignments = {}
    for i, p in enumerate(doc["students"]):
        p.update(year=str(i % 4 + 1), graduating=i % 4 == 3, min_credits=6, max_credits=6)
        label = p["requests"][0]["courses"][0]
        p["majors"] = ["Design" if label == "X" else "Science"]
        if i in (4, 5):
            p["majors"].append("Writing")
        p["disciplines"] = [p["majors"][0], "Writing"]
        p["requests"].append(dict(id="R2", courses=["SEM"]))
        held = {}
        if 5 <= i < 15:
            held["R1"] = [dict(course=label, sections=["A1", "L1"])]
        if i < 8:
            held["R2"] = [dict(course="SEM", sections=["SEM1"])]
        assignments[p["id"]] = held
    return doc, dict(input_hash=digest(doc), open=dict(doc["published"]), assignments=assignments)
