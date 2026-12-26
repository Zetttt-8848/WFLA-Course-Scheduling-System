"""Harvard SEAS declarations and ABET S.B. stocks. No synthetic intersections."""
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "harvard_seas.json"
URLS = {
    "2029": "https://seas.harvard.edu/index.php/news/convocation-welcomes-four-new-energy-climate-and-environment-concentrators",
    "2028": "https://seas.harvard.edu/news/community-engineers",
    "2027": "https://seas.harvard.edu/news/place-everyone",
    "2026": "https://seas.harvard.edu/news/stem-leaders-future",
    "Engineering Sciences": "https://seas.harvard.edu/about-us/school-overview/accreditation-abet/engineering-sciences-sb",
    "Mechanical Engineering": "https://seas.harvard.edu/materials-science-mechanical-engineering/undergraduate-programs/concentration-information/abet",
    "Electrical Engineering": "https://seas.harvard.edu/electrical-engineering/undergraduate-programs/concentration-information/abet-information",
}
YEARS = ["2025-26", "2024-25", "2023-24", "2022-23", "2021-22", "2020-21"]


def _num(text, expr):
    m = re.search(expr, text, re.I)
    check(m is not None, expr)
    return int(m[1])


def _entry(year, page, text):
    published = page.select_one("time[datetime]")["datetime"][:10]
    check("class of " + year in text.lower() and "convocation" in text.lower(), "Class reference")
    math = cs = eng = me = climate = None
    year_label = None
    if year == "2029":
        total = _num(text, r"(\d+) sophomores who declared")
        year_label = 2
        math = _num(text, r"Applied math is the most popular .{1,78} with (\d+) students")
        cs = _num(text, r"computer science with (\d+) \(")
        eng = _num(text, r"four engineering concentrations.{1,70}drew in (\d+) students")
        me = _num(text, r"mechanical engineering .{1,60} with (\d+) declared")
        check("four new energy, climate and environment concentrators" in text.lower(), "New concentration title")
        climate = 4
    elif year == "2028":
        total = _num(text, r"(\d+) second-year concentrators")
        year_label = 2
        math = _num(text, r"included (\d+) applied math concentrators")
        cs = _num(text, r"(\d+) computer science concentrators")
        eng = _num(text, r"(\d+) engineering concentrators")
    elif year == "2027":
        total = _num(text, r"(\d+) recently declared students")
        math = _num(text, r"(\d+) in applied math")
        cs = _num(text, r"(\d+) in computer science")
        eng = _num(text, r"(\d+) across the engineering disciplines")
        if "second-year" in text.lower() or "sophomore" in text.lower():
            year_label = 2 if re.search(r"407 (?:sophomores|second-year)", text, re.I) else None
    else:
        total = _num(text, r"(\d+)-student class of 2026")
        check("second-year students" in text, "Year context")
        year_label = 2
    return {"published": published, "class_of": int(year), "class_year": year_label,
            "declared": total, "applied_math": math, "computer_science": cs, "engineering": eng,
            "engineering_includes_mechanical": me, "energy_climate_environment_headline": climate,
            "semester_census": None, "individual_requests": None}


def _stock(program, text):
    check(program + " Bachelor of Science program graduated" in text, "BS degree scope")
    start = text.index("enrolled concentrators (sophomores through seniors)")
    fields = re.findall(r"(\d+) in (?:academic year )?(\d{3,4}-\d{2})", text[start:start+219])
    check(len(fields) == 6, "Review ABET reporting periods")
    return {"program": program, "degree": "Bachelor of Science", "class_years_combined": [2, 3, 4],
            "published_labels_and_counts": [[year, int(value)] for value, year in fields],
            "individual_year_counts": None, "semester_census": None}


def collect():
    import time
    from bs4 import BeautifulSoup

    facts, sources = {}, {}
    for k, url in URLS.items():
        if facts:
            time.sleep(2)
        raw = get(url)
        html = BeautifulSoup(raw, "html.parser")
        page = html.find("main") or html.body
        text = " ".join(page.get_text(" ").split())
        selected = _entry(k, page, text) if k.isnumeric() else _stock(k, text)
        facts[k] = selected
        sources[k] = source_record(url, raw, selected)
    return {"school_id": "harvard.edu", "facts": facts, "sources": sources}


def validate(d):
    facts = d["facts"]
    check(d["school_id"] == "harvard.edu" and set(d["sources"]) == set(facts) == set(URLS), "Scope")
    for k, url in URLS.items():
        source = d["sources"][k]
        check(source["url"] == url and source["selected_sha256"] == digest(facts[k]), k)
    rows = []
    for y, n, split, yr in [("2029", 421, [137, 131, 147], 2), ("2028", 404, [145, 128, 131], 2),
                             ("2027", 407, [118, 177, 112], None), ("2026", 427, [None]*3, 2)]:
        item = facts[y]
        check(item["class_of"] == int(y) and item["declared"] == n and item["semester_census"] is None
              and item["class_year"] == yr and item["individual_requests"] is None, "Declarations only")
        check([item[k] for k in ("applied_math", "computer_science", "engineering")] == split,
              "Use published amounts only, not rounded percentages")
        check(item["engineering_includes_mechanical"] == (52 if y == "2029" else None)
              and item["energy_climate_environment_headline"] == (4 if y == "2029" else None), "Nested subset")
        delta = None if None in split else n - sum(split)
        rows.append({"term": "Class of " + y, "declarations": n, "three_group_difference": delta,
                     "explicit_class_year": yr, "published": item["published"]})
    for name in ("Engineering Sciences", "Mechanical Engineering", "Electrical Engineering"):
        entry = facts[name]
        check(entry["degree"] == "Bachelor of Science" and entry["program"] == name
              and entry["class_years_combined"] == [2, 3, 4] and entry["individual_year_counts"] is None
              and entry["semester_census"] is None, "Scope of SB table")
        cells = entry["published_labels_and_counts"]
        expected = YEARS.copy()
        if name == "Electrical Engineering":
            expected[3] = "202-23"
        check([label for label, _ in cells] == expected and all(type(n) is int and n > 0 for _, n in cells),
              "Do not repair ambiguous date")
        rows.append({"term": "S.B. " + name, "published_counts": len(cells),
                     "unambiguous_years": sum(y in YEARS for y, _ in cells),
                     "ay_2025_26_sophomore_through_senior": cells[0][1]})
    return rows


def declaration_rows():
    d = read(FILE)
    validate(d)
    for key, entry in d["facts"].items():
        if key.isnumeric():
            yield {"school_id": d["school_id"], **entry, "url": URLS[key]}


def enrollment_rows():
    d = read(FILE)
    validate(d)
    for key, entry in d["facts"].items():
        if not key.isnumeric():
            for label, value in entry["published_labels_and_counts"]:
                yield {"school_id": d["school_id"], "degree": entry["degree"], "program": key,
                       "source_label": label, "academic_year": label if label in YEARS else None,
                       "class_years_combined": [2, 3, 4], "count": value,
                       "usable_count": value if label in YEARS else None, "requests": None, "url": URLS[key]}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "harvard_seas_declarations_and_sb_enrollment", FILE,
                        "different_cohort_and_degree_denominators_one_ambiguous_year_no_actual_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
