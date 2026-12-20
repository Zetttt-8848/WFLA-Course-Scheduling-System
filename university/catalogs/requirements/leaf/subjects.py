"""Conservative parsing of explicitly labeled course conditions at four institutions."""
from __future__ import annotations

from collections import Counter
import re

from .tables import CODE, EDITION, GRADE, GPA, classes, clean, linked, tags, text

TOKEN = re.compile(r"(?:\$\d+|or\b|and\b|[,()])", re.I)
CREDIT = re.compile(r"^(\d+(?:\.\d+)?(?:\s*(?:-|–|to|or)\s*\d+(?:\.\d+)?)?)\s+(?:credits?|units?)\.?$", re.I)
UC = {"detail-prereqs": "prereq", "detail-coreqs": "coreq", "detail-restrictions": "restriction",
      "detail-same_as": "same", "detail-overlaps_with": "overlap", "detail-repeatability": "repeat_info"}
CH = {"detail-requisites": "requisite", "detail-same_as": "same", "detail-repeat_rules": "repeat_info"}
FL = {"Prerequisite": "prereq", "Corequisite": "coreq", "Prerequisite or Corequisite": "pre_or_co"}
WI = {"Requisites": "requisite", "Last Taught": "last_taught", "Repeatable for Credit": "repeat_info",
      "Course Designation": "designation"}
UNC_PREFIX = re.compile(r"(?i)^(pre- or corequisites?|pre-?requisites?|co-?requisites?)\s*,\s*")
REVIEW = "@review"


def tokenized(element):
    """Replace linked course text with an identifier, preserving all intervening punctuation."""
    labels = []

    def walk(n):
        if n.tag == "a" and "code" in classes(n):
            label = clean(n.get("title") or text(n))
            if not CODE.fullmatch(label):
                return " @unreadable "
            labels.append(label)
            return f" ${len(labels)-1} "
        parts = [n.text or ""]
        for child in n:
            parts.extend([walk(child), child.tail or ""])
        return " ".join(parts)
    return clean(walk(element)), labels


def expression(raw, labels):
    """Parse linked numbers connected solely by explicit AND/OR and parentheses.

    No catalog-wide comma policy is assumed. Only a final explicit connector
    resolves a comma-separated series. Additional prose sends the field to review.
    """
    raw = raw.strip(" .;")
    if raw.lower() == "none":
        return "@none"
    tokens = []
    pos = 0
    while pos < len(raw):
        match = TOKEN.match(raw, pos)
        if not match:
            return REVIEW
        tokens.append(match[0].lower())
        pos = match.end()
        while pos < len(raw) and raw[pos].isspace():
            pos += 1
    i = 0

    def combine(values, ops):
        if len(values) != len(ops) + 1:
            raise ValueError
        if not ops:
            return values[0]
        if ops[-1] == "," or len(set(ops) - {","}) != 1:
            raise ValueError
        return ["any" if ops[-1] == "or" else "all", *values]

    def parse_level(nested):
        nonlocal i
        values, ops = [], []
        while i < len(tokens):
            item = tokens[i]
            i += 1
            if item == ")":
                if not nested:
                    raise ValueError
                return combine(values, ops)
            if len(values) == len(ops):
                if item.startswith("$"):
                    values.append(labels[int(item[1:])])
                elif item == "(":
                    values.append(parse_level(True))
                else:
                    raise ValueError
            elif item in {"or", "and", ","}:
                if item == "," and i < len(tokens) and tokens[i] in {"or", "and"}:
                    item = tokens[i]
                    i += 1
                ops.append(item)
            else:
                raise ValueError
        if nested:
            raise ValueError
        return combine(values, ops)
    try:
        return parse_level(False)
    except (ValueError, IndexError):
        return REVIEW


