"""Read one bounded UCLA degree map template. Retain identifiers and numeric facts only."""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from ...plans.parse import text
from ...verify import require

SCHOOL = "ucla.edu"
INDEX = "https://www.ugeducation.ucla.edu/tassels-to-the-left/majors/"
RENAME = "https://registrar.ucla.edu/announcements"
SEASONS = ("fall", "winter", "spring", "summer")
ALIASES = {
    "chicana and chicano studies": ("chicana/o and central american studies", "renamed_for_2026"),
    "communications": ("communication", "indexed_singular"),
    "elts with french and francophone":
        ("european languages and transcultural studies with french and francophone", "expanded_name")}
# Numbers in this template are either course labels, language levels or sequence placeholders.
NUMBER = re.compile(r"(?<!\w)M?\d{1,3}[A-Z]{0,3}(?!\w)")
TAGS = {
    "general_ed": r"\bGE\b", "upper": r"\bUD\b", "lower": r"\bLD\b",
    "preparation": r"\bPrep\b", "core": r"\bCore\b", "elective": r"\bElective\b",
    "major": r"\bMajor\b", "seminar": r"\bSeminar\b", "capstone": r"\bCapstone\b",
    "writing_2": r"\b(?:Writing II|WII)\b", "writing_1": r"\bWriting I\b", "elwr": r"\bELWR\b",
    "quantitative": r"\bQR\b", "ahi": r"\bAH&?I\b", "diversity": r"\bDiversity\b",
    "language": r"\bFL\b", "fiat_lux": r"\bFiat Lux\b", "lab": r"\bLab\b",
    "method": r"\bMethods?\b", "practice": r"\bPracticum\b", "sequence": r"\bSequence\b"}


def maps(raw):
    from lxml import html

    page = html.fromstring(raw.decode("utf-8"))
    links = [urljoin(INDEX, a.get("href")) for a in page.xpath("//a[@href]")
             if a.get("href").lower().endswith(".pdf") and text(a) != "PDF"]
    require(len(links) == len(set(links)) and all(u.startswith("https://www.ugeducation.ucla.edu/")
                                                  and not urlsplit(u).query for u in links), "PDF scope")
    return links


def link(title, programs):
    name = title.lower().replace("&", "and").replace(".", "").strip()
    name, method = ALIASES.get(name, (name, "unique_title"))
    matched = [p for p in programs if p["name"].lower() == name
               or p["name"].lower().removesuffix(" ba").removesuffix(" bs") == name]
    require(len(matched) == 1, f"ambiguous degree {name}")
    return {"program_id": matched[0]["program_id"], "method": method}


def identifiers(label):
    """Use source subject spellings. Mark numbers expanded locally, even if the source is wrong."""
    if label.startswith(("FL Level", "1st Math UD", "2nd Math UD")):
        return {}
    if label.startswith("Physics Prep (COMPTNG"):
        label = label.split("(", 1)[1]
    if label.startswith("Greek/Latin "):
        return {"language_pair_level": int(label[12])}
    compact = label == "SRP99"
    if compact:
        label = "SRP 99"
    hits = list(NUMBER.finditer(label))
    if not hits:
        require(not re.search(r"\d", label), "unknown numeric pattern")
        return {}
    refs = []
    subjects = []
    expanded = []
    operators = []
    for i, hit in enumerate(hits):
        prefix = label[(hits[i - 1].end() if i else 0):hit.start()].strip()
        if i:
            op = re.fullmatch(r"(?:\([HE]\))?\s*(or|/|\+)\s*(.*)", prefix)
            require(op, "unknown course connector")
            prefix = op[2].strip()
            operators.append(op[1])
        if not prefix and i:
            prefix = subjects[-1]
            expanded.append(i)
        require(re.fullmatch("[A-Za-z& ]+", prefix), "unknown subject")
        subjects.append(prefix)
        refs.append(prefix + " " + hit[0])
    if "or Elective" in label:
        operators.append("or_elective")
    out = {"labels": refs}
    if expanded:
        out["expanded"] = expanded
    if operators:
        out["links"] = operators
    if compact:
        out["compact"] = True
    if "(H)" in label or "(E)" in label:
        out["annotations"] = re.findall(r"\(([HE])\)", label)
    return out


def slot(label, credit, row):
    out = {"line": row, "units": credit}
    if not label:
        return {**out, "missing_label": True}
    label = " ".join(label.split())
    out.update(identifiers(label))
    tags = [name for name, expression in TAGS.items() if re.search(expression, label, re.I)]
    if tags:
        out["tags"] = tags
    if "*" in label:
        out["footnote"] = label.count("*")
    if label.startswith("FL Level"):
        out["language_levels"] = [int(n) for n in re.findall(r"FL Level (\d)", label)]
    if "Sequence" in label:
        out["sequence"] = [int(n) for n in re.findall(r"\d", label)]
    require(len(out) > 2, "unknown slot type")
    return out


