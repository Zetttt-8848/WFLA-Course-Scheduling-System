"""Resolve the LSA menu independently of the schoolwide admissions directory."""
from __future__ import annotations
import re
from pathlib import Path

from ...plans.collect import candidates
from ...model import read_json
from ...verify import require

SCHOOL, REVIEW, VERSION = "umich.edu", "2026-12-26", "umich-lsa-2026-v1"
ROOT = "https://lsa.umich.edu/lsa/academics/majors-minors"
INDEX = Path(__file__).with_name("index.json")
COLLEGE = "College of Literature, Science, and the Arts (LSA)"
ALIASES = {
    "theenvironment": "environment",
    "latinaandlatinostudies": "latinalatinostudies",
    "psychologygeneralsocialscience": "psychology",
}
PLANT = "plantbiology"
BBS = "biotechnologyandbioenvironmentalsciences"
BGS = "generalstudies"


def extract_menu(captures):
    """Read one or more overlapping views of the school menu. Keep source line, role and broad field."""
    positions = {}
    for text in captures:
        for line in text.splitlines():
            m = re.match(r"^L(\d+): 【\d+†(.+?)】 \[Button: (M|sm)\] \[Button: (NAT|SOC|HUM|INT)\]", line)
            if m:
                n = int(m[1])
                item = [n, m[2], m[3], m[4]]
                require(positions.get(n, item) == item, "changed menu line")
                positions[n] = item
    return [positions[n] for n in sorted(positions)]


def key(s):
    """Preserve Ancient/Modern Greek and specific programs. Drop identified display suffixes only."""
    bare = re.sub(r"\s+\(Administered by the Residential College\)|\s+\(BS\)$|"
                  r"\s+\((?:Sub-)?Major\)$|\s+\[[^\]]+\]| (?:[sS]ub-?)?[Mm]ajor$|"
                  r"\s+\((?:A\.B\. or B\.S\.|B\.A\. or B\.S\.|B\.S\.|BCN|ICS|EEB|PPE)\)", "", s)
    k = re.sub("[^a-z0-9]", "", bare.lower().replace("&", "and"))
    return ALIASES.get(k, k)


def entries():
    result = {}
    for i, title, role, field in read_json(INDEX):
        k = key(title)
        require(k and k not in result and role in {"M", "sm"} and field in {"NAT", "HUM", "SOC", "INT"},
                "ambiguous LSA listing")
        result[k] = {"line": i, "key": k, "label": title, "role": role, "discipline": field, "index": ROOT}
    return result


def prior():
    """An admissions record from the College of Engineering never matches an LSA subject."""
    rows = [x for x in candidates(SCHOOL) if x["identity"] == COLLEGE]
    by_name = {key(x["name"]): x for x in rows}
    require(len(by_name) == len(rows), "admissions name collision")
    return by_name
