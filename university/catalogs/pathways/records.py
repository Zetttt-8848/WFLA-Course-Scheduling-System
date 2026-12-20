"""Evidence for department crosswalks, curriculum citations and native year tables."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime
from pathlib import Path
import re
from urllib.parse import urldefrag, urlsplit

from ..model import BASE, digest, identifier, packed, read_json, read_rows, write_json, write_rows
from ..plans.collect import candidates
from ..plans.parse import text
from ..plans.records import shards
from ..verify import require
from .fetch import CACHE, fetch, file, load
from .native import (BU, CAL, DAR, SD, FIRST, CAL_EAS, CAL_ESE, CAL_INDEX, CAL_RENAME, DAR_ATTEST,
                     DAR_INDEX, DAR_NEURO, SD_INDEX, UNCERTAIN, cal_grids, dar_url, document,
                     index_links, observations, reconcile, sd_name)

RELEASE = BASE / "pathways/data"
INDEX = {CAL: CAL_INDEX, DAR: DAR_INDEX, SD: SD_INDEX, BU: None}
BDAAS = "https://catalog.ucsd.edu/curric/BDAAS.html"
CAL_DIVISION = {"eas": "Engineering & Applied Science", "hss": "Humanities and Social Sciences",
                "gps": "Geological & Planetary Sciences", "bbe": "Biology and Biological Engineering",
                "cce": "Chemistry and Chemical Engineering", "pma": "Physics, Mathematics and Astronomy"}
DAR_NAMES = {
    "classics-classical-studies-greek-latin": "Classics",
    "cognitive-science": "Cognitive Science Program",
    "comparative-literature": "Comparative Literature Program",
    "earth-and-planetary-sciences": "Earth an Planetary Sciences",
    "engineering-sciences": "Engineering Sciences—Thayer School of Engineering",
    "environmental-studies-program": "Environmental Studies",
    "french-and-italian-languages-and-literatures": "French and Italian",
    "quantitative-social-science": "Quantitative Social Science Program",
    "spanish-and-portuguese-languages-and-literatures": "Spanish and Portuguese",
    "womens-gender-and-sexualities-studies-program": "Women’s, Gender, and Sexuality Studies Program"
}
VERSION = "native-evidence-1"


def unit_names(school):
    return {u["unit_id"]: u["name"] for u in read_rows(BASE / "units.jsonl") if u["school_id"] == school}


def seal(folder):
    return {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n"))
            for p in sorted(folder.iterdir()) if p.name != "coverage.json"}


def write_shards(folder, key, rows):
    for i, chunk in enumerate(shards(rows), 1):
        write_rows(folder / f"{key}-{i:02d}.jsonl", chunk)


def read_pages(folder, key="pages"):
    return [r for p in sorted(folder.glob(key + "-*.jsonl")) for r in read_rows(p)]


def page_specs(school, programs, cache):
    if school == BU:
        return {urldefrag(p["url"])[0]: "degree" for p in programs}
    index = INDEX[school]
    children = index_links(school, document(load(cache, index)))
    urls = {index: "index"}
    if school == CAL:
        urls.update({p["url"]: "option" for p in programs})
        urls.update({FIRST: "first_year", CAL_EAS: "eas", CAL_ESE: "ese"})
        for slug in CAL_RENAME.values():
            source = index + "/" + slug
            require(source in children, "admissions link changed")
            urls[source] = "admissions"
    elif school == DAR:
        # Only the department headings related to degree-finder entries enter this release.
        for p in programs:
            source = dar_url(p["name"])
            require(source in children, "ORC heading missing")
            urls[source] = "department"
        urls[DAR_NEURO] = "degree"
    else:
        urls.update({u: "curriculum" for u in children})
        urls[BDAAS] = "curriculum_supplement"
    return urls


def collect(school, cache):
    if INDEX[school]:
        fetch([INDEX[school]], cache)
    fetch(page_specs(school, candidates(school), cache), cache)


def cal_scope(doc, role):
    if role == "eas":
        options = text(doc.xpath("//main//p")[0]).lower().split("minors:")[0]
        for label in ("computer science", "materials science", "mechanical engineering"):
            require(label in options, "EAS option list changed")
        return ["eas"]
    if role == "ese":
        require("Environmental Science and Engineering" in text(doc.xpath("//h1")[0]), "ESE title")
        return ["gps"]
    found = set()
    for link in doc.xpath("//a[@href]"):
        if "division" in text(link).lower():
            host = urlsplit(link.get("href")).hostname or ""
            code = host.removeprefix("www.").removesuffix(".caltech.edu")
            if code in CAL_DIVISION:
                found.add(code)
    return sorted(found)


def provenance(url, raw, path, old=None):
    return {"url": url, "sha256": digest(raw),
            "accessed": old["accessed"] if old else datetime.fromtimestamp(path.stat().st_mtime).date().isoformat()}


def parse(school, url, role, cache, old=None):
    path = file(cache, url)
    if old and old["status"] == "not_observed" or not path.is_file():
        return {"url": url, "role": role, "status": "not_observed", "sha256": None, "accessed": None}
    raw = load(cache, url)
    doc = document(raw)
    result = {**provenance(url, raw, path, old), "role": role, "status": "public_html"}
    if role == "index":
        result["index_links"] = len(index_links(school, doc))
        return result
    if role in {"eas", "ese", "admissions"}:
        result["division_hosts"] = cal_scope(doc, role)
        return result
    if school == CAL:
        require("2026-2027 Catalog" in text(doc), "review Caltech edition")
        result["edition"] = "2026–27"
        result["grids"] = cal_grids(doc, role == "first_year")
    elif school == DAR:
        require("Organization of Dartmouth College 2026-27" in text(doc), "review Dartmouth edition")
        result["edition"] = "2026–27"
        result["heading"] = text(doc.xpath('//div[@id="main"]//h1')[0])
    else:
        result["edition"] = None
    result["observations"] = observations(doc, school)
    return result


def normalized(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def crosswalk(school, programs, pages):
    units = unit_names(school)
    lookup = {normalized(name): uid for uid, name in units.items()}
    result = []
    for p in programs:
        rec = {"program_id": p["program_id"], "catalog_unit_ids": p["unit_ids"], "evidence": [],
               "new_units": [], "scope": "program"}
        if school == CAL:
            rec["evidence"] = [p["url"]]
            if slug := CAL_RENAME.get(p["code"]):
                references = [CAL_INDEX + "/" + slug]
                if p["code"] in {"APh", "ACM", "CS", "EE", "EAS", "MS", "ME"}:
                    references.append(CAL_EAS)
                if p["code"] == "ESE":
                    references.append(CAL_ESE)
                for u in references:
                    for group in pages[u].get("division_hosts", []):
                        rec["new_units"].append({"id": lookup[normalized(CAL_DIVISION[group])],
                                                 "via": u, "basis": pages[u]["role"]})
        elif school == DAR:
            u = dar_url(p["name"])
            rec["evidence"] = [u] + ([DAR_NEURO] if p["name"] == "Neuroscience" else [])
            rec["scope"] = "department_review" if p["name"] in UNCERTAIN else "department"
            heading = pages[u].get("heading")
            if heading:
                key = DAR_NAMES.get(u.rsplit("/", 1)[1], heading.removesuffix(" - Undergraduate"))
                uid = lookup.get(normalized(key))
                if uid:
                    rec["new_units"].append({"id": uid, "via": u, "basis": "orc_heading"})
                else:
                    rec["new_units"].append({"id": identifier(school, "orc-unit", u),
                                             "via": u, "basis": "orc_only", "name": heading})
        elif school == SD:
            u = sd_name(p, units)
            rec["scope"] = "curriculum_context" if u else "unmatched"
            rec["evidence"] = [u] if u else []
        else:
            rec["evidence"] = [urldefrag(p["url"])[0]]
        require(set(rec["evidence"]) <= pages.keys(), "unavailable crosswalk link")
        result.append(rec)
    return result


def describe(school, rows, links, files):
    observations = [r for p in rows for r in p.get("observations", [])]
    grids = [g for p in rows for g in p.get("grids", [])]
    stages = [b for g in grids for b in g["stages"]]
    code_cells = [r for b in stages for r in b["rows"] if r[1]]
    refs = {p["url"]: p for p in rows}
    def observed(link, predicate):
        return any(predicate(refs[url]) for url in link["evidence"])
    return {
        "school_id": school, "schema": VERSION, "entry_cohort": None, "term": None,
        "method": "public_html", "fields": {
            CAL: "table / tr, .js-sidebar-content p and li, admissions links, EAS and GPS pages",
            DAR: "#main, h1, p and li, a.sc-courselink", SD: "#main-content p and li",
            BU: ".content-panel p and li"}[school],
        "institution_catalog_reference": DAR_ATTEST if school == DAR else INDEX[school],
        "page_roles": dict(Counter(r["role"] for r in rows)),
        "page_targets": len(rows), "pages_observed": sum(r["status"] == "public_html" for r in rows),
        "directory_entries": len(links), "scopes": dict(Counter(r["scope"] for r in links)),
        "linked_to_observed_page": sum(observed(r, lambda p: p["status"] == "public_html") for r in links),
        "linked_to_page_with_tokens": sum(observed(r, lambda p: any(x[2] for x in p.get("observations", []))) for r in links),
        "existing_unit_links_by_entry": sum(bool(r["catalog_unit_ids"]) for r in links),
        "entries_with_unit_context": sum(bool(r["catalog_unit_ids"] or r["new_units"]) for r in links),
        "unresolved_unit_context": sum(r["scope"] == "department_review" for r in links),
        "context_nodes": len(observations), "course_mentions": sum(len(r[2]) for r in observations),
        "tables": len(grids), "program_specific_tables": sum(len(p.get("grids", [])) for p in rows
                                                             if p["role"] != "first_year"),
        "entries_with_tables": sum(observed(r, lambda p: bool(p.get("grids"))) for r in links),
        "course_rows": len(code_cells), "table_courses": sum(len(r[1]) for r in code_cells),
        "period_checks": dict(Counter(status for b in stages for status in b["checks"])), "files": files,
    }


def build(school, cache, out, replay):
    require(not out.exists() or not any(out.iterdir()), "choose an empty destination")
    out.mkdir(exist_ok=True, parents=True)
    prior = {r["url"]: r for r in read_pages(RELEASE / school)} if replay else {}
    programs = candidates(school)
    items = page_specs(school, programs, cache)
    rows = [parse(school, u, role, cache, prior.get(u)) for u, role in sorted(items.items())]
    links = crosswalk(school, programs, {p["url"]: p for p in rows})
    write_shards(out, "pages", rows)
    write_rows(out / "links.jsonl", links)
    result = describe(school, rows, links, seal(out))
    write_json(out / "coverage.json", result)
    if replay:
        require(result == read_json(RELEASE / school / "coverage.json"), "changed upstream or extraction")


def verify(school, folder):
    expected = read_json(folder / "coverage.json")
    require(seal(folder) == expected["files"], "file fingerprint mismatch")
    links = read_rows(folder / "links.jsonl")
    rows = read_pages(folder)
    require([r["url"] for r in rows] == sorted({r["url"] for r in rows}), "missing or repeated sources")
    for r in rows:
        if r["status"] == "not_observed":
            require(r["sha256"] is None and r["accessed"] is None and "observations" not in r, "unobserved source")
            continue
        date.fromisoformat(r["accessed"])
        require(re.fullmatch("[a-f0-9]{64}", r["sha256"]), "invalid digest")
        require(urlsplit(r["url"]).hostname == "dartmouth.smartcatalogiq.com" if school == DAR
                else urlsplit(r["url"]).hostname.endswith("." + school), "unknown catalog host")
        for t in r.get("grids", []):
            require(t["term_columns"] == ["1st", "2nd", "3rd"], "term labels")
            for b in t["stages"]:
                require(b["checks"] == reconcile(b["rows"]), "subtotal reconciliation")
                require(all(len(v[-1]) == 3 for v in b["rows"]), "term count")
        for b, n, codes, flags, qty, grade, gpa, words, amounts in r.get("observations", []):
            require(b > 0 and n > 0 and all(2 < len(c) < 80 and "@" not in c for c in codes), "invalid node")
    require(links == crosswalk(school, candidates(school), {p["url"]: p for p in rows}), "program join drift")
    require(describe(school, rows, links, seal(folder)) == expected, "bad coverage")
    return {k: v for k, v in expected.items() if isinstance(v, int) or k in {"school_id", "period_checks"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--school", choices=sorted(INDEX), action="append")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    if args.replay and not args.out:
        parser.error("--replay requires --out")
    for school in sorted(set(args.school or [s for s in INDEX if (RELEASE / s / "coverage.json").exists()])):
        if args.fetch:
            collect(school, args.cache)
        if args.out:
            build(school, args.cache, args.out / school, args.replay)
        print(packed(verify(school, (args.out or RELEASE) / school)))


if __name__ == "__main__":
    main()
