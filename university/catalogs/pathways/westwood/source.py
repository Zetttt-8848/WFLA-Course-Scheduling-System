"""UCLA's public degree pages and linked site map. Parse static markup only."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.request import urlopen
from xml.etree import ElementTree

from ...model import digest
from ...verify import require

RELEASE = Path(__file__).parent
SCHOOL = "ucla.edu"
TERM = "2026-27"
YEAR = "2026"
VERSION = "westwood-degree-trees-v1"
REVIEW = "2026-12-26"
HOST = "https://catalog.registrar.ucla.edu"
MAP = HOST + "/sitemap.xml"
MAJORS = HOST + "/major/2026/"
PREFIX = HOST + "/course/2026/"
PUBLIC = ("title", "search_title", "degree_level", "degree_objective", "academic_item_type",
          "academic_org", "sub_academic_org", "parent_academic_org", "published_in_handbook",
          "status", "version_name", "implementation_year", "entry_to_the_major", "enrollment_rules",
          "curriculumStructure")
# Bachelor slugs without a terminal degree abbreviation. Confirmed by undergraduate/major flags.
ADDITIONAL = {
    "INDIVIDUALFIELDOFCONCENTRATIONBAINARTSANDARCHITECTURE",
    "INDIVIDUALFIELDOFCONCENTRATIONBAINLETTERSANDSCIENCE",
    "INDIVIDUALFIELDOFCONCENTRATIONBAINTHEATERFILMANDTELEVISION",
    "INDIVIDUALFIELDOFCONCENTRATIONBSINLETTERSANDSCIENCE",
    "NURSINGBSPRELICENSURE",
}


def date():
    return datetime.now(timezone.utc).date().isoformat()


def get(url):
    require(re.fullmatch(re.escape(HOST) + r"/(?:sitemap\.xml|sitemap/sitemap-[0-9-]+\.xml|"
                         r"(?:course|major)/2026/[A-Z0-9]+)", url), "unlisted catalog path")
    with urlopen(url, timeout=35) as response:
        require(response.url == url, "unexpected redirect")
        raw = response.read(5_000_001)
    require(len(raw) <= 5_000_000, "unexpected payload size")
    return raw


def document(raw, fields):
    page = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', raw.decode(), re.S)
    require(page, "public catalog markup changed")
    # Only version and page content. No execution, configuration data, remote API or search payloads.
    props = json.loads(page[1])["props"]["pageProps"]
    periods = props["annualisedSiteConfig"]
    require(periods["currentYear"] == YEAR and any(r["label"] == TERM and r["value"] == "current"
                                                   for r in periods["years"]), "wrong edition")
    return {k: props["pageContent"].get(k) for k in fields}


def page(url):
    raw = get(url)
    return {"url": url, "final": url, "accessed": date(), "sha256": digest(raw), "content": document(raw, PUBLIC)}


def map_part(index, n):
    items = ElementTree.fromstring(index).findall(".//{*}loc")
    require(0 < n <= len(items), "unavailable map")
    return items[n-1].text


def map_rows(raw, prefix):
    root = ElementTree.fromstring(raw)
    for i, row in enumerate(root.findall("{*}url"), 1):
        url = row.findtext("{*}loc")
        if not url.startswith(prefix):
            continue
        yield i, url[len(prefix):], row.findtext("{*}lastmod")


def menu(index, raw, accessed=REVIEW):
    part = map_part(index, 10)
    rows = list(map_rows(raw, MAJORS))
    unique = sorted({slug for _, slug, _ in rows})
    selected = []
    for slug in unique:
        if slug.endswith(("BA", "BS", "BM")) or slug in ADDITIONAL:
            require(re.fullmatch("[A-Z0-9]+", slug), "slug changed")
            selected.append({"slug": slug, "index_rows": [[n, mod] for n, s, mod in rows if s == slug]})
    require(len(rows) == 313 and len(selected) == 145, "new edition requires scope review")
    return {"index": MAP, "index_sha256": digest(index), "source": part, "source_sha256": digest(raw),
            "accessed": accessed, "major_url_rows_in_part": len(rows), "unique_major_slugs_in_part": len(unique),
            "selected": selected}