def condition(node, kind, school):
    value, labels = tokenized(node)
    raw = value.partition(":")[2].strip()
    if school == "unc.edu" and (prefix := UNC_PREFIX.match(raw)):
        stem = prefix[1].lower()
        kind = "pre_or_co" if " or " in stem else "coreq" if stem.startswith("co") else "prereq"
        raw = raw[prefix.end():]
    tree = expression(raw, labels) if kind != "restriction" else REVIEW
    rule = {"kind": kind, "expr": tree}
    if tree == REVIEW:
        if labels:
            rule["mentions"] = labels
        flags = tags(value)
        for key, regex in {
            "standing": r"\b(?:freshm[ae]n|sophomore|junior|senior|standing)\b",
            "major": r"\bmajors?\b", "grade": r"\bgrades?\b",
            "concurrent": r"\bconcurrent", "graduate": r"\bgraduate\b",
            "priority": r"\b(?:priorit|preference)", "examination": r"\b(?:test|score|exam)\b",
        }.items():
            if re.search(regex, value, re.I):
                flags.append(key)
        if flags:
            rule["flags"] = flags
        if grade := GRADE.search(value):
            rule["minimum_grade_mention"] = grade[1]
        if gpa := GPA.search(value):
            rule["gpa_mention"] = gpa[1]
        if re.fullmatch(r"(?:Freshman|Sophomore|Junior|Senior) standing or higher[.; ]*", raw, re.I):
            rule["minimum_standing"] = raw.split()[0].lower()
        excluded = re.fullmatch(r"Not open to students with credit for (\$\d+)[.; ]*", raw, re.I)
        if excluded and len(labels) == 1:
            rule["excluded_if_credited"] = labels[0]
    return rule


def one(block, index, school, issues):
    fields = []
    code = hours = ""
    if school in {"uci.edu", "unc.edu"}:
        names = UC if school == "uci.edu" else CH
        for item in block.iter("span"):
            c = next((k for k in item.get("class", "").split() if k.startswith("detail-")), None)
            if c == "detail-code":
                code = text(item).rstrip(".")
            elif c in {"detail-hours", "detail-hours_html"}:
                hours = text(item)
            elif c in names:
                fields.append((names[c], item))
    elif school == "ufl.edu":
        for item in block.iter("p"):
            if "courseblocktitle" in classes(item):
                match = re.match(r"([A-Z]{2,5}\s+\d{3,5}[A-Z0-9]*)\b", text(item))
                code = match[1] if match else ""
                hours = text(item.find('.//span[@class="credits"]'))
            elif "courseblockextra" in classes(item):
                label = text(item.find("./strong")).rstrip(":")
                if label in FL:
                    fields.append((FL[label], item))
                elif re.search("requis|restrict|enroll", label, re.I):
                    fields.append(("requisite", item))
    elif school == "wisc.edu":
        code = text(block.find('.//span[@class="courseblockcode"]'))
        hours = text(block.find('.//p[@class="courseblockcredits"]'))
        for item in block.iter("p"):
            if "courseblockextra" not in classes(item):
                continue
            label = text(item.find('.//span[@class="cbextra-label"]')).rstrip(":")
            if label in WI:
                fields.append((WI[label], item))
    if not CODE.fullmatch(code):
        issues["unreadable_id"] += 1
        return None
    credit = CREDIT.match(hours)
    if not credit:
        issues["unparsed_credit"] += 1
    result = {"block": index, "id": code, "credits": credit[1] if credit else None}
    for kind, node in fields:
        if kind in {"same", "overlap"}:
            numbers, _ = linked(node, issues)
            result.setdefault(kind, []).extend(numbers)
        elif kind == "last_taught":
            value = text(node).partition(":")[2].strip()
            if re.fullmatch(r"(?:Fall|Summer|Spring|Winter)\s+(?:19|20)\d{2}", value):
                result["last_taught"] = value
            else:
                issues["unparsed_last_taught"] += 1
        elif kind == "repeat_info":
            value = text(node).partition(":")[2].strip()
            result["repeat"] = value.lower() if value.lower() in {"yes", "no"} else "review"
        elif kind == "designation":
            if match := re.search(r"Level - (Elementary|Intermediate|Advanced)\b", text(node)):
                result["designation_level"] = match[1]
        else:
            result.setdefault("conditions", []).append(condition(node, kind, school))
    return result


def parse_subjects(raw, school):
    from lxml import html
    data = raw.decode("utf-8")
    if not EDITION.search(data):
        return [], {"edition_unverified": 1}, None
    d = html.fromstring(data)
    all_blocks = d.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," courseblock ")]')
    issues = Counter()
    rows = [r for i, b in enumerate(all_blocks, 1) if (r := one(b, i, school, issues)) is not None]
    return rows, dict(issues), len(all_blocks)
