"""Public College selector snapshot. Preserve separate published and directory denominators."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from html import unescape
import json
from pathlib import Path
import re
from urllib.request import urlopen

from ...model import digest, read_json, write_json
from ...plans.collect import candidates
from ...verify import require

RELEASE = Path(__file__).parent
ACCESSED = "2026-12-26"
SCHOOL = "uchicago.edu"
VERSION = "chicago-college-2026-v1"
ROOT = "https://college.uchicago.edu"
SOURCE = ROOT + "/academics/programs-study"
PUBLIC = ROOT + "/api/v1/programs"
ALIASES = {"Astronomy and Astrophysics": "Astrophysics", "Public Policy Studies": "Public Policy"}
SUB = {"Mathematics": ("Applied Mathematics", "BS degree in applied mathematics"),
       "Philosophy": ("Philosophy & Allied Fields", "Philosophy and Allied Fields")}


def catalog():
    src = candidates(SCHOOL)
    lookup = {i["name"]: i for i in src}
    require(len(lookup) == len(src) == 58, "original directory changed")
    return lookup


def project(html, payload):
    """Only the selector data explicitly referenced on the public Programs of Study page."""
    text = html.decode()
    path = re.search(r'<uc-selector-program\s+datasource="([^"]+)"', text)
    require(path and ROOT + path[1] == PUBLIC, "unidentified menu")
    counts = re.search(r"(\d+) Majors & (\d+) Minors", unescape(text))
    require(counts, "no summary")
    records = json.loads(payload)["programs"]
    refs = catalog()
    rows = []
    for n, record in enumerate(records, 1):
        name, tags = record["name"], record["types"]
        matches = []
        if "Major" in tags:
            title = ALIASES.get(name, name)
            if title in refs:
                mode = "name_alias" if name != title else "exact"
                matches.append([refs[title]["program_id"], mode])
            if name in SUB:
                subtitle, phrase = SUB[name]
                require(phrase.lower() in record["text"].lower(), "missing degree detail")
                matches.append([refs[subtitle]["program_id"], "nested_option"])
        rows.append({"position": n, "title": name, "division": record["division"], "types": tags,
                     "directory": matches})
    require(len({r["title"] for r in rows}) == len(rows), "ambiguous program name")
    return {"url": SOURCE, "accessed": ACCESSED, "page_sha256": digest(html), "source": PUBLIC,
            "source_sha256": digest(payload), "page_majors": int(counts[1]), "page_minors": int(counts[2]),
            "selector_tags": dict(Counter(t for row in rows for t in row["types"])),
            "status": "unresolved_denominators", "rows": rows}


def load(folder=RELEASE):
    return read_json(folder / "menu.json")


def mapping(folder=RELEASE):
    result = {}
    for item in load(folder)["rows"]:
        for pid, kind in item["directory"]:
            require(pid not in result, "duplicate program")
            result[pid] = {"menu_position": item["position"], "relation": kind,
                           "division": item["division"], "title": item["title"]}
    return result


def fetch():
    with urlopen(SOURCE, timeout=35) as response:
        require(response.url == SOURCE, "unexpected redirect")
        page = response.read()
    require(b'<uc-selector-program' in page and b'datasource="/api/v1/programs"' in page, "unknown directory")
    with urlopen(PUBLIC, timeout=35) as response:
        require(response.url == PUBLIC, "unexpected redirect")
        value = project(page, response.read())
    value["accessed"] = datetime.now(timezone.utc).date().isoformat()
    return value


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "supply a new path")
    write_json(args.out, fetch())
