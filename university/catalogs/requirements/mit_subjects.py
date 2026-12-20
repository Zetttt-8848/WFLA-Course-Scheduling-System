"""Parse MIT subject metadata. Keep heterogeneous requirements and linkage types separate."""
from __future__ import annotations

from collections import defaultdict
import re

from ..model import clean, packed

BARE = r"[A-Z0-9]+\.[A-Z0-9]+"
NUMBER = re.compile(r"(?<![A-Za-z0-9.])(" + BARE + r")(?:\[J\])?(?![A-Za-z0-9])")
GIR = re.compile(r"(?:Calculus I{1,2}|Chemistry|Biology|Physics I{1,2}) \(GIR\)")
TOKEN = re.compile(
    r"(?:" + BARE + r"(?:\[J\])?|" + GIR.pattern +
    r"|(?i:permission of (?:the )?(?:instructor|advisor|department)|none|or\b|and\b)|[,()])"
)
REVIEW = "@review"


def text(node):
    return clean(" ".join(node.itertext())) if node is not None else ""


def number(token):
    return token.removesuffix("[J]")


def atom(raw):
    if raw.lower() == "none":
        return "@none"
    if raw.lower().startswith("permission of "):
        return "@permission:" + raw.lower().split()[-1]
    if GIR.fullmatch(raw):
        return "@gir:" + raw.split(" (")[0]
    if NUMBER.fullmatch(raw):
        return number(raw)
    raise ValueError("unknown prerequisite token")


def group(values, operators):
    """MIT Subject Key specifies comma lists as AND, or OR when a series ends in OR."""
    if len(values) != len(operators) + 1:
        raise ValueError("incomplete expression")
    if not operators:
        return values[0]
    explicit = [item for item in operators if item != ","]
    if len(set(explicit)) > 1 or ("," in operators and explicit and operators[-1] == ","):
        raise ValueError("unparenthesized mix of operators")
    if "@none" in values:
        raise ValueError("None joined to another condition")
    return ["any" if "or" in explicit else "all", *values]


def parse_expr(value):
    """Strict grammar; return a review marker for anything outside its supported subset."""
    data = clean(value).strip().strip(".;").strip()
    if not data:
        return REVIEW
    tokens = []
    cursor = 0
    while cursor < len(data):
        token = TOKEN.match(data, cursor)
        if not token:
            return REVIEW
        tokens.append(token[0])
        cursor = token.end()
        while cursor < len(data) and data[cursor].isspace():
            cursor += 1
    i = 0

    def read_group(nest):
        nonlocal i
        values, operators = [], []
        while i < len(tokens):
            raw = tokens[i]
            if raw == ")":
                if not nest:
                    raise ValueError("unexpected close")
                i += 1
                return group(values, operators)
            if len(values) == len(operators):
                i += 1
                values.append(read_group(True) if raw == "(" else atom(raw))
                continue
            op = raw.lower()
            if op not in {",", "and", "or"}:
                raise ValueError("missing operator")
            i += 1
            if op == "," and i < len(tokens) and tokens[i].lower() in {"and", "or"}:
                op = tokens[i].lower()
                i += 1
            operators.append(op)
        if nest:
            raise ValueError("unclosed group")
        return group(values, operators)
    try:
        return read_group(False)
    except ValueError:
        return REVIEW


def conditions(label):
    """Corequisites refer to simultaneous registration, not prior completion."""
    if not label.lower().startswith("prereq:"):
        return REVIEW, None
    parts = re.split(r"\bCoreq:\s*", label.split(":", 1)[1], flags=re.I)
    if len(parts) > 2:
        return REVIEW, REVIEW
    before = parse_expr(parts[0])
    concurrent = parse_expr(parts[1]) if len(parts) == 2 else None
    return before, concurrent


def evaluate(expr, facts):
    """Three-valued check of ONE printed condition. Unknown approval never passes.

    Caller supplies the appropriate set: previously completed for prerequisites,
    planned concurrent courses for corequisites. A missing result signals only
    that the declared fact set does not establish this expression.
    """
    if expr is None:
        return "not_listed"
    if isinstance(expr, str):
        if expr == REVIEW:
            return "review"
        if expr == "@none" or expr in facts:
            return "met"
        return "review" if expr.startswith("@") else "missing"
    if not isinstance(expr, list) or len(expr) < 3 or expr[0] not in {"any", "all"}:
        raise ValueError("invalid prerequisite expression")
    seen = {evaluate(part, facts) for part in expr[1:]}
    if expr[0] == "any":
        return "met" if "met" in seen else "review" if "review" in seen else "missing"
    return "missing" if "missing" in seen else "met" if seen == {"met"} else "review"


def codes(expr):
    if isinstance(expr, str) and not expr.startswith("@"):
        yield expr
    if isinstance(expr, list):
        for t in expr[1:]:
            yield from codes(t)


