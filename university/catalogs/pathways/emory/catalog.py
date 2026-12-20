"""Recover campus degree pages from the ECAS department directory only."""
from __future__ import annotations

from collections import Counter
import re
from urllib.parse import urljoin

from ...plans.collect import candidates
from ...plans.parse import text
from ...verify import require
from .rules import details

SCHOOL = "emory.edu"
ROOT = "https://college.catalog.emory.edu/"
INDEX = ROOT + "dept/dept/dept"
DEGREE = ROOT + "ecaspolicies/degreereqs"
LOAD = ROOT + "ecaspolicies/courseload"
POLICY_DEPT = "https://polisci.emory.edu/undergraduate/degree-options/qtm-ppa.html"
ALIASES = {
    "Public Policy Analysis": "Public Policy and Analysis",
    "BBA + Quantitative Science": "BBA + Quantitative Sciences",
    "Neuroscience and Behavior Biology": "Neuroscience and Behavioral Biology"}
LABEL = re.compile(r"^(.+) \((BA|BS|Co-Major|Second Major)\)$")
FIELDS = re.compile(r"(?<![\w-])([A-Z][A-Za-z&]{1,18})(?:\s+(OX))?\s*(\d{3}[A-Z]{0,2}(?:_OX)?)\b")
NEXT_NUMBER = re.compile(r"\s*(?:,\s*(?:and|or)?|/|\+|and|or)\s*(\d{3}[A-Z]{0,2}(?:_OX)?)\b")
# Long subject names are kept verbatim. A department name is not a canonical registration prefix.
SUBJECTS = set("""AAS AFS AMST ANCMED ANT ANTH ARAB ARTHIST ARTVIS BIO BIOL CHEM CHN CPLT CS DANC
DATASCI EAS ECON ECS ENG ENGCW ENGRD ENVS FILM FIN GEOL GER HIST HLTH IDS JPN JS KRN LACS LING MATH
MESAS MUS NBB NRSG PE PHIL PHY PHYC PHYS POLS PORT PSYC QTM REES REL RUSS SOC SPAN SUST THEA WS
WGSS WGS ARTH Ant Anthropology Arabic Bio Biol Biology Chem Chemistry Chinese Classics Econ Economics
English French Greek History Latin Ling Linguistics Math Mathematics Philosophy Phys Physics Psyc Psych
Psychology Religion Russian Sociology Span Spanish Italian Theater Japanese Portuguese""".split())
TAGS = {
    "choice_hint": r"\bor\b|\beither\b|\bchoose\b|\bselection\b|\bselected\b",
    "pre_hint": r"\bpre-?requisite|\bprior to\b|\bbefore enrolling\b",
    "co_hint": r"\bco-?requisite|\bconcurrently\b",
    "grade_hint": r"\bgrade\b|\bGPA\b|S/U",
    "transfer_hint": r"\btransfer|\boverseas\b|\babroad\b",
    "permission_hint": r"\bapproval\b|\bpermission\b",
    "alternative_hint": r"\bsubstitut|\bin lieu of|\bwaiv",
    "upper_bound_hint": r"\bat most\b|\bno more than\b|\bmaximum\b",
    "lower_bound_hint": r"\bat least\b|\bminimum\b",
    "lab_hint": r"\blab(?:s|oratory|oratories)?\b",
    "advanced_standing_hint": r"\bAP\b|\bIB\b",
}
AMOUNTS = re.compile(r"(?<![\d.])(\d{1,2})(?:\s*[-–]\s*(\d{1,2}))?\s+(credit hours?|hours?|credits?|courses?|classes|units?)\b", re.I)


def body(raw):
    from lxml import html
    main, = html.fromstring(raw.decode("utf8")).xpath('//*[@id="main-content"]')
    return main


def paragraphs(doc):
    return [text(t) for t in doc.xpath(".//p[not(ancestor::table)]") if text(t)]


def departments(doc):
    result = []
    for i, a in enumerate(doc.xpath(".//td//a[@href]"), 1):
        url = urljoin(INDEX, a.get("href"))
        require(url.startswith(ROOT + "pages/"), "department link")
        result.append({"index": i, "name": text(a), "url": url})
    return result


