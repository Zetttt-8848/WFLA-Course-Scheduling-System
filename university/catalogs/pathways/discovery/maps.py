"""Preserve advising timelines separately from the requirements and plan of study."""
from __future__ import annotations

from collections import defaultdict
import re
from urllib.parse import urljoin

from ...plans.parse import text
from ...requirements.leaf.tables import tags
from ...verify import require
from ..branches.directory import key
from ..native import document

SCHOOL = "berkeley.edu"
INDEX = "https://discovery.berkeley.edu/students/major-maps"
CATALOG = "https://undergraduate.catalog.berkeley.edu/programs/"
# A purposive sample of catalog links seen on school maps, including two versions
# of Earth and Planetary Science. Rebuilding requires the original link evidence.
IDS = ("25072U 25540U 253D2U 25101U A5201U 25246U 25666U A5891U 70141U 252B2U 10153U 25153U "
       "101A1U 10294U 252A4U 25179U A50AMU 16333U 16306U 25063U 04351U 25396U 25975U ZyzKwOllMJK8cFfd0uW6 "
       "16330U 16342U 79249U 25360U 25492U 25429U 25699U 25192U 25651U 25780U 25867U 16315U 25345U 25510U "
       "25974U 25594U 043A2U 04779U 04206U 16300U").split()
ALIAS = {
    "Applied Mathematics": ["Mathematics, Applied"],
    "Art Practice": ["Art, Practice of"],
    "History of Art": ["Art, History of"],
    "Astrophysics": ["Astrophysics (including Astronomy)"],
    "Slavic Languages and Literatures": ["Slavic"],
    "Middle Eastern Languages and Cultures": ["Middle Eastern Languages and Culture"],
    "Robinson Life Science, Business, and Entrepreneurship": [
        "Robinson Life Science, Business, and Entrepreneurship Program"],
    "Business Administration": ["Global Management Program", "Spieker Undergraduate Business Program"],
}
DECLARED = {
    "Four-Year Student Timeline": "four_year",
    "Transfer Student Timeline": "transfer",
    "Spieker Program Timeline (Four Year)": "spieker_four_year",
    "Global Management Program Timeline": "global_management",
    "Spieker Program Timeline (Continuing Students)": "spieker_continuing",
    "Spieker Program Timeline (Transfer Students)": "spieker_transfer",
}
PERIOD = re.compile(r"(First|Second|Third|Fourth)(?: \+ Fifth)? (?:Year|Semesters?)|Summer")
TOKEN = re.compile(r"(?<![A-Za-z0-9&])(?:ETH STDS?|ENV DES|COM LIT|(?:COG|COMP|POL) SCI|"
                   r"[A-Z][A-Z&]{1,12}) [A-Z]{0,2}\d{1,3}[A-Z]{0,2}(?!\w)")
SKIP = {"GPA", "AP", "IB", "SAT", "ACT", "UC", "UCs", "TOEFL", "GRE"}


def catalog_index(raw):
    found = {}
    for n, a in enumerate(document(raw).xpath('//a[starts-with(@href,"/students/major-maps/")]'), 1):
        u = urljoin(INDEX, a.get("href"))
        require(u.startswith(INDEX + "/") and u not in found and text(a), "duplicate or unknown map")
        found[u] = {"label": text(a), "at": n}
    return found


def matches(label, programs):
    if label in ALIAS:
        return "reviewed_title", sorted(p["program_id"] for p in programs if p["name"] in ALIAS[label])
    exact = sorted(p["program_id"] for p in programs if key(p["name"]) == key(label))
    if exact:
        return "title", exact
    normalized = key(label)
    ids = []
    for p in programs:
        if p["name"].startswith(("Engineering Science Programs / ", "Management, Entrepreneurship, and Technology")):
            suffix = p["name"].split(" / ")[-1].replace("Material Sciences", "Materials Science")
            if key(suffix) == normalized:
                ids.append(p["program_id"])
    return "track_suffix" if ids else "unmatched", sorted(ids)


def tokens(words):
    return [c for c in TOKEN.findall(words) if c.split()[0] not in SKIP]


def parse_map(raw):
    doc = document(raw)
    found = defaultdict(list)
    for i, a in enumerate(doc.xpath("//a[@href]"), 1):
        href = a.get("href")
        if href.startswith(CATALOG) and href.removeprefix(CATALOG) in IDS:
            found[href.removeprefix(CATALOG)].append(i)
    timelines = []
    for i, h in enumerate(doc.xpath("//h3"), 1):
        name = text(h)
        if not PERIOD.fullmatch(name):
            continue
        heading = h.xpath("preceding::h2[1]")
        require(heading and text(heading[0]) in DECLARED, "unexpected timeline type")
        kind = DECLARED[text(heading[0])]
        if not timelines or timelines[-1]["role"] != kind:
            timelines.append({"role": kind, "periods": []})
        p = {"heading": i, "label": name, "study_rows": []}
        section = h.getparent()
        active = False
        for j, node in enumerate(section.xpath(".//h4|.//li[not(.//li)]"), 1):
            words = text(node)
            if node.tag == "h4":
                active = words in {"Plan Your Studies", "Explore Your Major"}
            elif active:
                markers = tags(words)
                if re.search(r"\b(?:apply|application)\b", words, re.I):
                    markers.append("application")
                if re.search(r"\b(?:advis(?:e|or)|advising)\b", words, re.I):
                    markers.append("advising")
                p["study_rows"].append([j, tokens(words), markers])
        timelines[-1]["periods"].append(p)
    state = "timeline" if timelines else "coming_soon" if any(
        "Coming Soon" in text(h) for h in doc.xpath("//h2")) else "no_matching_timeline"
    return {"status": state, "timelines": timelines, "catalog_links": dict(found)}
