"""Annual chemistry group shapes, preserving bundled lectures and labs and printed credits."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require

TRACKS = {"p18a": "BA", "p18b": "BS", "p12a": "Biochemistry", "p15a": "Chemical Education",
          "p17a": "Chemical Physics", "p36a": "Environmental Chemistry", "p54a": "Materials Science"}
PATTERN = re.compile(r"\b([A-Z]{3,4}) ((?:\d{4}[,/]?\s*(?:(?:and/or|and|or) )?)+)")
CREDITS = re.compile(r"Credits: (\d+)(?:-(\d+))?(\*)?")


def ranges(s):
    return [[int(a), int(b or a)] for a, b, _ in CREDITS.findall(s)]


def parse(s, line):
    notes = []
    fields = {}
    credits = ranges(s)
    if s.startswith("General Area"):
        relation, groups = "general_or_elective", []
    elif s.startswith(("CHEM ELECTIVE", "PHYS ELECTIVE", "MSE ELECTIVE", "Two approved")):
        relation, groups = "elective", []
        if s.startswith("Two "):
            fields.update(count=2, subjects=["CHEM", "EVSC"], approval_review=True)
        else:
            fields.update(count=2 if s.startswith("PHYS") else 1, subjects=[s.split()[0]])
    elif s.startswith("***Note"):
        relation, groups = "note", []
    elif s.startswith("Two of the following courses and laboratories"):
        relation, groups = "next_line_pick_two", []
        fields.update(may_shift_two_components_to_year=3)
    else:
        main = s.split("*Note")[0].split("(Please note")[0]
        # Parentheses change part of a bundle. Keep those choices separate.
        main = re.sub(r"\([^)]*\)", "", main)
        groups = [[subject + " " + n for n in re.findall(r"\d{4}", numbers)]
                  for subject, numbers in PATTERN.findall(main)]
        if s.startswith("4440 "):
            groups = [["CHEM 4440"]]
            fields.update(inherited_subject=True, alternative_to_line=line - 1)
        require(groups, "new chemistry pattern")
        relation = "bundle" if len(groups) == 1 else "choose_one_bundle"
        if s.startswith(("PHYS 1420, 1425", "PHYS 2410, 2415", "PHYS 1429 or",
                         "PHYS 2040 or", "CHEM 4410 or")):
            groups = [[code] for code in groups[0]]
            relation = "choose_one_bundle"
        elif s.startswith(("Two of the following:", "EVSC 2800/2801")):
            relation = "choose_two_bundles"
        elif s.startswith(("CHEM 3721", "CHEM 3951")):
            research = groups.pop()
            require(len(research) == 4, "research alternatives")
            fields["research_choices"] = research
            if s.startswith("CHEM 3721"):
                groups.append(["CHEM 3121"])
                relation = "choose_one_bundle_or_research"
            else:
                relation = "research_credit_pool"
            if "cannot be used" in s:
                notes.append("no_reuse_of_lab_substitution_research")
        if "MATH 119" in s:
            fields["substitution"] = {"for": ["MATH 1210"], "choices": [
                ["MATH 1190"] if "MATH 1190" in s else ["MATH 1191", "MATH 1192"]]}
        if "taken as the workshops" in s:
            fields["substitution"] = {"for": ["PHYS 1429", "PHYS 2419"],
                                      "choices": [["PHYS 2030", "PHYS 2040"], ["PHYS 2630", "PHYS 2640"]]}
        if s.endswith(" or"):
            fields["alternative_on_line"] = line + 1
    if "ECE 2200" in s:
        fields["alternative"] = {"code": "ECE 2200", "for": "physics_ii_and_workshop" if
                                 "Physics II and Workshop" in s else "physics_ii"}
    if any(a[2] for a in CREDITS.findall(s)):
        fields["acs_only"] = True
    return {"line": line, "relation": relation, "groups": groups, "credits_in_print_order": credits,
            "labels": [c for group in groups for c in group] + fields.get("research_choices", []),
            "notes": notes, **fields}


def annual(body):
    terms = []
    for h in body.xpath('.//div[@class="field-body"]//h3'):
        if "Year" not in text(h):
            continue
        y = len(terms) + 1
        require(text(h).startswith(("First", "Second", "Third", "Fourth")[y-1] + " Year"), "chem year")
        lines = h.xpath("following-sibling::ul[1]/li")
        terms.append({"year": y, "season": None, "credit_ranges": ranges(text(h)),
                      "items": [parse(text(li), i) for i, li in enumerate(lines, 1)]})
    require(len(terms) == 4, "chemistry annual count")
    return terms
