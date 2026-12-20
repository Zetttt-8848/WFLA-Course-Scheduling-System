"""Preserve only published structure, program links, numeric observations and course identifiers."""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ...plans.parse import text
from ...requirements.leaf.tables import quantity, tags
from ...verify import require
from ..native import document

SCHOOL = "bc.edu"
INDEX = "https://www.bc.edu/bc-web/academics/sites/university-catalog/undergraduate.html"
HOME = "https://www.bc.edu/content/bc-web/academics/sites/university-catalog.html"
PREFIX = "/content/bc-web/academics/sites/university-catalog/undergraduate/"
PICK = ("csom/", "mcas/")
INCLUDE = {"csom", "mcas", "cson", "lynch", "schiller"}
YEARS = re.compile(r"(Freshman|Sophomore|Junior|Senior|First|Second|Third|Fourth) Year")
CODE = re.compile(r"(?<![A-Za-z0-9])([A-Z]{4}) ?(\d{4})(?![A-Za-z0-9])")
TAIL = re.compile(r"^\s*[–—-]\s*(\d{4})\b")
NURSING = "Typical Plan of Study for Class of 2019 and Forward"
AAD = "mcas/african-and-african-diaspora-studies"
SELECTED = {
    AAD: ["Sample Schedule for Intellectual Traditions and Cultural Production",
          "Sample Schedule for Politics and Social Inquiry"],
    "cson": [NURSING],
    "mcas/chemistry": ["Major Requirements"],
    "mcas/biochemistry": ["Recommended Course Sequencing for Biochemistry Majors"],
    "mcas/music": ["Recommended Course of Study"],
}
GROUPS = {
    "csom/accounting": ["Accounting", "Accounting for Finance and Consulting"],
    "csom/management-organization": ["Management and Leadership"],
    "cson": ["Nursing"],
    "schiller": ["Global Public Health and the Common Good"],
    "mcas/art-art-history-film": ["Studio Art", "Art History", "Film Studies"],
    "mcas/earth-environmental-sciences": ["Geological Sciences", "Environmental Geoscience"],
    "mcas/psychology": ["Psychology", "Neuroscience"],
    "mcas/romance-languages-literatures": ["Hispanic Studies", "Italian", "French"],
    "mcas/interdisciplinary-programs-minors": ["Independent"],
    "mcas/islamic-civilization-societies": ["Islamic Civilization and Societies"],
    "mcas/physics": ["Physics", "Applied Physics"],
    "mcas/eastern-slavic-german-studies": ["German Studies", "Linguistics", "Russian", "Slavic Studies"],
    "lynch": ["American Heritages", "Applied Psychology and Human Development", "Elementary Education",
              "Mathematics/Computer Science", "Perspectives on Spanish America", "Secondary Education",
              "Transformative Educational Studies"],
}


def directory(raw):
    targets = {}
    for i, a in enumerate(document(raw).xpath('//a[contains(@href,"/university-catalog/undergraduate/")]'), 1):
        href = a.get("href")
        require(href.startswith(PREFIX) and href.endswith(".html"), "catalog location changed")
        key = href.removeprefix(PREFIX).removesuffix(".html")
        if key in INCLUDE or key.startswith(PICK):
            item = targets.setdefault(key, {"key": key, "at": [], "label": text(a), "url": urljoin(INDEX, href)})
            item["at"].append(i)
    return targets


def mapping(p, targets, units):
    name = p["name"].split(":", 1)[0].rstrip(" *")
    explicit = [k for k, names in GROUPS.items() if name in names]
    if explicit:
        require(len(explicit) == 1 and explicit[0] in targets, "review program mapping")
        key = explicit[0]
        return ("school_context" if key in {"cson", "lynch"} else "reviewed_context"), key
    prefix = "csom/" if any(units[uid].startswith("Carroll") for uid in p["unit_ids"]) else "mcas/"
    key = prefix + name.lower().replace(" ", "-")
    if key not in targets:
        return "unmatched", None
    return "department_context", key


def codes(words):
    result = []
    for m in CODE.finditer(words):
        tail = TAIL.match(words[m.end():])
        result.append([m[1] + m[2], tail[1] if tail else None])
    return result


def markers(words):
    flags = tags(words)
    for tag in ("major", "minor", "graduate", "undergraduate", "flexible"):
        if re.search(r"\b" + tag + r"s?\b", words, re.I):
            flags.append(tag)
    if re.search(r"\b[A-Z]{3,5}(?:\d{4})?/[A-Z]{3,5}\d{4}", words):
        flags.append("slash")
    return flags


def sample(key, root, title):
    # Each of the six reviewed sequences is a list of sibling headings. Stop when
    # an outside heading (including the next sample or a minor) enters the sequence.
    headings = root.xpath('.//h3|.//h4|.//h5')
    hits = [(i, el) for i, el in enumerate(headings, 1) if text(el) == title
            and any(YEARS.fullmatch(text(x)) for x in el.itersiblings() if x.tag in {"h4", "h5"})]
    require(len(hits) == 1, "sample changed or ambiguous")
    pos, header = hits[0]
    heading_no = {n: i for i, n in enumerate(headings, 1)}
    years = []
    term = None
    for el in header.itersiblings():
        raw = text(el)
        if el.tag in {"h3", "h4", "h5"}:
            if YEARS.fullmatch(raw):
                years.append({"label": raw, "heading": heading_no[el], "items": []})
                term = None
            elif key == "cson" and raw in {"Semester I", "Semester II"}:
                term = raw
            else:
                break
        elif years and el.tag in {"ul", "p"}:
            if key == "cson" and el.tag != "ul":
                continue
            if key in {"mcas/chemistry", "mcas/music"} and years[-1]["items"]:
                continue  # only the first paragraph immediately below each heading
            for item in (el.xpath("./li") if el.tag == "ul" else [el]):
                label = text(item)
                years[-1]["items"].append([term, codes(label), markers(label)])
    require(len(years) == 4 and all(y["items"] for y in years), "missing sample year")
    return {"title": title, "heading": pos, "years": years}


def parse(raw, key):
    node = document(raw).xpath("//main")
    require(len(node) == 1, "ambiguous main area")
    root = node[0]
    plans = [sample(key, root, title) for title in SELECTED.get(key, [])]
    observed = []
    nodes = root.xpath(".//*[self::p or self::h3 or self::h4 or self::h5 or (self::li and not(.//li or .//p))]")
    for i, el in enumerate(nodes, 1):
        words = text(el)
        matches = codes(words)
        q = quantity(words)
        flags = markers(words)
        if matches or q or (flags and el.tag in {"h3", "h4", "h5"}):
            observed.append([i, el.tag, matches, flags, q])
    return {"observations": observed, "samples": plans}
