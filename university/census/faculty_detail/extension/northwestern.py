"""Evanston cross-school undergraduate registrations and five years of Economics offerings."""
from __future__ import annotations

from decimal import Decimal
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "northwestern.json"
URLS = {"cross": "https://www.northwestern.edu/provost/about/ir/data-book/v58/t4.01-school-cross-registrations.pdf", "econ": "https://economics.northwestern.edu/docs/people/faculty/undergraduate-enrollments.pdf"}
SCHOOLS = ["Education & Social Policy", "Medill Journalism", "Weinberg Arts & Sciences",
           "Bienen Music", "Communication", "McCormick Engineering"]
YEARS = ["2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
TERMS = ["Fall", "Winter", "Spring"]
COURSES = ["201", "202", "281", "310-1", "310-2", "311", "Field"]
PROFILE = {quarter: ["159" if quarter == "Spring" else "101", *COURSES] for quarter in TERMS}
META = {
    "school_id": "northwestern.edu", "schools": SCHOOLS,
    "cross_period": "2024-25", "cross_scope": "Evanston undergraduates only. Single count for dual careers.",
    "cross_unit": "Registrations. Row school offers the class. Column school enrolls the student.",
    "cross_percent_scope": "Student page uses column totals. Classes page uses row totals, unit percent.",
    "econ_periods": YEARS, "quarter_order": TERMS, "econ_columns": ["enrollment", "offerings"],
    "econ_snapshot": "2026-03-03 department report. Prior springs at drop deadline, Spring 2026 end of regular "
                     "registration. Earlier fall and winter dates not specified here.",
    "course_note": "Field aggregates electives. 1XX combines listed 101 and 159 cells. Unlisted cells stay absent.",
    "missing": ["individual section enrollment", "joint course registrations of a person", "confirmed final Spring 2026",
                "class year at registration", "capacity or opening status"],
}


def integer(s):
    check(re.fullmatch(r"\d+(?:,\d{3})*", s), "Non-integer value")
    return int(s.replace(",", ""))


def grid(page, mode):
    check(f"T4.01 - {mode}" in page and "2024-25 UNDERGRADUATE STUDENTS ONLY" in page
          and "EVANSTON CAMPUS" in page and "Single count methodology for dual careers." in page, mode)
    body = page.split("SCHOOL IN WHICH COURSES OFFERED ", 1)[1]
    labels = body.split("SCHOOL IN WHICH STUDENTS ENROLLED ", 1)[1]
    check(labels.replace("Communicaiton", "Communication") == " ".join(SCHOOLS), "Student-school heading")
    table = body.split(" SOURCE:", 1)[0].split(" Total ")
    check(len(table) == 2, mode)
    data, totals = table
    counts, shares, unit_totals = [], [], []
    for i, label in enumerate(SCHOOLS):
        check(data.startswith(label + " "), label)
        data = data.removeprefix(label + " ")
        if i < 5:
            selected, suffix = data.split(" " + SCHOOLS[i+1] + " ", 1)
            data = SCHOOLS[i+1] + " " + suffix
        else:
            selected = data
        ns, pct = selected.split(f" % of {mode.lower()} ")
        vals = list(map(integer, ns.split()))
        check(len(vals) == 7 and all(re.fullmatch(r"\d+\.\d%", s) for s in pct.split()), mode)
        counts.append(vals[:-1])
        unit_totals.append(vals[-1])
        shares.append([v[:-1] for v in pct.split()])
    bottom = list(map(integer, totals.split()))
    return {"counts": counts, "row_totals": unit_totals, "column_totals": bottom[:-1],
            "total": bottom[-1]}, shares


def cross(text):
    by_student, col = grid(text[0], "Students")
    by_class, row = grid(text[1], "Classes")
    check(by_student == by_class, "Cross-registration pages show different numbers")
    return {**by_student, "percent_of_column": col, "percent_of_row": row}


def econ(text):
    first, trend, last = text[0], text[3], text[4]
    check("March 3, 2026" in first and "at the drop deadline" in first and "end of regular registration" in first,
          "Economics snapshot")
    check("Detailed Data on Undergraduate Enrollments" in last and
          "First number is total enrollment, second is number of offerings" in last, "Population")
    forecast = integer(re.search(r"most likely annual enrollment total to be ([\d,]+)", first)[1])
    series = re.search(r"Offerings ((?:\d+ ){20})Average Class Size ((?:\d+ ){20})0 10 20", trend)
    published = list(zip(*[list(map(int, row.split()))[-5:] for row in series.groups()], strict=True))
    stream = iter(last.split(" ".join(YEARS) + " ", 1)[1].split())
    by_year = {y: {"field_offerings_and_mean": list(vals)} for y, vals in zip(YEARS, published, strict=True)}

    def main_total(term, name):
        for y in YEARS:
            n, change = integer(next(stream)), next(stream)
            check(re.fullmatch(r"-?\d+%", change), "Annual change")
            target = by_year[y][term] if term != "annual" else by_year[y].setdefault("annual", {})
            target[name] = n

    for term, titles in PROFILE.items():
        check(next(stream) == term and next(stream) == "Quarter", term)
        for name in titles:
            check(next(stream) == name, (term, name))
            for y in YEARS:
                by_year[y].setdefault(term, {})[name] = [integer(next(stream)), integer(next(stream))]
        name = "Total"
        check(next(stream) == name, "Quarter total")
        main_total(term, name)
    check(next(stream) == "Annual" and next(stream) == "Total", "Annual")
    for name in ["1XX", *COURSES, "Total"]:
        check(next(stream) == name, name)
        main_total("annual", name)
    check(next(stream, None) is None, "Trailing data")
    return {"annual_forecast_2025_26": forecast, "years": by_year}


def reconcile_cross(table):
    rows, cols = table["row_totals"], table["column_totals"]
    check(len(rows) == len(cols) == len(table["counts"]) == len(table["percent_of_column"]) ==
          len(table["percent_of_row"]) == 6, "Evanston table")
    check(sum(rows) == sum(cols) == table["total"], "School total")
    diagonal = 0
    for i, counts in enumerate(table["counts"]):
        check(len(counts) == len(table["percent_of_row"][i]) == len(table["percent_of_column"][i]) == 6 and
              all(type(n) is int and n >= 0 for n in counts) and sum(counts) == rows[i], SCHOOLS[i])
        check(sum(line[i] for line in table["counts"]) == cols[i], "Column " + SCHOOLS[i])
        diagonal += counts[i]
        for j, n in enumerate(counts):
            for key, base in [("column", cols[j]), ("row", rows[i])]:
                pct = Decimal(table["percent_of_" + key][i][j])
                check(0 <= pct <= 100 and abs(pct * base - 100 * n) <= Decimal("0.05") * base,
                      ("Percent rounding", i, j, key))
    return {"same_school": diagonal, "across_school": table["total"] - diagonal,
            "column_off_diagonal": [n - table["counts"][i][i] for i, n in enumerate(cols)],
            "row_off_diagonal": [n - table["counts"][i][i] for i, n in enumerate(rows)]}


def reconcile_econ(d):
    check(set(d["years"]) == set(YEARS), "Economics years")
    checks = {}
    for year in YEARS:
        series = d["years"][year]
        totals = series["annual"]
        check(set(totals) == {"1XX", "Total", *COURSES}, year)
        observations = {k: 0 for k in totals}
        volume = {}
        for q, labels in PROFILE.items():
            table = series[q]
            check(set(table) == {*labels, "Total"}, q)
            amount, sections = 0, 0
            for code in labels:
                n, places = table[code]
                check(type(n) is int and type(places) is int and n >= 0 and places >= 0 and
                      ((n == 0) == (places == 0)), (q, code))
                amount += n
                sections += places
                observations[code if code in COURSES else "1XX"] += n
            check(amount == table["Total"], ("Quarter", year, q))
            observations["Total"] += amount
            volume[q] = sections
        check(observations == totals, ("Annual", year, observations))
        count, avg = series["field_offerings_and_mean"]
        check(count == sum(series[q]["Field"][1] for q in TERMS) and
              abs(2 * (totals["Field"] - avg*count)) <= count, "Elective annual trend")
        checks[year] = {"quarter_offerings": volume, "annual_offerings": sum(volume.values())}
    return {"years": checks, "observed_minus_forecast_2025_26":
            d["years"]["2025-26"]["annual"]["Total"] - d["annual_forecast_2025_26"]}


def collect():
    import pymupdf
    facts, sources = {}, {}
    for name, url in URLS.items():
        raw = get(url)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            check(len(doc) == (2 if name == "cross" else 5), name)
            text = [" ".join(p.get_text().split()) for p in doc]
        facts[name] = (cross if name == "cross" else econ)(text)
        sources[name] = source_record(url, raw, facts[name])
    doc = {**META, "facts": facts, "sources": sources,
           "controls": {"cross": reconcile_cross(facts["cross"]), "econ": reconcile_econ(facts["econ"])}}
    validate(doc)
    return doc


def validate(doc):
    check(all(doc[k] == v for k, v in META.items()), "Northwestern scope")
    facts = doc["facts"]
    check(set(facts) == set(doc["sources"]) == set(URLS), "Northwestern sources")
    for key, url in URLS.items():
        src = doc["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[key]), key)
    agg = {"cross": reconcile_cross(facts["cross"]), "econ": reconcile_econ(facts["econ"])}
    check(agg == doc["controls"], "Cross registrations")
    out = [{"term": "2024-25", "scope": "cross", "school_pairs": 36, "registrations": facts["cross"]["total"],
            "outside_home_school": agg["cross"]["across_school"]}]
    out.extend({"term": y, "scope": "economics", "quarters": 3, "spring_early": y == "2025-26",
                "registrations": facts["econ"]["years"][y]["annual"]["Total"],
                "offerings": agg["econ"]["years"][y]["annual_offerings"]} for y in YEARS)
    return out


def progress_rows():
    d = read(FILE)
    for row in validate(d):
        yield from progress(d, [row], "northwestern_registration_" + row["scope"], FILE,
                            "registration_counts_not_people_no_course_pair_counts_or_capacity")


if __name__ == "__main__":
    cli(FILE, validate, collect)
