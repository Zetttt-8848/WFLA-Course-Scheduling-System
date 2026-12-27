"""Gather the public CMU supplemental documents to an external local folder."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

from ...model import BASE
from ...verify import require
from .. import fetch

LANG = "https://www.cmu.edu/dietrich/lcal/academics/undergraduate/major-minor-pdfs/"
FILES = {
    "ams": "ams-major-requirements-2024",
    "chi": "chinese-major-reqs-f24",
    "fra": "french-franco-studies-major-f24",
    "ger": "german-studies-major-reqs-f24",
    "his": "hispanic-studies-major-reqs-f24",
    "jpn": "japanese-studies-major-reqs-f24",
    "rus": "russian-studies-major-requirements"
}
PDFS = {k: LANG+slug+".pdf" for k, slug in FILES.items() if k != "ams"}
INDEX_ONLY = LANG+FILES["ams"]+".pdf"
CFA = "https://www.cmu.edu/cfa/music/programs/undergraduate-programs/bfa-music-performance.html"
CMIST = "https://www.cmu.edu/cmist/academics/undergraduate-programs/bachelor-science-international-relations-political-science.html"
LCAL = "https://www.cmu.edu/admission/majors-programs/dietrich-college-of-humanities-social-sciences/lcal"
PAGES = {
    "music": "music-performance-bfa",
    "irps": "international-relations-political-science-bs",
    "languages": "languages-cultures-ba",
    "stats": "statistics-data-science-bs",
    "neuro": "biological-sciences-bs",
}
ADMIT = "https://www.cmu.edu/admission/majors-programs/"
ADMISSIONS = {
    "music": ADMIT+"college-of-fine-arts/school-of-music",
    "stats": ADMIT+"dietrich-college-of-humanities-social-sciences/statistics-data-science",
    "neuro": ADMIT+"mellon-college-of-science/biological-sciences",
}


def catalog():
    """Select normalized 2026-27 tables already held by the earlier three-campus study."""
    from ...model import read_rows
    data = {}
    for f in sorted((BASE/"pathways/branches/data/cmu.edu").glob("pages-*.jsonl")):
        for page in read_rows(f):
            for k, tail in PAGES.items():
                if page["url"].endswith("/"+tail+"/"):
                    require(k not in data, "ambiguous catalog URL")
                    data[k] = page
    require(data.keys() == PAGES.keys(), "incomplete CMU input")
    return data


def acquire(folder):
    folder = Path(folder)
    require(not folder.resolve().is_relative_to(BASE), "external scratch folder required")
    folder.mkdir(parents=True, exist_ok=True)
    fetch.fetch([p["url"] for p in catalog().values()]+[CMIST, CFA, LCAL]+list(ADMISSIONS.values()),
                folder, parallel=1)
    robot = RobotFileParser()
    robot.parse(fetch.read("https://www.cmu.edu/robots.txt", "www.cmu.edu").decode().splitlines())
    for k, url in PDFS.items():
        path = folder/(k+".pdf")
        if path.exists():
            continue
        require(robot.can_fetch(fetch.AGENT, url), "public download unavailable")
        sleep(max(2, robot.crawl_delay(fetch.AGENT) or 0))
        try:
            raw = fetch.read(url, "www.cmu.edu")
            require(raw.startswith(b"%PDF"), "PDF missing")
            path.write_bytes(raw)
            print(k, len(raw), flush=True)
        except HTTPError as ex:
            print(k, ex.code, flush=True)
            if ex.code not in (404, 410):
                return
        except OSError as ex:
            print(k, type(ex).__name__, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, required=True)
    acquire(cli.parse_args().raw)
