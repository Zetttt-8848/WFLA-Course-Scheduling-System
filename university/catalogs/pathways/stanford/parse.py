"""Parse visible Bulletin accordion regions, preserving their scopes and link alternatives."""
from __future__ import annotations

from collections import Counter
import re

from ...plans.parse import text
from ...requirements.leaf.tables import tags
from ...verify import require
from ..native import document

COURSE = re.compile(r"[A-Z][A-Z0-9&\-]{1,20} \d+[A-Z]*")
PROGRAM = re.compile(r"[A-Z]+-IHN")
ARROW = {"/images/and-arrow.svg": "all", "/images/or-arrow.svg": "or"}
LIMIT = r"(?:at least \d+|\d+ - \d+)"
PARENT = {
    "Complete all of the following requirements:": ("all", None),
    "Complete any of the following requirements:": ("any", None),
}


def bounds(raw):
    n = [int(x) for x in re.findall(r"\d+", raw)]
    return n if len(n) == 2 else [n[0], None]


def predicate(label):
    """The catalog's 'any' does not give an exact quota. Store it without a number."""
    if label == "Complete any of the following program(s):":
        return {"type": "program", "mode": "any"}
    if match := re.fullmatch(r"(Complete|Enroll in) (all|any) of the following course\(s\):", label):
        return {"type": "course", "mode": match[2] if match[1] == "Complete" else "enroll_any"}
    if match := re.fullmatch(r"Earn a grade of at least a\(n\) ([A-F][+-]?) in the following course\(s\):", label):
        return {"type": "course", "mode": "grade", "minimum_grade": match[1]}
    if match := re.fullmatch(r"Complete (" + LIMIT + r") of the following (?:courses|course\(s\)):", label):
        return {"type": "course", "mode": "quantity", "courses": bounds(match[1])}
    if match := re.fullmatch(r"(?:Complete (" + LIMIT + r")(?: courses)? and earn|Earn) (" + LIMIT +
                             r") units in the following course\(s\):", label):
        item = {"type": "course", "mode": "quantity", "units": bounds(match[2])}
        if match[1]:
            item["courses"] = bounds(match[1])
        return item
    raise ValueError("new requirement heading, inspect before publishing")


def member(a, kind, issues):
    code, href = text(a), a.get("href")
    if kind == "program":
        require(PROGRAM.fullmatch(code) and href == "/program/undergraduate/" + code.lower(), "unexpected program")
        return [code, None]
    if code == "N/A N/A" and href == "/course/n-a-n-a":
        issues["placeholder"] += 1
        code = None
    else:
        require(COURSE.fullmatch(code) and href == "/course/" + code.lower().replace(" ", "-"), "course link")
    unit_node = a.getparent().getparent().getparent().getnext()
    label = text(unit_node)
    units = None
    if label:
        match = re.fullmatch(r"(\d+)(?:-(\d+))? Units", label)
        require(match, "new unit format")
        units = [int(match[1]), int(match[2] or match[1])]
    else:
        issues["no_units"] += 1
    return [code, units]


def group(node, i, issues):
    header = node.getprevious()
    fact = predicate(text(header))
    children = []
    for row in node:
        anchors = row.xpath(".//h5/a|.//h6/a")
        require(anchors, "member missing anchor")
        members = [member(a, fact["type"], issues) for a in anchors]
        arrows = [ARROW[x] for x in row.xpath(".//img/@src")]
        if len(members) == 1 and not arrows:
            relation = "one" if members[0][0] else "review"
        elif len(arrows) == len(members) - 1 and len(set(arrows)) == 1:
            relation = arrows[0]
        elif not arrows:
            relation = "pool"
        else:
            relation = "review"
            issues["mixed_arrows"] += 1
        children.append([relation, members])
    return {"list": i, "selector": fact, "children": children}


def region_parent(el):
    return next((a for a in el.iterancestors() if a.get("role") == "region"), None)


def article(raw):
    # Source pages include a sizeable application script. Only the one visible article is in scope.
    articles = re.findall(br"<article\b.*?</article>", raw, re.S)
    require(len(articles) == 1, "expected a single degree article")
    return document(articles[0])


def parse(raw):
    d = article(raw)
    intro = text(d)[:520]
    program = re.search(r"Program Minimum Units (\d+) Units", intro)
    university = re.search(r"University Minimum Units (\d+) Units", intro)
    require(program and university, "check degree minimum units")
    issues = Counter()
    sections = []
    nodes = {}
    for i, node in enumerate(d.xpath('.//div[@role="region"]'), 1):
        heading = text(node.getprevious())
        area = text(node.xpath("preceding::h2[1]")[0])
        require(area in {"Requirements", "Honors", "Subplans"}, "unrecognized parent")
        parent = nodes.get(region_parent(node))
        sec = {"section": i, "area": area, "parent": parent["section"] if parent else None}
        if parent is None:
            require(heading and len(heading) < 96, "bad parent label")
            sec["name"] = heading
        if markers := tags(heading):
            sec["heading_markers"] = markers
        nodes[node] = sec
        sections.append(sec)
    for node in d.xpath('.//div[contains(@class,"wysiwyg") and not(*)]'):
        heading = text(node)
        if heading in PARENT:
            marker = PARENT[heading]
        elif match := re.fullmatch(r"Complete at least (\d+) of the following:", heading):
            marker = "min", int(match[1])
        else:
            continue
        sec = nodes[region_parent(node)]
        require("subrule" not in sec, "several inner quantifiers")
        sec["subrule"] = list(marker)
    for i, node in enumerate(d.xpath('.//div[contains(@class,"scrollbar-lagunita")]'), 1):
        sec = nodes[region_parent(node)]
        sec.setdefault("lists", []).append(group(node, i, issues))
    # Do not assign course names in prose to the nearest list. Those links may be examples or exceptions.
    classified = sum(len(members) for s in sections for rule in s.get("lists", [])
                     for relation, members in rule["children"])
    require(classified == len(d.xpath(".//h5/a|.//h6/a")), "unclassified or repeated list anchor")
    return {"minimum_units": {"program": int(program[1]), "university": int(university[1])},
            "sections": sections, "issues": dict(issues)}
