"""One shared projection of public USC evidence for the desk and the English reader."""
from __future__ import annotations

from ..catalogs.pathways.reach15 import fall, ordinal, usc
from ..catalogs.verify import require


def profiles(directory):
    """Keep the school sample separate from directory counts and fall observations."""
    observed = ordinal.verify()
    stamp, courses = fall.matches()
    require(ordinal.summary(observed) == directory["ordinal_semesters"] and
            fall.summary(courses) == directory["fall_display"], "USC comparison does not match this release")
    facts = usc.verify()
    result = {}
    for item in observed:
        terms = []
        for term in item["terms"]:
            checked = ordinal.classify(term)
            year, sem = term["year"], term["semester"]
            terms.append(dict(year=year, semester=sem, **checked))
        result[item["program_id"]] = dict(degree=item["degree"], source=item["source"], title=item["title"],
            edition=item["edition"], units=item["degree_units"], terms=terms)
    shared, = [pair for pair in fall.pair_checks(courses) if pair["shortest_gap"] is not None]
    matched = [r for r in courses if r["section"] in shared["sections"]]
    require(len(matched) == 2 and all(len(r["meetings"]) == 1 for r in matched), "Review the shared day")
    first, second = sorted(matched, key=lambda row: row["meetings"][0]["start"])
    a, b = first["meetings"][0], second["meetings"][0]
    gap = fall.minutes(b["start"]) - fall.minutes(a["end"])
    require(a["days"] == b["days"] == "M" and gap == shared["shortest_gap"] == 10 and
            first["label"] == "graduate_first" and
            all(c["eligible"] is c["room"] is c["available_seats"] is None for c in courses),
            "Review the conditional USC connection")
    result[usc.PID]["fall"] = dict(source=fall.SOURCE, policy=fall.HANDBOOK, bands=fall.usc_levels.SOURCE,
        observed=stamp, summary=directory["fall_display"], courses=courses,
        gap=dict(day="Mon", year=shared["year"], semester=shared["semester"], minutes=gap,
                 before=first["code"], after=second["code"], end=a["end"], start=b["start"]),
        examples=[dict(year=t["year"], semester=t["semester"], number=t["example_number"],
                       url=t["course_url"]) for t in facts["terms"]])
    return result