def fields(page):
    import pymupdf

    flags = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES
    return [(round(s["bbox"][0], 2), round(s["bbox"][2], 2), round(s["origin"][1], 2), s["text"].strip())
            for b in page.get_text("dict", flags=flags)["blocks"]
            for line in b.get("lines", []) for s in line["spans"] if s["text"].strip()]


def cells(lines, length):
    years = sorted((s for s in lines if s[3].startswith("YEAR ")), key=lambda s: s[2])
    require([s[3] for s in years] == [f"YEAR {n}" for n in range(1, len(years) + 1)]
            and length <= len(years) <= 4, "year headers")
    origin = years[0][0]
    units = sorted([s for s in lines if s[3] == "Units"], key=lambda s: s[2])
    totals = sorted([s for s in lines if s[3] == "Quarter units:"], key=lambda s: s[2])
    require(len(totals) == len(units) == 16, "incomplete template")
    for k in range(4):
        unit_row = sorted(units[k * 4:k * 4 + 4])
        total_row = sorted(totals[k * 4:k * 4 + 4])
        for n, ((_, right, head, _), (_, _, base, _)) in enumerate(zip(unit_row, total_row)):
            left = origin - 2 if n == 0 else unit_row[n - 1][1] + 4
            segment = sorted([(x, end, y, t) for x, end, y, t in lines
                              if left <= x < right + 3 and head - 2 < y < base + 13],
                             key=lambda s: (s[2], s[0]))
            labels = [t for x, end, y, t in segment if y < head + 2]
            names = [(x, y, t) for x, end, y, t in segment if head + 2 <= y < base - 2 and end < right - 3]
            amounts = [(y, t) for x, end, y, t in segment if head + 2 <= y < base - 2 and end >= right - 3]
            total = [t for x, end, y, t in segment if base - 2 <= y < base + 2]
            cumulative = [t for x, end, y, t in segment if y >= base + 2]
            require(len(total) == 2 and total[0] == "Quarter units:" and total[1].isdigit(), "bad total")
            expected = ["Units", f"YEAR {k + 1}", "- Fall"] if not n else [SEASONS[n].title(), "Units"]
            missing = labels == ["Units"]
            require(sorted(labels) == sorted(expected) or missing and (k == 3 or (k, n) == (2, 2)), "quarter")
            # The unlabeled Spring column in year three aligns with two explicit Spring headers.
            if k == 2 and n == 2 and missing:
                for prev in (0, 4):
                    anchor = sorted(units[prev:prev + 4])[n]
                    require(abs(anchor[1] - right) < 1 and any(t == "Spring" and left <= x < right
                            and abs(y - anchor[2]) < 1 for x, _, y, t in lines), "spring alignment")
            field = {"band": k + 1, "column": n + 1, "units": int(total[1]), "items": []}
            if k < length:
                field.update(year=k + 1, season=SEASONS[n], season_origin="aligned" if missing else "printed")
            else:
                field["outside_plan"] = "blank" if k >= len(years) else "extra_heading"
            if cumulative:
                require(len(cumulative) == 2 and cumulative[1].isdigit(), "cumulative amount")
                target = re.fullmatch(r"ECP target \((\d+)\):", cumulative[0])
                require(target or cumulative[0] == "Cumulative units:", "cumulative heading")
                field["cumulative"] = int(cumulative[1])
                if target:
                    field["ecp_target"] = int(target[1])
            used = set()
            for y, t in amounts:
                line = round(6 * (y - head) / (base - head))
                require(t.isdigit() and 1 <= line <= 5 and abs(y - head - line * (base - head) / 6) <= 1.5,
                        "cell geometry")
                parts = sorted((x, idx, name) for idx, (x, yy, name) in enumerate(names) if abs(yy - y) <= 1.5)
                require(not used.intersection(idx for _, idx, _ in parts), "duplicate credit row")
                used.update(idx for _, idx, _ in parts)
                field["items"].append(slot(" ".join(t for _, _, t in parts), int(t), line))
            unused = [t for idx, (_, _, t) in enumerate(names) if idx not in used]
            if unused:
                require(unused == ["Apply to the major this quarter!"], "unpaired course label")
                field["major_application"] = True
            yield field


def extract(raw, url, programs):
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        for page in pdf:
            spans = fields(page)
            title = [t for _, _, _, t in spans if re.search(r"\d-YEAR PLAN", t)]
            if not title:
                require(not any(t == "Quarter units:" for _, _, _, t in spans), "missing title")
                continue
            require(len(title) == 1 and any("sample program plan" in t.lower() for _, _, _, t in spans)
                    and any("Fall 2024" in t for _, _, _, t in spans), "edition not confirmed")
            match = re.fullmatch(r"(.+?)\s*\| ([34])-YEAR PLAN(?: \(as of Fall 2024\))?", title[0])
            require(match, "new title format")
            name, length = match[1], int(match[2])
            grid = list(cells(spans, length))
            yield {"url": url, "page": page.number + 1, "title": name, **link(name, programs),
                   "plan_years": length, "terms": grid[:length * 4], "outside": grid[length * 4:]}