def associations(label):
    """Same subject, joint attendance, and credit exclusion never imply one another."""
    result = {}
    pattern = re.compile(r"(Same subject as|Subject meets with|Offered under|Credit cannot also be received for)",
                         re.I)
    categories = {"same subject as": "same", "subject meets with": "meets", "offered under": "offered_under",
                  "credit cannot also be received for": "credit_excludes"}
    terms = pattern.split(label)
    for title, block in zip(terms[1::2], terms[2::2]):
        key = categories[title.lower()]
        numbers = sorted(set(NUMBER.findall(block)))
        if numbers:
            result[key] = numbers
        if not numbers or block.strip().endswith(","):
            result["link_review"] = True
    return result


def period_specs(label):
    periods = []
    segments = re.split(r"Acad Year (\d{4}-\d{4}):\s*", label)
    entries = zip(segments[1::2], segments[2::2]) if len(segments) > 1 else [(None, label)]
    for year, segment in entries:
        value = {"year": year}
        terms = re.findall(r"\b(Fall|IAP|Spring|Summer)\b", segment)
        if "Not offered" in segment and not terms:
            value["terms"] = []
            value["status"] = "not_offered"
        else:
            value["terms"] = terms or None
            value["status"] = "irregular" if "not offered regularly" in segment.lower() else "listed"
        if "first half" in segment.lower():
            value["half"] = 1
        if "second half" in segment.lower():
            value["half"] = 2
        if "partial term" in segment.lower():
            value["partial"] = True
        periods.append(value)
    return periods


def unit_values(label):
    result = {}
    match = re.match(r"^(\d+)-(\d+)-(\d+) units\b", label)
    if match:
        result["units"] = sum(int(n) for n in match.groups())
        result["unit_parts"] = list(map(int, match.groups()))
    else:
        result["units"] = None
        result["unit_status"] = "arranged" if "arranged" in label.lower() else "review"
    tags = sorted(set(re.findall(r"\b(?:HASS-[AHSE]|CI-HW?|REST|P/D/F)\b", label)))
    if tags:
        result["tags"] = tags
    return result


def one(block):
    def part(name):
        return " ".join(text(x) for x in block.xpath('.//*[contains(concat(" ",normalize-space(@class)," "),'
                                                      f'" courseblock{name} ")]'))
    heading, terms = part("title"), part("terms")
    code = heading.split(" ", 1)[0] if heading else ""
    if not NUMBER.fullmatch(code):
        return None
    level = re.search(r"\b([UG])\s*\(", terms)
    prereq, coreq = conditions(part("prereq"))
    optional = part("optional")
    result = {
        "id": number(code), "level": level[1] if level else None,
        "terms": period_specs(terms), "prereq": prereq, "coreq": coreq,
        **unit_values(part("hours")), **associations(part("cluster")), **associations(optional),
    }
    if code.endswith("[J]"):
        result["joint_designator"] = True
    if "repeated for credit" in optional.lower():
        result["repeatable"] = True
    if REVIEW in (prereq, coreq):
        result["mentioned"] = sorted(set(NUMBER.findall(part("prereq"))))
    return result


def extract_subjects(inputs, chart_ids):
    """Keep U subjects plus chart-linked G subjects. No implied expansion of ranges."""
    from lxml import html
    by_key = defaultdict(list)
    observed = {}
    stats = defaultdict(int)
    for key, raw in inputs.items():
        doc = html.fromstring(raw.decode("utf-8"))
        blocks = doc.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," courseblock ")]')
        if not blocks:
            raise ValueError(f"no subject records at {key}")
        for i, block in enumerate(blocks, start=1):
            stats["observed_blocks"] += 1
            row = one(block)
            if row is None:
                stats["non_single_id_blocks"] += 1
                continue
            if row["level"] != "U" and row["id"] not in chart_ids:
                stats["outside_scope_blocks"] += 1
                continue
            identity = (row["id"], packed(row))
            by_key[identity].append([key, i])
            observed[identity] = row
    result = []
    for identity, references in sorted(by_key.items()):
        result.append(dict(observed[identity], origins=references))
    reciprocal_aliases(result)
    return result, dict(stats)


def reciprocal_aliases(rows):
    """Confirm a same-subject edge only by both listings, never by meets-with.

    The catalog sometimes prints an unbracketed terminal J in prose. Preserve
    that token in 'same'. Resolve only with a unique [J] heading and a mutual
    same-subject statement, and never collapse a real ID ending in J.
    """
    by_id = defaultdict(list)
    for r in rows:
        by_id[r["id"]].append(r)

    def candidates(row):
        for label in row.get("same", []):
            key = label
            if key not in by_id and key.endswith("J"):
                base = by_id.get(key[:-1], [])
                if len(base) == 1 and base[0].get("joint_designator"):
                    key = key[:-1]
            if len(by_id.get(key, [])) == 1 and key != row["id"]:
                yield key
    refs = {r["id"]: set(candidates(r)) for r in rows if len(by_id[r["id"]]) == 1}
    for r in rows:
        key = r["id"]
        same = sorted(x for x in refs.get(key, ()) if key in refs.get(x, ()))
        if same:
            r["same_confirmed"] = same
