"""Verify normalized public facts. The hashes cover these transcriptions only."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from ...model import BASE, digest
from ...verify import require

ROOT = Path(__file__).resolve().parent
SEAL = {
    "crosswalk.csv": "aa362bc4d1d4313897334d179de51b4d48b1730942d3d3504782e527fdf069ab",
    "listings.csv": "23924ab2e3c9a49bb946b38d50f31b4417f9d9b6ed58f4bcdb5ce9869f42a159",
    "sequence.csv": "ec97ea6e1eaf23bb1873566ad172c4baa0e5629d06b86d124f759003a2a6e74d",
    "sources.json": "63a556559464916eb0fe5ed97b3753538d126fa978b6ffe2adb7543382d4a221",
}
TERMS = tuple(f"{year}{season}" for year in range(1,5) for season in "FW")


@dataclass(frozen=True)
class Inputs:
    sources: dict
    listings: dict
    sequence: dict
    pairs: tuple[tuple[str, str], ...]


def _read(root):
    tables = {}
    for name, sha in SEAL.items():
        data = (root / name).read_bytes().replace(b"\r\n", b"\n")
        require(digest(data) == sha, f"Changed Ross fact table {name}")
        if name.endswith(".csv"):
            tables[name] = list(csv.DictReader(StringIO(data.decode("utf-8"))))
        else:
            tables[name] = json.loads(data)
    return tables


def _check_address(url):
    addr = urlsplit(url)
    require(addr.scheme == "https" and addr.netloc in {
        "ro.umich.edu", "michiganross.umich.edu", "rossweb.bus.umich.edu"
    } and not addr.query and not addr.fragment and ".." not in addr.path, "Unexpected Ross URL")


def load(root=ROOT):
    tables = _read(root)
    data = tables["sources.json"]
    urls = [*data["sources"].values(), *[r["url"] for r in data["direct_entry"]],
            *[r["url"] for r in tables["listings.csv"]]]
    require(len(set(urls)) == len(urls), "Duplicate reference")
    for url in urls + data["acquisition"]["direct_check_403"] + data["acquisition"]["unreadable_by_public_reader"]:
        _check_address(url)
    require(data["acquisition"]["own_source_byte_hashes"] is None, "Official pages were read as public renderings")
    school_rows = (BASE / "programs" / "umich.edu.jsonl").read_text("utf-8").splitlines()
    match = [r for r in map(json.loads,school_rows) if r["program_id"] == data["program_id"]]
    require(len(match) == 1 and match[0]["name"] == "Business" and
            match[0]["identity"] == "Ross School of Business" and match[0]["school_id"] == data["school_id"],
            "Programme identity differs from the admissions directory")
    original = BASE / "pathways" / "reach14" / "anchors.csv"
    with original.open(encoding="utf-8", newline="") as src:
        anchors = [(r["year"],r["term"],r["course"],r["period"]) for r in csv.DictReader(src)
                   if r["program_id"] == data["program_id"]]
    require(anchors == [("1","fall","BA 100","undated"), ("2","fall","BA 200","undated")],
            "Previous undated guide must retain its own scope")
    pairs = []
    for r in tables["crosswalk.csv"]:
        direct = r["direct_bcom_a"],r["direct_bcom_b"]
        require(direct == (r["preferred_bcom_a"],r["preferred_bcom_b"]), "First-year registration guides disagree")
        for bcom in direct:
            require(re.fullmatch(r"\d{3}",bcom) and re.fullmatch(r"[1-9]",r["acc_300"]), "Section formatting")
            pairs.append((r["acc_300"],bcom))
    require(len(pairs) == 18 and len({b for _,b in pairs}) == 18, "Repeated or omitted BCOM section")
    listings = {r["course"]:r for r in tables["listings.csv"]}
    sequence = {r["course"]:r for r in tables["sequence.csv"]}
    require(len(listings) == len(tables["listings.csv"]) == 19 and
            len(sequence) == len(tables["sequence.csv"]) == 14, "Duplicate or missing number")
    for r in listings.values():
        require(re.fullmatch(r"[A-Z]+ \d{3}",r["course"]), "Course number format")
        require(all(re.fullmatch(r"(F26|W27)(\([AB]\))?",x) for x in r["offered"].split()),
                "Unexpected term label")
    return Inputs(data,listings,sequence,tuple(pairs))
