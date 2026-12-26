"""Johns Hopkins CS enrollment by program, preserving inconsistent and blank cells."""
from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "hopkins_cs.json"
URL = "https://www.cs.jhu.edu/academic-programs/program-enrollment-and-outcomes/"
BS = "jhu.edu/p/5f35ff75b37ca626191c"
BA = "jhu.edu/p/460d24ff29cf731f5b7c"
UNIT = "jhu.edu/u/c12ac7d4588511f428ab"
YEARS = list(range(2012, 2027))
FIELDS = ["1st year", "2nd year", "3rd year", "4th year"]
PRIMARY = "All Years BS 1st Major"
OTHER = ["All Years BA 1st Major", "All Years 2nd Majors", "All Years Minors"]


def _decode(table, labels):
    cells = [[" ".join(c.get_text(" ", strip=True).split()) for c in tr.select("th, td")]
             for tr in table.select("tr")]
    check(len(cells) == 1+len(labels) and all(len(row) == len(YEARS)+2 for row in cells), "Column count")
    check([v.replace(" ", "") for v in cells[0]] == [""]+[f"AY{y%100:02d}-{(y+1)%100:02d}" for y in YEARS]+[""],
          "AY headings")
    result = {}
    for row, field in zip(cells[1:], labels, strict=True):
        check(row[0] == row[-1] == field, "Bracketed label")
        check(all(v.isdigit() or not v for v in row[1:-1]), "Unexpected text in count cell")
        result[field] = [int(v) if v else None for v in row[1:-1]]
    return result


def collect():
    from bs4 import BeautifulSoup

    raw = get(URL)
    html = BeautifulSoup(raw, "html.parser")
    root = html.find("main") or html.body
    tables = root.select("table")
    headings = [" ".join(tag.get_text(" ").split()) for tag in root.select("p,h1,h2,h3,h4,h5,h6,caption")]
    check("Enrollment by Program" in headings and "Primary BS Majors per class year" in headings
          and any(s.startswith("Primary BA Majors, Second Majors") for s in headings), "Program scope")
    facts = {"academic_year_beginning": YEARS,
             "primary_bs": _decode(tables[0], FIELDS + [PRIMARY]),
             "other_all_years": _decode(tables[1], OTHER),
             "census_semester": None, "transfer_by_class": None, "unduplicated_undergraduates": None}
    return {"school_id": "jhu.edu", "facts": facts, "sources": {"enrollment": source_record(URL, raw, facts)}}


def validate(data):
    facts, source = data["facts"], data["sources"]["enrollment"]
    check(data["school_id"] == "jhu.edu" and source["url"] == URL
          and source["selected_sha256"] == digest(facts), "CS enrollment source")
    check(facts["academic_year_beginning"] == YEARS and facts["census_semester"] is None
          and facts["transfer_by_class"] is None and facts["unduplicated_undergraduates"] is None, "AY scope")
    main, other = facts["primary_bs"], facts["other_all_years"]
    check(set(main) == set(FIELDS+[PRIMARY]) and set(other) == set(OTHER), "Major scope")
    for field, series in (main | other).items():
        check(len(series) == len(YEARS) and all((n is None if field in OTHER and y in (2024, 2025)
                                                 else type(n) is int and n > 0)
                                                for y, n in zip(YEARS, series)), "Published blank positions")
    result = []
    for i, y in enumerate(YEARS):
        subtotal = sum(main[field][i] for field in FIELDS)
        printed = main[PRIMARY][i]
        delta = subtotal - printed
        check(delta == (105 if y == 2023 else 0), "Review class-year mismatch")
        result.append({"term": f"AY {y}-{str(y+1)[2:]}", "bs_class_sum": subtotal, "bs_published": printed,
                       "bs_sum_minus_published": delta, "class_partition_consistent": not delta,
                       "ba_primary": other[OTHER[0]][i], "second_majors": other[OTHER[1]][i],
                       "minors": other[OTHER[2]][i]})
    return result


def primary_rows():
    """Each published cell exactly once. Only usable_count may calibrate a class-year partition."""
    d = read(FILE)
    for i, row in enumerate(validate(d)):
        for year, label in enumerate(FIELDS, start=1):
            n = d["facts"]["primary_bs"][label][i]
            yield {"school_id": "jhu.edu", "unit_id": UNIT, "program_id": BS, "degree": "BS",
                   "term": row["term"], "semester": None, "class_year": year, "source_label": label,
                   "count": n, "usable_count": n if row["class_partition_consistent"] else None,
                   "sum_minus_published": row["bs_sum_minus_published"], "is_primary": True,
                   "transfer_count": None, "requests": None, "url": URL}


def other_rows():
    d = read(FILE)
    for row in validate(d):
        for key in ("ba_primary", "second_majors", "minors"):
            yield {"school_id": "jhu.edu", "unit_id": UNIT, "program_id": BA if key == "ba_primary" else None,
                   "term": row["term"], "semester": None, "scope": key, "class_year": None,
                   "count": row[key], "blank": row[key] is None, "requests": None, "url": URL}


def check_catalog():
    """Revalidate degree identifiers without treating a present-day plan as a historic program rule."""
    from university.catalogs.plans.collect import candidates
    found = {item["program_id"]: item for item in candidates("jhu.edu")}
    for key, degree in ((BA, "Bachelor of Arts"), (BS, "Bachelor of Science")):
        item = found[key]
        check(item["school_id"] == "jhu.edu" and item["unit_ids"] == [UNIT] and item["degree"] == degree
              and item["name"] == "Computer Science, " + degree, "Catalog scope")
    return [BA, BS]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "hopkins_cs_enrollment_by_program", FILE,
                        "one_bs_year_mismatch_two_blank_other_years_no_semester_transfers_or_joint_choices")


if __name__ == "__main__":
    cli(FILE, validate, collect)
