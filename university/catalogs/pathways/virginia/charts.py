"""Only reviewed structured facts from two one-page PDFs. Never apply these to different bytes."""
from __future__ import annotations

from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
import time

from ...model import BASE, digest
from ...verify import require
from ..fetch import AGENT, read

PDFS = {
    "p11b": ("va-neuro.pdf", "229fdf718f4d35d1acddf76d37df8e56dc051e0a909d70351cd09a00b050e5a4"),
    "p13c": ("va-ba-biology.pdf", "04ebfeb95d562ce230e57e55b415573120e9c7c2f9ae558a0eebe1297e765a67")}


def document(root, ref, url, refresh):
    name, checksum = PDFS[ref]
    path = root / name
    require(not path.resolve().is_relative_to(BASE.resolve()), "cache outside release")
    if refresh and not path.exists():
        host = urlsplit(url).hostname
        b = RobotFileParser()
        try:
            b.parse(read("https://" + host + "/robots.txt", host).decode("utf8").splitlines())
        except HTTPError as e:
            if e.code != 404:
                raise
            b.parse([])
        require(b.can_fetch(AGENT, url), "PDF access")
        time.sleep(max(3, b.crawl_delay(AGENT) or 0))
        raw = read(url, host)
        require(raw.startswith(b"%PDF") and digest(raw) == checksum, "review new PDF")
        root.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    raw = path.read_bytes()
    require(digest(raw) == checksum, "changed PDF")
    return raw, path


# (row relation or printed course, credits). Blank general-education spaces are deliberately not filled.
NEURO = [
    (14, [("SPAN 1010", 4), ("ENWR 1510", 3), ("PSYC 2005", 3), ("EGMT 1510", 2), ("EGMT 1520", 2)]),
    (15, [("SPAN 1020", 4), ("STAT 1602", 3), ("BIOL 2100", 4), ("EGMT 1530", 2), ("EGMT 1540", 2)]),
    (16, [("SPAN 2010", 3), ("MATH 1310", 3), ("PSYC 2200", 3), ("PSYC 3006", 4), ("elective", 3)]),
    (15, [("SPAN 2020", 3), ("DRAM 1020", 3), ("PSYC 3160", 3), ("PSYC 2410", 3), ("elective", 3)]),
    (15, [("ENWR 3900", 3), ("ANTH 2280", 3), ("PSYC 3250", 3), ("PSYC 3235", 3), ("elective", 3)]),
    (15, [("GDS 3114", 3), ("PSYC 3210", 3), ("PSYC 3200", 3), ("STAT 3080", 3), ("elective", 3)]),
    (15, [("CHEM 1500", 3), ("PSYC 3240", 3), ("PSYC 4265", 3), ("elective", 3), ("elective", 3)]),
    (15, [("PSYC 4155", 3), ("PSYC 4255", 3), ("elective", 3), ("elective", 3), ("elective", 3)])]
BIO = [
    ([14, 15], [("BIOL 2100", 3), ("CHEM 1410", 3), ("CHEM 1411", 1), ("engagements", 4)]),
    ([14, 15], [("BIOL 2200", 3), ("CHEM 1420", 3), ("CHEM 1421", 1), ("engagements", 4)]),
    ([15, 16], [("biology_core", 3), ("STAT 2020|STAT 2120", 4)]),
    (15, [("biology_core", 3), ("math_or_stats", 3)]),
    ([15, 16], [("biology_core", 3), ("physics_1", 3), ("workshop_1", 1)]),
    ([15, 16], [("biology_elective", 3), ("physics_2", 3), ("workshop_2", 1)]),
    (15, [("biology_elective", 3)] * 2), (15, [("biology_elective", 3)] * 2)]
BIO_RULES = {
    "ref": "p13c", "page": 1, "catalog": "2026-27", "declare_since": "2026-08-01",
    "degree_credits": 120, "biology_core": ["BIOL 3000", "BIOL 3010", "BIOL 3020"],
    "biology_elective": {"credits": 15, "approved_lab": True, "min_from_list": 1,
                         "choices": ["BIOL " + str(i) for i in (3030, 3040, 3050, 3090, 3180, 3240, 3250, 3270, 3450)]},
    "physics_pairs": {"1": [[2010, 2030], [1420, 1429], [1425, 1429]],
                      "2": [[2020, 2040], [2410, 2419], [2415, 2419]]},
    "physics_prefix": "PHYS", "math_or_stats_review": True, "accelerated_chemistry_review": True}


def semester_rows(source):
    terms = []
    for j, (total, rows) in enumerate(source):
        items = []
        for i, (tag, value) in enumerate(rows, 1):
            codes = tag.split("|") if tag[0].isupper() else []
            items.append({"line": i, "labels": codes, "credits": value, "relation": "one_of" if
                          "|" in tag else "example" if codes else tag})
        terms.append({"page": 1, "year": 1+j//2, "season": ("fall", "spring")[j % 2], "items": items,
                      "credit_range": total if isinstance(total, list) else [total, total]})
    return terms
