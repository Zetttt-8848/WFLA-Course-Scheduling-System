"""Extract public course edition, weekly formats, unit quantity and partial relationship trees."""
from __future__ import annotations

from decimal import Decimal
from itertools import product
from math import prod
import re

from ...model import digest
from ...verify import require
from ..westwood import source, tree
from .targets import slug

FORMATS = ("primary_format", "secondary_format", "additional_format")
FIELDS = ("code", "course_level", "version_name", "published_in_handbook", "status", "grading_schema",
          *FORMATS, "credit_points_header", "requisites", "description")
MARKS = {
    "requisite": r"\brequisit|\bprerequisit", "enforced": r"\benforced",
    "corequisite": r"co-?requisite|concurrent", "recommended": r"recommended|advised",
    "limited": r"\blimited to|restric", "exclusion": r"not open|credit for both|no credit|credit is not",
    "grade": r"grade of", "consent": r"consent|permission", "placement": r"placement",
    "multiple_listing": r"multiple.list|same as |equivalent", "repeat": r"repeatable|repeated|repetition",
}
REGULAR = {"Lecture", "Discussion", "Laboratory", "Tutorial", "Seminar", "Studio", "Field trip",
           "Fieldwork", "Activity", "Practice", "Lecture/Demonstration", "Performance", "Research Group Meeting"}
RELATIONS = {"prerequisite": "Prerequisite", "corequisite": "Co-requisite",
             "paired": "Requisite that may be taken concurrently"}


def minutes(value):
    """Numeric durations only. Never parse an unknown label as zero."""
    if m := re.fullmatch(r"Hours per week:\s*(\d+(?:\.\d+)?) hours?", value):
        count = Decimal(m[1]) * 60
        if 0 < count <= 60 * 168 and int(count) == count:
            return int(count)
    return None


def units(value):
    if m := re.fullmatch(r"(\d+(?:\.\d+)?) units?", value):
        return [float(m[1])] * 2
    if m := re.fullmatch(r"(\d+(?:\.\d+)?) (?:-|to) (\d+(?:\.\d+)?) units?", value):
        low, high = map(float, m.groups())
        if low <= high:
            return [low, high]
    return None


def activity(item, role, n, code, description):
    name = item["activity_type"]
    require(name in REGULAR or name == "Outside study", "new activity type")
    require(item["type"]["value"] == role, "format role changed")
    value = item["duration_display"] or ""
    low = high = minutes(value)
    why = "printed_weekly_hours" if low else "review_missing_or_nonstandard"
    if m := re.fullmatch(r"Hours per week:\s*(\d+(?:\.\d+)?) to (\d+(?:\.\d+)?) hours?", value):
        low, high = [minutes(f"Hours per week: {n} hours") for n in m.groups()]
        require(low and high and low < high, "nonstandard weekly range")
        why = "printed_weekly_range"
    if m := re.fullmatch(r"Hours per week: (\d+) minutes hours", value):
        require(f"{name.lower()}, {m[1]} minutes" in description.lower() and int(m[1]) > 0,
                "exception lost corroboration")
        low = high = int(m[1])
        why = "corroborated_minutes_in_description"
    conditional = bool(re.search(re.escape(name) + r"[^.;]{0,60}\b(?:when|if) scheduled\b", description, re.I))
    return {"role": role, "position": n, "activity": name, "mode": item["format"]["label"],
            "conditional": conditional, "min_minutes": 0 if conditional and low else low,
            "max_minutes": high, "basis": why}


def requirements(group):
    op = group["parent_connector"]["value"]
    require(op in ("AND", "OR"), "unsupported grouping operator")
    refs = []
    for position, r in enumerate(group["relationships"], 1):
        code, version, url = (r["academic_item_" + k] for k in ("code", "version_name", "url"))
        require(r["academic_item_type"]["value"] == "subject" and tree.CODE.fullmatch(code)
                and url == f"/course/{version[:4]}/{slug(code)}", "prerequisite label")
        refs.append([position, int(r["order"]), code, version, url])
    children = [requirements(g) for g in group["containers"]]
    require(refs or children, "empty prerequisite group")
    return {"op": op, "refs": refs, "children": children}


def bundles(group, limit=1000):
    """Diagnostic interpretation of displayed AND/OR groups. May omit conditions only present in prose."""
    direct = [[(v[2],)] for v in group["refs"]]
    layers = direct + [list(bundles(c, limit)) for c in group["children"]]
    count = (prod if group["op"] == "AND" else sum)(len(x) for x in layers)
    require(count <= limit, "too many label bundles")
    if group["op"] == "AND":
        for choices in product(*layers):
            yield tuple(code for part in choices for code in part)
    else:
        require(group["op"] == "OR", "unknown operator")
        for layer in layers:
            yield from layer


def project(raw):
    content = raw["content"]
    code = content["code"]
    require(tree.CODE.fullmatch(code) and raw["url"] == source.PREFIX + slug(code)
            and re.fullmatch("[a-f0-9]{64}", raw["sha256"]), "course identity")
    require(content["published_in_handbook"]["label"] == "Yes" and content["status"]["value"] == "Active"
            and content["course_level"].startswith("Undergraduate ") and content["version_name"].startswith("2026."),
            "outside 2026 undergraduate edition")
    text = tree.clean(content["description"])
    activities = []
    for key in FORMATS:
        for i, group in enumerate(content[key] or [], 1):
            require(len(group["activities"]) == 1, "review multiple delivery alternatives")
            activities.append(activity(group["activities"][0], key, i, code, text))
    require(len({r["activity"] for r in activities}) == len(activities), "duplicate formats, review grouping")
    reqs = []
    for i, req in enumerate(content["requisites"] or [], 1):
        kind = req["requisite_type"]["value"]
        require(RELATIONS.get(kind) == req["requisite_type"]["label"] and kind in RELATIONS
                and len(req["containers"]) == 1
                and req["active"] == "true", "review nonstandard relationship block")
        reqs.append({"kind": kind, "position": i, "order": int(req["order"]),
                     "root": requirements(req["containers"][0])})
    result = {"code": code, "url": raw["url"], "accessed": raw["accessed"], "source_sha256": raw["sha256"],
              "version": content["version_name"], "level": content["course_level"], "grading": content["grading_schema"],
              "units": units(content["credit_points_header"]), "activities": activities,
              "text_flags": [k for k, pat in MARKS.items() if re.search(pat, text, re.I)], "relationships": reqs}
    return result


def fetch(url):
    raw = source.get(url)
    item = {"url": url, "sha256": digest(raw), "accessed": source.date(), "content": source.document(raw, FIELDS)}
    return project(item)
