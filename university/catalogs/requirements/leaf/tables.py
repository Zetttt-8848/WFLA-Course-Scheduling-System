"""Read CourseLeaf HTML course lists, preserving tab context and explicit alternatives."""
from __future__ import annotations

from collections import Counter
import re

from ...model import clean
from ...plans.parse import classes, text, value

CODE = re.compile(r"(?:[A-Z0-9][A-Z0-9 &./_+\-']{0,110}\s+[A-Z]*\d[A-Z0-9.:/\-]*"
                  r"|[A-Z]{2,4}\.[A-Z0-9]{2,5}\.[A-Z0-9]{2,6})", re.I)
NUMBERS = {k: i for i, k in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
NUM = r"(?:\d{1,3}(?:\.\d+)?|" + "|".join(NUMBERS) + r")"
QTY = re.compile(r"^(?:(?:choose|select|complete|take|pick)\s+)?(a minimum of |at least |up to )?"
                 r"(" + NUM + r")(?:(?: to |[-–])(" + NUM + r"))?"
                 r"(?:\s+(additional )?(?:critical[- ]tracking )?"
                 r"(credit hours?|course units?|credits?|points?|units?|hours?|courses?|classes?|subjects?|electives?)\b"
                 r"|(?=\s+(?:from|of)\b|:))", re.I)
CLOSED = re.compile(r"^(?:choose|select)\s+" + NUM +
                    r"(?:\s+(?:credit hours?|course units?|credits?|points?|units?|hours?|courses?|classes?|subjects?))?"
                    r"(?:\s+(?:from|of) the following(?: (?:courses|options|subjects|classes))?)?\s*:\s*$", re.I)
TAGS = {
    "prereq": r"\bpre[- ]?req(?:uisite)?s?\b",
    "coreq": r"\bco[- ]?req(?:uisite)?s?\b",
    "admission": r"\b(?:admission|admitted|entry|declaration|declare)\b",
    "placement": r"\b(?:placement|proficiency)\b",
    "required": r"\brequired\b",
    "core": r"\bcore\b",
    "elective": r"\belectives?\b",
    "optional": r"\boptional\b",
    "recommendation": r"\brecommended\b",
    "choice": r"\b(?:select|choose|one of|or)\b",
    "track": r"\b(?:tracks?|focus areas?|pathways?|options?|concentrations?|specializations?|emphases|emphasis)\b",
    "honors": r"\bhonou?rs\b",
    "capstone": r"\b(?:capstone|thesis)\b",
    "general": r"\b(?:gen.? ed|general education|breadth|distribution)\b",
    "permission": r"\b(?:consent|approval|permission|consultation)\b",
    "upper": r"\bupper[- ]division\b",
    "lower": r"\blower[- ]division\b",
    "exclusion": r"\b(?:excluding|exclude|except|cannot|not eligible|no credit)\b",
    "discontinued": r"\b(?:discontinued|not offered|no longer offered)\b",
}
TAGS = {k: re.compile(p, re.I) for k, p in TAGS.items()}
HEADER_NUMBER = re.compile(r"(?:semester|term|quarter)\s+\d{1,2}(?:\s*(?:&|and|to|[-–])\s*\d{1,2})?", re.I)
PERIOD = re.compile(r"\b(?:(?:first|second|third|fourth|fifth|sixth)[- ]year|"
                    r"sophomore year|junior year|senior year|freshman year|semester \d{1,2})\b", re.I)
GRADE = re.compile(r"\bminimum grades? of ([A-DF][+-]?)(?!\w)")
GPA = re.compile(r"\b([0-4]\.\d{1,2})\s+(UF |overall |cumulative |major |critical[- ]tracking )?GPA\b", re.I)
EDITION = re.compile(r"\b2026(?:-|–|—|&ndash;|&#x2013;|&#8211;)(?:20)?27\b")


def quantity(label):
    match = QTY.match(label)
    if not match:
        return None
    bound, low, high, more, basis = match.groups()

    def n(value):
        return NUMBERS.get(value.lower(), value.lower())
    mode = ("max" if bound.lower().startswith("up") else "min") if bound else "range" if high else "number"
    return [(basis or "options").lower(), str(n(low)), str(n(high or low)), mode, bool(more)]


def tags(label):
    return [k for k, regex in TAGS.items() if regex.search(label)]


def linked(cell, issues):
    anchors = [a for a in cell.iter("a") if "code" in classes(a)]
    numbers = []
    for a in anchors:
        label = clean(a.get("title") or text(a))
        if CODE.fullmatch(label):
            numbers.append(label)
        else:
            issues["unreadable_code"] += 1
    return numbers, anchors


def structure(cell, title, is_or, issues):
    """Only explicit connectors establish a bundle. Never infer an OR from '/'."""
    numbers, anchors = linked(cell, issues)
    if not numbers:
        issues["unnumbered_code_cell"] += 1
        return "review", []
    if len(numbers) != len(anchors):
        return "review", numbers
    residue = text(cell)
    for a in anchors:
        residue = residue.replace(text(a), " ", 1)
    if is_or:
        residue = re.sub(r"^\s*or\b", "", residue, flags=re.I)
    residue = clean(residue)
    if len(numbers) == 1:
        return "single", numbers
    if re.fullmatch(r"(?:(?:&|and)\s*)+", residue, re.I):
        return "all", numbers
    if re.fullmatch(r"(?:or\s*)+", residue, re.I):
        return "any", numbers
    if re.fullmatch(r"(?:/\s*)+", residue):
        return "slash", numbers
    if re.fullmatch(r"(?:[-–]\s*)+", residue) and len(re.findall(r"\band\b", title)) >= len(numbers) - 1:
        return "sequence", numbers
    issues["ambiguous_group"] += 1
    return "review", numbers


def tab(node):
    return next((a.get("id") for a in node.iterancestors() if a.get("id", "").endswith("textcontainer")), None)


def credits(cell):
    label = text(cell)
    if re.fullmatch(r"\d+(?:\.\d+)? (?:or|to) \d+(?:\.\d+)?", label):
        return label
    return value(cell)


def table_row(r, index, issues):
    cells = r.xpath("./td")
    if not cells:
        return None, ""
    cell = cells[0]
    label = clean(" ".join(cell.xpath(".//text()[not(ancestor::sup)]")))
    marker = classes(r)
    credit = credits(next((n for n in cells if "hourscol" in classes(n)), None))
    if credit == "unparsed":
        issues["unparsed_credit"] += 1
    options = []
    if "orclass" in marker or "orclass" in classes(cell):
        options.append("or_previous")
    if cell.xpath('./div[contains(@style,"margin-left") or contains(@class,"blockindent")]'):
        options.append("indent")
    if r.xpath(".//sup"):
        options.append("footnote")
    if "codecol" in classes(cell):
        kind = "code"
        style, numbers = structure(cell, text(cells[1]) if len(cells) > 1 else "", "or_previous" in options, issues)
        if TAGS["discontinued"].search(text(r)):
            options.append("discontinued")
        q = None
    else:
        kind = ("total" if "listsum" in marker else "heading" if "areaheader" in marker
                else "subheading" if "areasubheader" in marker else "text")
        numbers, _ = linked(cell, issues)
        style = "mentions" if numbers else None
        options += tags(label)
        q = quantity(label)
    return [index, kind, style, numbers, credit, options, q], label


def groups(rows, labels):
    """Run-length alternatives from orclass, or bounded contiguous indented lists."""
    out = []
    for i, (r, label) in enumerate(zip(rows, labels)):
        if "or_previous" in r[5]:
            if not i or "or_previous" in rows[i - 1][5]:
                continue
            members = [rows[i - 1]]
            for member in rows[i:]:
                if "or_previous" not in member[5]:
                    break
                members.append(member)
            out.append(["or", members[0][0], [m[0] for m in members],
                        all(m[2] in {"single", "all"} and "discontinued" not in m[5] for m in members)])
            continue
        if not (r[6] and "choice" in r[5]):
            continue
        options = []
        for member in rows[i + 1:]:
            if "indent" not in member[5] or member[1] != "code":
                break
            options.append(member)
        if not options:
            continue
        further = rows[i + 1 + len(options):i + 2 + len(options)]
        simple = bool(CLOSED.fullmatch(label)) and not (further and "indent" in further[0][5])
        simple = simple and all(m[2] in {"single", "all"}
                                and not {"discontinued", "or_previous"} & set(m[5]) for m in options)
        out.append(["menu", r[0], [m[0] for m in options], simple])
    return out


def course_table(t, i, issues):
    unit = next((text(th) for th in t.xpath(".//th") if text(th).lower() in {
        "credits", "units", "hours", "credit hours", "course units", "points", "courses"}), None)
    rows, labels = [], []
    for index, r in enumerate(t.xpath(".//tr"), 1):
        record, label = table_row(r, index, issues)
        if record is not None:
            rows.append(record)
            labels.append(label)
    return {"tab": tab(t), "table": i, "unit": unit,
            "rows": rows, "groups": groups(rows, labels)}


def context_rows(doc, issues):
    """Native progress checkpoints, summary lists and links outside structured tables."""
    blocks = []
    for container in doc.xpath('//div[contains(@id,"textcontainer")]'):
        section = container.get("id")
        if not (section == "textcontainer" or re.search(
                r"requirement|admission|curriculum|criticaltracking|howtogetin|concentration|degrees?|specialization",
                section, re.I)):
            continue
        track = section == "criticaltrackingtextcontainer"
        summary = section == "summaryofrequirementstextcontainer"
        epoch = None
        results = []
        items = container.xpath(
            './/*[self::p or self::h2 or self::h3 or self::h4 or (self::li and not(.//p))]'
            '[not(ancestor::table) and not(ancestor::li[.//li])]')
        for position, node in enumerate(items, 1):
            label = text(node)
            if node.tag.startswith("h"):
                if track:
                    epoch = label if HEADER_NUMBER.fullmatch(label) else None
                continue
            courses, _ = linked(node, issues)
            amounts = quantity(label)
            grade = GRADE.search(label)
            gpa = GPA.search(label)
            if not courses and not (track and epoch and (amounts or grade or gpa)) and not (summary and amounts):
                continue
            marker = tags(label)
            period = sorted({s.lower() for s in PERIOD.findall(label)})
            results.append([position, epoch, courses, marker, amounts, grade[1] if grade else None,
                            [gpa[1], clean(gpa[2] or "").lower() or None] if gpa else None, period])
        if results:
            blocks.append({"tab": section, "rows": results})
    return blocks


def parse(raw):
    from lxml import html
    decoded = raw.decode("utf-8")
    if not EDITION.search(decoded):
        return {"tables": [], "context": [], "issues": {"edition_unverified": 1}}
    doc = html.fromstring(decoded)
    issues = Counter()
    nodes = doc.xpath('//table[contains(concat(" ",normalize-space(@class)," ")," sc_courselist ")]')
    tables = [course_table(n, i, issues) for i, n in enumerate(nodes, 1)]
    contexts = context_rows(doc, issues)
    return {"tables": tables, "context": contexts, "issues": dict(issues)}
