"""USC fall entrants, engineering enrollment and the historical Chemical Engineering credit standing table."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "usc.json"
URL = {
    "first": "https://admission.usc.edu/wp-content/uploads/first-year-student-profile.pdf",
    "transfer": "https://admission.usc.edu/wp-content/uploads/transfer-student-profile.pdf",
    "viterbi": "https://viterbischool.usc.edu/viterbi-at-a-glance/",
    "cs": "https://www.cs.usc.edu/academic-programs/undergrad/",
    "ame": "https://ame.usc.edu/academics/",
    "astro": "https://astronautics.usc.edu/academics/bachelor-science-programs/",
    "bme": "https://bme.usc.edu/academics/undergraduate-programs/",
    "ece": "https://minghsiehece.usc.edu/academics/bs/program-details-abet/",
    "ise": "https://ise.usc.edu/academics/undergrad/",
    "cee": "https://cee.usc.edu/academics/undergraduate-programs/program-accreditation/",
    "chem": "https://chems.usc.edu/academics/undergraduate-programs/",
    "chem_table": "https://chems.usc.edu/wp-content/uploads/2024/11/Artboard-12021.png"
}
CHEM_SHA = "174d948410a407cdac1658e31c4106dec4684b9b12e8b78d396e703210b47a0b"
# Read twice against the published image. Fiscal-year graduates and graduate headcounts excluded.
CHEM = {
    "AY2020-21": {"FT": [22, 22, 33, 59, 136], "PT": [0, 0, 0, 1, 1]},
    "AY2019-20": {"FT": [27, 24, 33, 62, 146], "PT": [0, 0, 0, 6, 6]},
    "AY2018-19": {"FT": [41, 21, 46, 65, 173], "PT": [1, 0, 0, 5, 6]},
}
CS = ["CSCI", "CECS", "CSBA", "CSGA"]
PROGRAMS = {
    "cs": ("Fall 2024", "B.S. program enrollment", CS),
    "ame": ("AY2025-26", "all continuing undergraduates", ["Aerospace Engineering", "Mechanical Engineering"]),
    "astro": ("Fall 2025", "all continuing undergraduates", ["Astronautical Engineering"]),
    "bme": ("Spring 2025", "program enrollment", ["Biomedical Engineering"]),
    "cee": ("AY2020-21", "all continuing undergraduates", ["Civil Engineering", "Environmental Engineering"]),
    "ece": ("AY 2023", "ECE total", ["ECE"]),
    "ise": ("undated", "total program enrollment", ["Industrial and Systems Engineering"]),
}
PREFIXES = {
    "Dornsife": "Dornsife College",
    "Marshall + Leventhal": "Marshall Sch.",
    "Arts": "Schools of Visual",
    "Viterbi": "Viterbi School",
    "Annenberg": "Annenberg School",
    "Iovine-Young": "Iovine-Young Academy",
    "Gould": "Gould School",
    "Mann": "Mann School",
    "Price": "Price School",
    "Undeclared": "Academic Explorer/Undeclared",
    "Keck": "Keck School",
    "OT": "Occupational Therapy Program",
    "Davis": "Davis School",
    "Dworak-Peck": "Dworak-Peck School",
}
META = {
    "school_id": "usc.edu",
    "entry": {
        "term": "Fall 2026", "first": "Academic Program Distribution", "transfer": "Academic Unit Distribution",
        "unit": "integer percent or <1% as printed, denominator is the published incoming profile",
        "arts_in_both": ["Architecture", "Cinematic Arts", "Dramatic Arts", "Roski", "Thornton"],
        "arts_additionally_listed_in_first_only": ["Kaufman"],
        "transfer_missing": ["OT"], "first_campuses": ["Los Angeles", "Washington DC"],
    },
    "engineering": {k: {"term": t, "scope": s, "programs": keys} for k, (t, s, keys) in PROGRAMS.items()},
    "chem_columns": ["1st", "2nd", "3rd", "4th", "Total Undergrad"],
    "chem_scope": "Chemical Engineering program page, enrollment standing by units completed, FT/PT",
    "chem_method": "visual transcription of fixed official image, exact hash and row-total checks",
    "not_observed": ["Fall 2026 school x program x standing", "course co-enrollment", "term units distribution",
                     "term-specific load by program", "entry unit by campus"],
}


def entrant(raw, key):
    import pymupdf
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        values = [" ".join(line.split()) for line in doc[0].get_text().splitlines() if line.strip()]
    txt = " ".join(values)
    if key == "first":
        check("2026 entering first-year class" in txt and "Class of 2030" in txt, key)
        n, la, dc = re.search(r"New first-year students ([\d,]+) Enrolled at Los Angeles campus ([\d,]+)"
                              r" Enrolled at Washington, D\.C\. campus ([\d,]+)", txt).groups()
        data = {"new": int(n.replace(",", "")), "campuses": [int(la.replace(",", "")), int(dc)]}
    else:
        n = re.search(r"Fall 2026 Entering Transfer Class New undergraduate transfer students ([\d,]+)", txt)[1]
        data = {"new": int(n.replace(",", "")), "campuses": None}
    body = txt.split(META["entry"][key] + " ", 1)[1].split(
        " Students’ Declared" if key == "first" else " Cost and Financial Aid", 1)[0]
    check(all(v in body for v in META["entry"]["arts_in_both"]) and ("Kaufman" in body) == (key == "first"),
          "Arts scope")
    labels = re.sub(r"\(Architecture,.*?School of Music\)", "", body).strip()
    cells = {}
    for title, pct in re.findall(r"(.*?) (<1%|\d+%)", labels):
        unit, = [k for k, prefix in PREFIXES.items() if title.strip().startswith(prefix)]
        check(unit not in cells, unit)
        cells[unit] = pct
    data["percent"] = cells
    return data


def html(raw):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup.select("script, style, header, footer, nav"):
        tag.decompose()
    return soup, " ".join(soup.get_text(" ").split())


def target(counter):
    """The static digit 0 is animation state, not the reported quantity."""
    prefix = counter.select_one(".x-counter-number-prefix")
    digits = json.loads(counter["data-x-element-counter"])["to"]
    whole = (prefix.get_text(strip=True) if prefix else "") + digits
    check(re.fullmatch(r"(?:\d{1,3},\d{3}|\d+)", whole), "Counter")
    return int(whole.replace(",", ""))


def program(raw, key):
    soup, txt = html(raw)
    counters = soup.select("[data-x-element-counter]")
    if key == "chem":
        check("undergraduate program in Chemical Engineering" in txt and
              "Student Enrollment & Graduation Data" in txt, key)
        header, = soup.find_all("h2", string=lambda s: s and "Student Enrollment & Graduation Data" in s)
        check(header.find_next("img")["src"] == URL["chem_table"], "Linked undergraduate table")
        return {"linked_enrollment_image": URL["chem_table"]}
    if key == "viterbi":
        check("Student Population (Fall 2025)" in txt and "UNDERGRADUATE STUDENTS" in txt and
              "GRADUATE STUDENTS Faculty Numbers" in txt, key)
        for counter, kind in zip(counters[:2], ["UNDERGRADUATE", "GRADUATE"], strict=True):
            check(counter.find_next("p").get_text(" ", strip=True) == kind + " STUDENTS", kind)
        ug, grad = [target(counter) for counter in counters[:2]]
        tenure = int(re.search(r"Faculty Numbers (\d+) Full-Time Tenure Track Faculty", txt)[1])
        ft, all_ = re.search(r"(\d+) Full-Time Research, Teaching, Practice or Clinical Faculty "
                             r"\(total including part-time faculty: (\d+)\)", txt).groups()
        return {"Fall 2025": {"ug": ug, "graduate": grad},
                "faculty_undated": {"ft_tenure_track": tenure, "ft_rtpc": int(ft), "including_pt_rtpc": int(all_)}}
    fields = PROGRAMS[key][-1]
    if key in {"ame", "cee", "cs"}:
        rows = [[[" ".join(cell.get_text(" ").split()) for cell in row.select("th,td")]
                 for row in table.select("tr")] for table in soup.select("table")]
        if key == "cs":
            head, row = rows[0]
            check("Enrollment Data CSCI CECS CSBA CSGA Total Fall 2024" in txt and
                  head == ["", *CS, "Total"] and row[0] == "Fall 2024", key)
            return dict(zip(head[1:], map(int, row[1:]), strict=True))
        table, = rows
        period = {"ame": "2025-2026", "cee": "2020-2021"}[key]
        check("Bachelor of Science" in table[0][0] and
              table[0][1].rstrip(":") == "Total Program Enrollment (All Continuing Undergraduates) in the "
              + period + " Academic Year" and [row[0] for row in table[1:]] == fields, key)
        return {row[0]: int(row[1]) for row in table[1:]}
    if key == "ise":
        check("Industrial and Systems Engineering" in txt, key)
        counter, = [c for c in counters if "Total Program Enrollment" in c.get_text(" ")]
        n = target(counter)
    elif key == "bme":
        n = int(re.search(r"PROGRAM ENROLLMENT (\d+) IN SPRING 2025", txt)[1])
        check(n == target(counters[0]) and "BME" in txt, key)
    elif key == "ece":
        n = int(re.search(r"Enrollment Data ECE Total AY 2023 (\d+) Graduation Data", txt)[1])
    else:
        check(key == "astro" and fields[0] in txt, key)
        n = int(re.search(r"Program Total Enrollment \(All Continuing Undergraduates\) in Fall 2025: (\d+)", txt)[1])
    return {fields[0]: n}


def extract(key, raw):
    if key == "chem_table":
        check(sha256(raw).hexdigest() == CHEM_SHA, "Manual re-read required: USC Chemical Engineering")
        return CHEM
    return entrant(raw, key) if key in {"first", "transfer"} else program(raw, key)


def reconcile(facts):
    controls = {}
    for k in ("first", "transfer"):
        entry = facts[k]
        n, campus = entry["new"], entry["campuses"]
        check(type(n) is int and n > 0, k)
        if k == "first":
            check(len(campus) == 2 and all(type(x) is int and x > 0 for x in campus) and sum(campus) == n, k)
        else:
            check(campus is None, k)
        shares = entry["percent"]
        check(set(shares) == set(PREFIXES) - ({"OT"} if k == "transfer" else set()), k)
        check(all(re.fullmatch(r"(?:<1|[1-9]\d?)%", s) for s in shares.values()), k)
        controls[k] = {"sum_integer_percent_only": sum(int(x[:-1]) for x in shares.values() if x != "<1%"),
                       "below_one_percent_bands": sum(x == "<1%" for x in shares.values())}
    v = facts["viterbi"]
    check(set(v["Fall 2025"]) == {"ug", "graduate"} and set(v["faculty_undated"]) ==
          {"ft_rtpc", "ft_tenure_track", "including_pt_rtpc"}, "Viterbi scope")
    check(all(type(value) is int and value > 0 for row in v.values() for value in row.values())
          and v["faculty_undated"]["ft_rtpc"] <= v["faculty_undated"]["including_pt_rtpc"], "Faculty")
    for key, (_, _, fields) in PROGRAMS.items():
        numbers = facts[key]
        check(set(numbers) == set(fields) | ({"Total"} if key == "cs" else set()) and
              all(type(x) is int and x > 0 for x in numbers.values()), key)
    controls["cs_sum_minus_reported"] = sum(facts["cs"][k] for k in CS) - facts["cs"]["Total"]
    check(controls["cs_sum_minus_reported"] == 0, "CS enrollment")
    check(facts["chem_table"] == CHEM and facts["chem"]["linked_enrollment_image"] == URL["chem_table"], "CHE")
    controls["chem"] = {}
    for year, rows in facts["chem_table"].items():
        check(set(rows) == {"FT", "PT"} and all(len(r) == 5 and sum(r[:4]) == r[-1] and
              all(type(v) is int and v >= 0 for v in r) for r in rows.values()), year)
        controls["chem"][year] = [sum(xs) for xs in zip(rows["FT"], rows["PT"], strict=True)]
    return controls


def collect():
    sources, facts = {}, {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for (key, url), raw in zip(URL.items(), pool.map(get, URL.values()), strict=True):
            facts[key] = extract(key, raw)
            sources[key] = source_record(url, raw, facts[key])
    data = {**META, "sources": sources, "facts": facts, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "USC metadata")
    facts = data["facts"]
    check(set(data["sources"]) == set(facts) == set(URL), "USC sources")
    for k, url in URL.items():
        row = data["sources"][k]
        check(row["url"] == url and row["selected_sha256"] == digest(facts[k]), k)
    check(data["sources"]["chem_table"]["observed_sha256"] == CHEM_SHA, "Chemical engineering image")
    controls = reconcile(facts)
    check(controls == data["controls"], "USC controls")
    out = [{"term": "Fall 2026", "entry_profile": k, "students": facts[k]["new"],
            "reported_unit_percents": len(facts[k]["percent"]), "by_unit_counts": None, **controls[k]}
           for k in ("first", "transfer")]
    out += [{"term": "Fall 2025", "scope": "Viterbi", **facts["viterbi"]["Fall 2025"]},
            {"term": "undated", "scope": "Viterbi faculty", **facts["viterbi"]["faculty_undated"]}]
    for k, (t, _, keys) in PROGRAMS.items():
        out.append({"term": t, "scope": "programs_" + k, "program_counts": len(keys),
                    "printed_group_total": facts[k].get("Total")})
    out.extend({"term": t, "scope": "CHE", "credit_standing_x_status": 8, "ug_combined": r[-1]}
               for t, r in controls["chem"].items())
    return out


def progress_rows():
    data = read(FILE)
    for report in validate(data):
        scope = report.get("entry_profile", report.get("scope", "")).lower().replace(" ", "_")
        yield from progress(data, [report], "usc_" + scope, FILE,
                            "mixed_census_dates_no_joint_course_demand_or_term_load")


if __name__ == "__main__":
    cli(FILE, validate, collect)
