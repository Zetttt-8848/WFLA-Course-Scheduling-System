"""MIT CDS I3 series and a new independent online check of the existing Registrar snapshot."""
from __future__ import annotations

from hashlib import sha256
import json

from ... import mit
from ..common import check, digest, get, source_record
from ..common import read as archived
from .audit import cli, progress, read
from .class_size import BANDS, SCOPE, TYPES, controls

FILE = "mit_classes.json"
YEARS = [str(y) for y in range(2021, 2026)]
URLS = {y: f"https://ir.mit.edu/projects/{y}-{int(y) - 1999}-common-data-set/" for y in YEARS}
META = {"school_id": "mit.edu", "section": "I3", "definition": SCOPE, "terms": YEARS,
        "other_check": "mit_enrollment.json Fall 2026, Registrar first tables, no duplicate records"}


def extract(raw, year):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    title = soup.title.get_text(strip=True)
    text = " ".join(soup.get_text(" ").split()).lower()
    check(title.startswith(f"{year}-{int(year) - 1999} Common Data Set") and
          "at least one degree-seeking undergraduate student" in text and
          "each class section should be counted only once" in text and
          "cross-listings" in text and "fall " + year in text, year)
    data, positions = {}, {}
    for pos, table in enumerate(soup.select("table"), 1):
        rows = [[" ".join(cell.get_text(" ").split()) for cell in tr.select("th,td")]
                for tr in table.select("tr")]
        if len(rows) != 2 or rows[0][-8:] != BANDS:
            continue
        key = rows[1][0].removeprefix("CLASS ").lower()
        check(key in TYPES and key not in data and len(rows[1]) == 9, year)
        data[key] = [int(v.replace(",", "")) for v in rows[1][1:]]
        positions[key] = pos
    controls(data)
    return {"tables": positions, "values": data}


def prior():
    records = archived("../mit_enrollment.json")
    mit.validate(records)
    item, = [r for r in records if r["school_id"] == "mit.edu" and r["term"] == "Fall 2026"]
    return item


def registrar_match(raw, kind, old):
    rows = mit.parse_html(raw, 2026)
    fingerprint = sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    check(fingerprint == old["sources"][kind]["table_sha256"], kind)
    observed = mit.totals_only(rows) if kind == "check" else mit.primary_or_secondary(rows, kind)
    check(observed == old[kind], kind)
    return fingerprint


def collect():
    sources, facts = {}, {}
    for year, url in URLS.items():
        raw = get(url)
        facts[year] = extract(raw, year)
        sources[year] = source_record(url, raw, facts[year])
    old = prior()
    for key in mit.PATHS:
        url = mit.url(2026, key)
        raw = get(url)
        fingerprint = registrar_match(raw, key, old)
        sources[key] = source_record(url, raw, old[key])
        sources[key]["table_sha256"] = fingerprint
    data = {**META, "sources": sources, "facts": facts,
            "controls": {y: controls(facts[y]["values"]) for y in YEARS}}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "MIT class metadata")
    check(set(data["facts"]) == set(data["controls"]) == set(YEARS) and
          set(data["sources"]) == set(YEARS).union(mit.PATHS), "MIT sources")
    old = prior()
    for key in mit.PATHS:
        ref = old["sources"][key]
        src = data["sources"][key]
        check(src["url"] == ref["url"] == mit.url(2026, key)
              and src["table_sha256"] == ref["table_sha256"]
              and src["selected_sha256"] == digest(old[key]), key)
    out = []
    for year, url in URLS.items():
        src, facts = data["sources"][year], data["facts"][year]
        check(src["url"] == url and src["selected_sha256"] == digest(facts), year)
        checks = controls(facts["values"])
        check(checks == data["controls"][year] and all(x["complete_bands_and_total"] for x in checks.values()),
              "MIT complete I3")
        out.append({"term": year + "-fall", "class_sections": checks["sections"]["reported_total"],
                    "class_subsections": checks["subsections"]["reported_total"],
                    "size_bands": 7, "subject_identifiers": False})
    return out


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "mit_cds_i3_enrolled_section_size", FILE,
                        "class_size_intervals_no_subject_enrollment_or_offered_capacity")


if __name__ == "__main__":
    cli(FILE, validate, collect)
