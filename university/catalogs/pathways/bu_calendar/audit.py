"""Reconcile the published credit vectors and audit the scope without the extraction parser."""
from __future__ import annotations

from collections import Counter, defaultdict
import csv
from decimal import Decimal
import re

from ...model import digest
from ...verify import require
from . import source

REFERENCE_SHA = "2f21e54255d3e132963d782c0c1ebf2bbf9f8864894ef5a63728273e5dc124f1"


def reference():
    raw = (source.ROOT / "credit_reference.csv").read_bytes().replace(b"\r\n",b"\n")
    require(digest(raw) == REFERENCE_SHA, "Credit vector reference changed")
    rows = list(csv.DictReader(raw.decode().splitlines()))
    result = {}
    for r in rows:
        key = (r["path"],r["track"])
        terms = tuple(Decimal(r[f"y{year}{letter}"]) for year in range(1,5) for letter in "ab")
        require(key not in result, "Duplicate credit reference")
        result[key] = (int(r["published_units"]),terms)
    require(len(result) == 25,"Incomplete degree references")
    return result


def credits(facts):
    """Re-add each line as integer half units, then compare all three sources of totals."""
    vectors = reference()
    actual = defaultdict(Counter)
    headers = {}
    urls = {}
    seen = set()
    for page in facts:
        for row in page["rows"]:
            key = (page["path"],row["track"])
            term = row["term"]
            marker = key + (row["locator"],term)
            require(marker not in seen,"Duplicated source position")
            seen.add(marker)
            if key not in vectors:
                require(row["printed_total"] is None,"Unregistered total")
                continue
            require(term in ("one","two") and 1 <= row["year"] <= 4,"Unexpected ordinal")
            slot = 2 * (row["year"] - 1) + (term == "two")
            urls[key] = page["canonical"]
            if row["printed_total"] is not None:
                require((key,slot) not in headers and row["units"] is None,"Duplicate heading or data")
                headers[key,slot] = Decimal(str(row["printed_total"]))
            else:
                require(row["units"] is not None and row["units"] >= 0,"Missing semester quantity")
                halves = Decimal(str(row["units"])) * 2
                require(halves == int(halves),"Unexpected unit fraction")
                actual[key][slot] += int(halves)
    require(len(headers) == 200 and set(actual) == set(vectors),"Missing printed semesters")
    for key,(expected,terms) in vectors.items():
        require(set(actual[key]) == set(range(8)), "Missing semester lines")
        for slot,t in enumerate(terms):
            require(headers.get((key,slot)) == t and actual[key][slot] == t*2,
                    f"Credit mismatch in {key} position {slot+1}")
        total = sum(terms)
        yield dict(path=key[0],track=key[1],year_1=sum(terms[:2]),year_2=sum(terms[2:4]),
                   year_3=sum(terms[4:6]),year_4=sum(terms[6:]),sum_of_positions=total,
                   published_units=expected,unaccounted_units=expected-total,
                   disposition="reconcile_with_advisor" if total != expected else "arithmetic_match",
                   approved_student_load=None,source_url=urls[key])


def inspect(facts,programs,terms):
    degree_rows = list(credits(facts))
    disagreements = {(r["track"],r["unaccounted_units"]) for r in degree_rows if r["unaccounted_units"]}
    require(disagreements == {("global_music",1)}, "Unexpected program-unit difference")
    require(len(programs) == len({r["program_id"] for r in programs}) == 202,"Program coverage")
    urls = Counter(item["canonical"] for item in facts)
    require(len(urls) == 192 and sorted(k for k,v in urls.items() if v>1) ==
            [source.BASE_URL + "cas/programs/classical-studies/ba-ancient-greek-latin/",
             source.BASE_URL + "grs/programs/biostatistics/ba-ms-math-biostatistics/"],"Check canonical redirects")
    require(sum(bool(p["entry_notice"]) for p in programs) == 19,"Entry status changed")
    for page in facts:
        require(re.fullmatch(re.escape(source.BASE_URL)+r"[a-z0-9/-]+/",page["canonical"]),"Unexpected public link")
        if page["scope"] != "bachelor":
            require(not page["course_tokens"], "Mixed or unresolved text counted")
        for row in page["rows"]:
            require(row["term"] in (None,"one","two","fall","spring"),"Unsupported semester label")
            require(all(100 <= int(code[-3:]) < 600 for code in row["codes"]), "Non-major level captured")
            if page["path"].endswith("bs-dpt"):
                require(row["year"] <= 3,"Professional DPT material admitted")
        require(not page["rows"] or page["scope"] in {"bachelor","undergraduate_stage_only"},
                "Non-degree evidence in annual placements")
    items = [r for p in facts for r in p["rows"] if r["printed_total"] is None]
    require(len(items) == sum(t["lines"] for t in terms) == 1381,"Incomplete position evidence")
    require(all(not(t["position"] and t["printed_season"]) for t in terms), "Inferred season")
    flags = Counter(flag for r in items for flag in r["flags"])
    audit = dict(degree_credit_comparisons=len(degree_rows),degree_credits_need_review=len(disagreements),
                 position_groups=len(terms),ordinal_semesters=sum(bool(t["position"]) for t in terms),
                 literal_seasons=sum(bool(t["printed_season"]) for t in terms),
                 year_only_groups=sum(not t["position"] and not t["printed_season"] for t in terms),
                 groups_without_full_codes=sum(not t["lines_with_code"] for t in terms),
                 lines=len(items),lines_with_explicit_zero_units=sum(r["units"] == 0 for r in items),
                 lines_with_unassigned_units=sum(r["units"] is None for r in items),
                 overlapping_line_flags=dict(flags),
                 all_four_years_with_explicit_season_code=sum(
                     p["explicit_season_years_with_code"]=="1 2 3 4" for p in programs))
    return degree_rows,audit


def reread(cache):
    """Compare the reference directly to HTML using Python's parser and separate selectors."""
    from bs4 import BeautifulSoup
    vectors = defaultdict(list)
    for (path,_),(degree,amounts) in reference().items():
        vectors[path].append((degree,amounts))
    pages,_ = source.directory()
    checked = 0
    for item in pages:
        path = source.key(item["url"])
        if path not in vectors:
            continue
        doc = BeautifulSoup(source.snapshot(cache,item),"html.parser")
        panel = doc.find(class_="content-panel")
        text = " ".join(panel.stripped_strings).replace("\xa0"," ")
        if path.startswith("eng/"):
            headings = re.findall(r"(?:First|Second) Term\s*\((\d+) units\)",text)
            encountered = [tuple(Decimal(s) for s in headings)]
        else:
            encountered = []
            for table in panel.select("table"):
                found = []
                for tr in table.select("tr"):
                    cells = [td.get_text(strip=True) for td in tr.select("th, td")]
                    if cells and cells[0].casefold() == "total units":
                        found.extend(Decimal(s) for s in cells[1:])
                encountered.append(tuple(found))
        require(encountered == [vec for _,vec in vectors[path]],f"Recheck semester headings {path}")
        for degree,vec in vectors[path]:
            require(re.search(rf"\b{degree}\s+units\b|Program total\s+{degree}\b",text,re.I),
                    f"Recheck degree minimum {path}")
            checked += len(vec)
    require(checked == 200, "Not all semester totals checked")