def inventory(depts, get):
    selected = {}
    excluded = Counter()
    for dept in depts:
        links = []
        for n, a in enumerate(body(get(dept["url"])).xpath(".//a[@href]"), 1):
            label = text(a)
            url = urljoin(dept["url"], a.get("href"))
            if not url.startswith(ROOT + "pages/"):
                require(not LABEL.fullmatch(label), "degree outside catalog")
                continue
            if LABEL.fullmatch(label):
                links.append([n, label, url])
                entry = selected.setdefault(url, {"label": label, "url": url, "departments": []})
                require(entry["label"] == label, "same URL, different names")
                entry["departments"].append(dept["index"])
            elif label.endswith("(Minor)"):
                excluded["minor"] += 1
            else:
                require(url in {d["url"] for d in depts}, "unknown catalog link")
                excluded["another_department"] += 1
        dept["links"] = links
    return list(selected.values()), dict(excluded)


def key(name):
    return re.sub("[^a-z]", "", name.casefold().replace("&", "and"))


def directory():
    all_entries = candidates(SCHOOL)
    entries = {key(p["name"]): p for p in all_entries}
    require(len(entries) == len(all_entries), "directory ambiguity")
    return entries


def link(row, by_name):
    label = LABEL.fullmatch(row["label"])[1]
    p = by_name.get(key(ALIASES.get(label, label)))
    if not p:
        return {"program_id": None, "method": "unresolved", "unit_ids": []}
    require(row["fields"]["degree"] in p["degree"].split(" / "), "degree mismatch")
    return {"program_id": p["program_id"], "method": "explicit_alias" if label in ALIASES else "name",
            "unit_ids": p["unit_ids"]}


def counts(value):
    line = value.replace("–", "-").replace("—", "-")
    m = re.fullmatch(r"(Minimum of )?(\d+)(?:\s*-\s*(\d+))?(\+)?", line, re.I)
    require(m, "unreviewed count format")
    if m[1] or m[4]:
        return [int(m[2]), None]
    return [int(m[2]), int(m[3] or m[2])]


def heading(doc, label):
    fields = {}
    table = doc.xpath(".//table")[0]
    tags = ({"DEGREE AWARDED", "DEGREE AWRDED", "DEZGREE AWRDED"},
            {"HOURS TO COMPLETE", "HOURS TO COMPLET", "HOURS TO COPLETE"},
            {"COURSES REQUIRED", "COURSE REQUIREMENTS"})
    for j, name in enumerate(("degree", "hours", "courses")):
        cells = table.xpath(".//tr")[j].xpath("./td|./th")
        tag, value = [text(t) for t in cells if text(t)]
        require(tag.upper() in tags[j], "catalog field")
        fields[name] = value.upper() if j == 0 else counts(value)
    title = text(doc.xpath(".//h1")[0])
    require(key(label.split(" (")[0]).replace("behavior", "behaviour") ==
            key(title.split(" (")[0]).replace("behavior", "behaviour"), "department vs page name " + label)
    return fields


def snippet(n, paragraph):
    refs = []
    continuation = []
    for match in FIELDS.finditer(paragraph):
        subject, campus, number = match.groups()
        if subject not in SUBJECTS or re.match(r"[\s/-]*(?:[1234]00[ /-]*)?level\b",
                                               paragraph[match.end():], re.I):
            continue
        refs.append(" ".join(p for p in (subject, campus, number) if p))
        pos = match.end()
        while extended := NEXT_NUMBER.match(paragraph, pos):
            pos = extended.end()
            if re.match(r"[\s/-]*level\b", paragraph[pos:], re.I):
                break
            continuation.append([refs[-1], extended[1]])
    hints = [tag for tag, pat in TAGS.items() if re.search(pat, paragraph, re.I)]
    amounts = [[int(lo), int(hi or lo), unit.lower()] for lo, hi, unit in AMOUNTS.findall(paragraph)]
    return [n, list(dict.fromkeys(refs)), hints, amounts, continuation]


def profile(raw, spec, names):
    doc = body(raw)
    fields = heading(doc, spec["label"])
    lines = paragraphs(doc)
    refs = [snippet(n, t) for n, t in enumerate(lines, 1)]
    tables = []
    for table_num, table in enumerate(doc.xpath(".//table")[1:], 2):
        for i, tr in enumerate(table.xpath(".//tr"), 1):
            for j, cell in enumerate(tr.xpath("./td|./th"), 1):
                fact = snippet(j, text(cell))
                if fact[1]:
                    tables.append([table_num, i, j, fact[1]])
    item = {**spec, "fields": fields, "paragraphs": len(lines),
            "blocks": [r for r in refs if any(r[1:])], "table_labels": tables,
            "structured": details(spec["label"], lines)}
    return {**item, **link(item, names)}


def references(row):
    return {label for _, refs, *_ in row["blocks"] for label in refs} | {
        label for _, _, _, labels in row["table_labels"] for label in labels}
