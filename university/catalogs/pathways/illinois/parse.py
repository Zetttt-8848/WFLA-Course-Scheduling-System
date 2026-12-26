"""Restrict public indexed catalog tables to labels, quantities and heading markers."""
from __future__ import annotations

import re
from ...model import clean
from ...verify import require

VERSION = "uiuc-ug-tables-1"
SCHOOL, EDITION, REVIEW = "illinois.edu", "2026-2027", "2026-12-26"
HOST = "https://catalog.illinois.edu/undergraduate/"
INDEX_TITLE = " | 2026-2027 Course Catalog | University of Illinois Urbana-Champaign"
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
TRACKS = ("Biomaterials Area", "All Other Areas", "Ancient Greek Track", "Latin Track",
          "Ancient Greek & Latin Track")
NUMBER = r"\d{1,3}(?:\.\d+)?"
QUANTITY = re.compile(rf"({NUMBER})(?:(?:\s*(-|or)\s*)({NUMBER}))?", re.I)
COURSE = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2,8}) +(\d{3}[A-Z]?)(?!\w)")
LEVEL = re.compile(r"\s*(?:-\s*\d{3}(?:\s*-?\s*level)?|\+|[- ]?level)\b", re.I)
MARKERS = {
    "optional": r"\boptional\b", "advice": r"\b(recommended|suggested)\b",
    "elective": r"\b(electives?|elect\.)", "gen_ed": r"\b(gen(?:eral)?\.? ed(?:ucation)?|humanities|cultural studies)",
    "language": r"\b(language|lote|foreign)\b", "composition": r"\b(comp(?:osition)?\.? I|advanced comp)\b",
    "choice": r"\b(or|select|choose|one of)\b", "placement": r"\b(place(?:ment)?|proficiency)\b",
    "internship": r"\b(internship|co-op)\b", "track": r"\b(concentration|specialization|track)\b",
    "level": r"\b\d[0-9x]{2}[- ]*(?:or|to|level|and)\b", "footnote": r"\^\{|\*",
}


def normalize(line):
    return clean(line).replace("–", "-").replace("—", "-")


def quantity(s):
    """Never infer a scalar from an hourly range, missing amount or choice."""
    if not s:
        return None
    value = normalize(s)
    match = QUANTITY.fullmatch(value)
    if not match:
        return "review"
    first, join, second = match.groups()
    return first + ("-" if join == "-" else "|") + second if join else first


def labels(s):
    matches = []
    for m in COURSE.finditer(s):
        if LEVEL.match(s[m.end():]):
            continue
        matches.append(m)
    codes = [m[1] + " " + m[2] for m in matches]
    if not codes:
        return [], "open"
    if re.match(r"^or\s", s, re.I):
        return codes, "continuation"
    if len(codes) == 1:
        left = s[:matches[0].start()]
        mode = "one" if not left and not re.search(r"\bor\b|/\s*[A-Z]", s[matches[0].end():], re.I) else "review"
        return codes, mode
    relations = set()
    for a, b in zip(matches, matches[1:]):
        gap = s[a.end():b.start()].strip()
        if re.search(r"\bor\s*$", gap, re.I):
            relations.add("or_marker")
        elif re.search(r"(?:\band|&)\s*$", gap, re.I):
            relations.add("and_marker")
        else:
            relations.add("review")
    return codes, next(iter(relations)) if len(relations) == 1 else "review"


def table_field(parts):
    """Return only the visible identifiers, relationship flags and hour cells."""
    source = parts[0]
    codes, mode = labels(source)
    flags = [key for key, marker in MARKERS.items() if re.search(marker, source, re.I)]
    amount = quantity(parts[-1]) if len(parts) > 1 else None
    if mode == "continuation" and len(parts) == 2 and amount == "review":
        amount = None
    return [codes, mode, amount, flags]


