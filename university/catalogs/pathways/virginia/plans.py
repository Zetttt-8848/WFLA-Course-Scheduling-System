"""Preserve four different time bases. Never map an ordinal semester to an inferred year."""
from __future__ import annotations

import re

from ...plans.parse import text
from ...verify import require
from . import charts, chem
from .locators import URLS
from .profiles import labels

SEASONS = ("fall", "spring")


def physics(table, check):
    terms = []
    for line, tr in enumerate(table.xpath(".//tr"), 1):
        c = [text(td) for td in tr]
        require(len(c) == 6, "physics grid width")
        if line == 1:
            require(c == ["Year", "Fall", "", "", "Spring", ""], "physics column order")
            continue
        if c[0]:
            terms.extend({"year": int(c[0]), "season": s, "items": []} for s in SEASONS)
        for j, col in enumerate((1, 4)):
            if not c[col]:
                continue
            code, value = re.fullmatch(r"([A-Z]+ \d(?:\d{3}|xxx))\s*\[(\d+)]", c[col]).groups()
            clash = check and code in {"PHYS 3180", "PHYS 3630"}
            terms[-2+j]["items"].append({
                "line": line, "labels": [] if "xxx" in code else [code], "credits": int(value),
                "relation": "phys_3000" if "xxx" in code else "optional" if code in
                            {"PHYS 1930", "PHYS 1660"} else "example", "check_code_vs_title": clash})
    return terms


def ds(get):
    require("second through fourth year at UVA" in text(get("p26a")), "BSDS year alignment")
    terms = []
    for j, h in enumerate(get("p26b").xpath(".//h4")):
        season = text(h).lower()
        require(season == SEASONS[j % 2], "DS sequence")
        items = []
        for i, li in enumerate(h.getnext().xpath("./li"), 1):
            raw = li.text.strip()  # Nested catalogue prose may mention other courses.
            codes = labels(raw)
            item = {"line": i, "labels": codes}
            if codes:
                item["relation"] = "one_of" if len(codes) > 1 else "sequence"
            elif "DS Advanced Elective" in raw:
                item.update(relation="core_or_advanced", advanced_range=[4000, 5999])
            else:
                require("2nd Concentration Course (Optional)" in raw, "DS flex slot")
                item["relation"] = "optional_second_concentration"
            items.append(item)
        terms.append({"year": 2+j//2, "major_year": 1+j//2, "season": season, "items": items})
    return terms


def french(body):
    raw = text(body).split("Pathways Through the Major")[-1].split("For a handy infographic")[0]
    lines = re.split(r"Starting in (\d{4}) \(([^)]+)\) ", raw)
    require(len(lines) == 19, "French scenario count")
    for j in range(1, len(lines), 3):
        start, kind, s = lines[j:j+3]
        terms = []
        slots = re.split(r"(Semester [1-8]|Summer Abroad in Lyon or J-Term/summer sessions) ", s)
        for k in range(1, len(slots), 2):
            ordinal = int(slots[k][-1]) if slots[k].startswith("Semester ") else None
            items = []
            segment = slots[k+1].split("*requires")[0].strip()
            pattern = re.compile(r"((?:FREN )[^()]+) \((3 credits|pre-major)\)")
            for i, m in enumerate(pattern.finditer(segment), 1):
                options = labels(m[1])
                levels = [int(n)*1000 for n in re.findall(r"([34])xxx", m[1])]
                items.append({"line": i, "labels": options, "level_options": levels,
                              "credits": 3 if m[2] == "3 credits" else None,
                              "relation": "pre_major" if m[2] == "pre-major" else "one_of" if
                              len(options) > 1 else "level" if levels else "example"})
            require(items and not pattern.sub("", segment).strip(), "unassigned French row")
            terms.append({"year": None, "season": None, "ordinal": ordinal,
                          "summer_or_j_term": ordinal is None, "items": items})
        yield "FREN " + start, kind != "no study abroad", terms


def bis(body):
    raw = next(text(el) for el in body.xpath(".//dl") if "Sample Plan Details" in text(el))
    require(re.findall(r"Term (\d+):", raw) == [str(i) for i in range(1, 11)], "BIS terms")
    rows = [("seminar", "concentration"), ("seminar_3000", "concentration"),
            ("social_science_inquiry", "elective"), ("humanities_inquiry", "concentration"),
            *[("concentration", "elective")] * 3, ("elective", "elective"),
            ("capstone_1", "elective"), ("capstone_2", "elective")]
    return [{"year": None, "season": None, "ordinal": i,
             "items": [{"line": n, "labels": [], "relation": name} for n, name in enumerate(row, 1)]}
            for i, row in enumerate(rows, 1)]


def astronomy(body):
    s = text(body)
    require("Third year: ASTR 3130 and any two other" in s and "Fourth year: any three other" in s,
            "Astronomy BA upper sequence")
    return [{"year": 3, "season": None,
             "items": [{"line": 1, "labels": ["ASTR 3130"], "relation": "example"},
                       {"line": 2, "labels": [], "relation": "astr_3000_to_5000", "count": 2,
                        "recommended": ["ASTR 4993"]}]},
            {"year": 4, "season": None,
             "items": [{"line": 1, "labels": [], "relation": "astr_3000_to_5000", "count": 3}]}]


def build(get, owners):
    def plan(ref, track, basis, terms, number=1, **fields):
        p = owners[ref]
        years = {t["year"] for t in terms}
        return {"id": f"uva:{ref}:{number}", "ref": ref, "url": URLS[ref], "track": track, "basis": basis,
                "scope": "ordinal" if years == {None} else "full" if len(years) == 4 else "partial",
                **{k: p[k] for k in ("program_id", "unit_ids", "name", "school_id")}, **fields, "terms": terms}

    yield plan("p09a", "BA", "annual", astronomy(get("p09a")))
    yield plan("p11b", "BS", "semester", charts.semester_rows(charts.NEURO), page=1)
    yield plan("p13c", "BA", "semester", charts.semester_rows(charts.BIO), page=1,
               declaration_from="2026-08-01", catalog="2026-27")
    for ref, track in chem.TRACKS.items():
        yield plan(ref, track, "annual", chem.annual(get(ref)))
    yield plan("p26b", "BSDS", "semester", ds(get), associated=["p26a", "p26c"])
    for j, (entry, short, rows) in enumerate(french(get("p40a")), 1):
        yield plan("p40a", entry, "ordinal_semester", rows, j, extra_session=short, scenario=j)
    yield plan("p47a", "BIS", "ordinal_term", bis(get("p47a")), average_years=[3, 4], maximum_years=7)
    for ref in ("p66a", "p66b"):
        for j, table in enumerate(get(ref).xpath(".//table"), 1):
            caption = "BA" if ref == "p66a" else text(table.xpath("./caption")[0])
            check = caption.startswith("Applied Physics")
            yield plan(ref, caption, "semester", physics(table, check), j, table=j, review_title=check)