def project(lines, *, first_pass=False, intro=None):
    """Keep a position in the result and the marker sequence, stripping prose and course names."""
    fields = []
    for ordinal, original in lines:
        normalized = clean(original)
        extra = "" if first_pass else "|Requirements|Learning Outcomes|Overview"
        pattern = r"^(?:#{2,}|(?:[A-Za-z ]+ )?(?:Total|Sample Sequence|Year|Semester|First Semester|Second Semester"
        if " |" not in normalized and not re.match(pattern + extra + "))", normalized, re.I):
            continue
        if re.search(r"@|https?:|Professor|contact|telephone|advisor|advising office|coordinator|director|department head|email",
                     normalized, re.I):
            continue
        v = normalize(original)
        header = re.sub(r"^#+ *", "", v).strip()
        if v == "####" and fields and fields[-1][1] == "total":
            fields.append([ordinal, "extra", None])
            continue
        track = next((t for t in TRACKS if header.startswith(t + " ")), None)
        if track:
            header = header[len(track)+1:]
        h = header.lower().rstrip(":")
        if re.match(r"^(?:sample (?:curriculum|sequence|plan)|suggested sequence)", h):
            fields.append([ordinal, "sample"])
            continue
        if h in {"learning outcomes", "contact information", "degree requirements", "program requirements",
                 "overview", "graduation requirements", "general education requirements", "major requirements",
                 "concentration requirements", "university requirements", "core requirements"}:
            fields.append([ordinal, "requirements" if h.endswith("requirements") else "stop"])
            continue
        match = re.fullmatch(r"(" + "|".join(ORDINALS) + r") (year|semester)", h)
        if match:
            fields.append([ordinal, match[2], ORDINALS.index(match[1]) + 1] + ([track] if track else []))
            continue
        if h in {"summer", "summer semester", "summer term", "fall", "spring", "fall semester", "spring semester"}:
            fields.append([ordinal, "extra", h.split()[0]])
            continue
        if h == "total hours":
            fields.append([ordinal, "end"])
            continue
        if m := re.fullmatch(r"total hours(?:(?: required)? for all requirements)?:?\s*([\d.-]+)", h):
            fields.append([ordinal, "degree", quantity(m[1])])
            continue
        if " |" not in header or header.endswith("..."):
            continue
        parts = [x.strip() for x in header.split("|")]
        if parts[0].strip(" -") in {"", "Requirements", "Course", "Course List", "Code", "Course Code"}:
            continue
        if re.match(r"^(?:semester|term|summer|spring|fall) hours$", parts[0], re.I):
            fields.append([ordinal, "total", quantity(parts[-1])])
            continue
        if parts[0].lower().startswith("total hours"):
            fields.append([ordinal, "subtotal", quantity(parts[-1])])
            continue
        if len(parts) < 2:
            continue
        cells = table_field(parts)
        if cells[0] or cells[2] is not None or cells[3]:
            # Three columns code / title / hours, even if the section heading
            # is absent in this hit. Sample tables have a different layout.
            label = re.sub("^or +", "", parts[0], flags=re.I)
            code_row = len(parts) == 3 and bool(COURSE.fullmatch(label))
            fields.append([ordinal, "catalog" if code_row else "row", *cells])
    if intro and not any(v[1] == "sample" for v in fields):
        fields = [v for v in fields if v[0] != intro]
        fields.append([intro, "sample"])
        fields.sort()
    return fields


def extract(text, url, *, profile=3):
    """Read a public search result with title, metadata, then lines as indexed.

    The caller supplies a single exact university catalog hit, kept locally.
    Headers with a different edition are excluded even if the URL agrees.
    """
    lines = text.splitlines()
    require(lines and url.startswith(HOST) and url.endswith(("/", "/index.html")), "expected UIUC URL")
    marker = INDEX_TITLE + " (" + url + ")"
    require(lines[0].endswith(marker), "different catalog or URL")
    title = lines[0][:-len(marker)]
    intro = None
    if profile == 4:
        intro = next((i for i, line in enumerate(lines[2:], 1)
                      if re.search(r"this sample sequence is intended to be used only as a guide|^\s*#{2,} Sample Sequence\s*$",
                                   line, re.I)), None)
    return {"title": title, "url": url, "profile": profile,
            "fields": project(enumerate(lines[2:], 1), first_pass=profile in {1, 2}, intro=intro)}
