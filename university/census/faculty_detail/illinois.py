"""Rank by home college and by paying units from public DAIR aggregate views."""
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
from io import StringIO
from urllib.parse import urlencode

from .common import check, digest, get, numeric, read, source_record, write

URL = "https://tableau.admin.uillinois.edu/views/EmployeeDashboard-Public/Employee"
PUBLISHER = "https://dair.illinois.edu/access-data/employee/"
COLLEGE = "College/Administrative Unit"
RANK = "Rank/Classification"
GROUP = "Employee Group"
YEARS = ("FY 2024-2025", "FY 2025-2026", "FY 2026-2027")


def controls():
    return {(s["term"].replace("FY", "FY "), s["measure"]): s
            for s in read("../margins.json")
            if s["school_id"] == "illinois.edu" and s["term"].startswith("FY")}


def requests():
    full = controls()
    ranks = sorted({x for k in YEARS for x in full[k, "faculty_by_home_department"]["columns"]} - {"Faculty"})
    departments = sorted(set(full[YEARS[-1], "faculty_by_home_department"]["rows"]) - {"All"})
    yield "fte-total", "FTE", GROUP, {}
    yield "fte-college", "FTE", COLLEGE, {"Compare": COLLEGE, GROUP: "Faculty"}
    yield "fte-rank", "FTE", RANK, {"Compare": RANK, GROUP: "Faculty"}
    for i, r in enumerate(ranks):
        for key in ("FTE", "Headcount"):
            yield f"{key}-{i}", key, COLLEGE, {"Compare": COLLEGE, GROUP: "Faculty", RANK: r}
    for i, label in enumerate(departments):
        yield f"dept-{i}", "FTE", GROUP, {"Pay Department": label}
        yield f"dept-rank-{i}", "FTE", RANK, {"Compare": RANK, GROUP: "Faculty", "Pay Department": label}


def extract(raw, key, comparison):
    rows = csv.reader(StringIO(raw.decode("utf-8-sig")))
    header = next(rows)
    check(header[:3] == ["Compare " + key, "Fiscal Year", "Comparison for Tooltip"], header)
    index = header.index("Job Fte" if key == "FTE" else "Distinct count of Edw Pers Id")
    values = {}
    for record in rows:
        if not record:
            continue
        label, fiscal, variable = record[:3]
        check(variable == comparison and label and len(record) == 5, record[:3])
        if fiscal not in YEARS or (comparison == GROUP and label != "Faculty"):
            continue
        row = values.setdefault(fiscal, {})
        check(label not in row, (label, fiscal))
        value = Decimal(record[index].replace(",", ""))
        scaled = value * (100 if key == "FTE" else 1)
        check(scaled >= 0 and scaled == int(scaled), (label, scaled))
        row[label] = int(scaled)
    check(set(values) == set(YEARS), (key, comparison, list(values)))
    return values


def fetch(item):
    k, kind, comparison, params = item
    url = URL + kind + ".csv" + ("?" + urlencode(params) if params else "")
    raw = get(url)
    try:
        values = extract(raw, kind, comparison)
    except Exception as e:
        raise ValueError(f"Unsupported export {url}: {e}") from e
    return k, source_record(url, raw, values), values


def download():
    with ThreadPoolExecutor(3) as pool:
        parts = list(pool.map(fetch, requests()))
    return {k: s for k, s, _ in parts}, {k: v for k, _, v in parts}


def assemble(sources, values):
    checks = controls()
    items = list(requests())
    labels = sorted({p[RANK] for _, _, _, p in items if RANK in p})
    departments = sorted({p["Pay Department"] for _, _, _, p in items if "Pay Department" in p})
    facts = {}
    for year in YEARS:
        tables = {}
        prior = checks[year, "faculty_by_home_department"]
        check(prior["columns"] == labels + ["Faculty"], "Rank dictionary changed")
        for kind in ("Headcount", "FTE"):
            ranks = [values[f"{kind}-{i}"][year] for i in range(len(labels))]
            if kind == "FTE":
                units = values["fte-college"][year]
                top = [values["fte-rank"][year].get(k) for k in labels]
                top.append(values["fte-total"][year]["Faculty"])
            else:
                units = {k: row[0] for k, row in checks[year, "faculty_by_unit"]["rows"].items()}
                top = prior["rows"]["All"]
            check(set().union(*ranks) == set(units), f"Visible colleges do not reconcile {year}")
            tables["home_college" if kind == "Headcount" else "pay_college"] = {
                "reported": top, "rows": {
                    unit: [row.get(unit) for row in ranks] + [units[unit]] for unit in sorted(units)}}
        detail = {}
        for i, dept in enumerate(departments):
            classes = values[f"dept-rank-{i}"][year]
            check(classes.keys() <= set(labels), dept)
            detail[dept] = [classes.get(label) for label in labels] + [values[f"dept-{i}"][year]["Faculty"]]
        tables["pay_department"] = {"reported": None, "rows": detail}
        facts[year] = tables
    data = {
        "school_id": "illinois.edu", "publisher": PUBLISHER, "columns": labels + ["Faculty"],
        "dictionary": {
            "home_college": "Faculty, distinct employee headcount by home college/administrative unit",
            "pay_college": "Faculty, Job Fte × 100 by paying college/administrative unit",
            "pay_department": "Faculty, Job Fte × 100 by sampled Pay Department",
            "null": "no corresponding classification row returned",
        },
        "limits": "Faculty 含 Postdoc。人头按归属单位，岗位全时当量按支付单位。不能逐人配对或解释为本科实际授课量。",
        "headcount_controls": "../margins.json / faculty_by_home_department All and faculty_by_unit",
        "sources": sources, "facts": facts,
    }
    validate(data)
    return data


def collect():
    return assemble(*download())


def validate(data):
    check(data["school_id"] == "illinois.edu" and set(data["facts"]) == set(YEARS), "Illinois dates")
    control = controls()
    ranks = data["columns"][:-1]
    items = list(requests())
    expected = {}
    metrics = []
    check(set(data["sources"]) == {k for k, *_ in items}, "Missing source records")
    for year in YEARS:
        tables = data["facts"][year]
        compare = control[year, "faculty_by_home_department"]
        check(data["columns"] == compare["columns"], "Ranks differ from existing headcount series")
        counts = tables["home_college"]
        check(counts["reported"] == compare["rows"]["All"], "Headcount ranks")
        check({k: [v[-1]] for k, v in counts["rows"].items()} ==
              control[year, "faculty_by_unit"]["rows"], "Home unit headcount control")
        for level, table in tables.items():
            for name, row in table["rows"].items():
                check(len(row) == len(data["columns"]) and numeric(row[:-1]) == row[-1] and
                      all(n is None or (type(n) is int and n >= 0) for n in row), (year, level, name))
            if level == "pay_department":
                check(table["reported"] is None and
                      set(table["rows"]) == set(compare["rows"]) - {"All"}, "Unobserved department coverage")
                continue
            for i, value in enumerate(table["reported"]):
                check(numeric(r[i] for r in table["rows"].values()) == value, (year, level, i))
        metrics.append({"term": year.replace(" ", ""),
                        **{k: len(v["rows"]) for k, v in tables.items()}, "rank_columns": len(ranks)})
        for key, kind, by, params in items:
            table = tables["home_college" if kind == "Headcount" else "pay_college"]
            if "Pay Department" in params:
                row = tables["pay_department"]["rows"][params["Pay Department"]]
            else:
                row = table["reported"]
            if by == GROUP:
                selection = {"Faculty": row[-1]}
            elif by == RANK:
                selection = {k: v for k, v in zip(ranks, row[:-1], strict=True) if v is not None}
            else:
                idx = ranks.index(params[RANK]) if RANK in params else -1
                selection = {k: r[idx] for k, r in table["rows"].items() if r[idx] is not None}
            expected.setdefault(key, {})[year] = selection
            url = URL + kind + ".csv" + ("?" + urlencode(params) if params else "")
            check(data["sources"][key]["url"] == url, key)
    for key, values in expected.items():
        check(digest(values) == data["sources"][key]["selected_sha256"], f"Source mismatch: {key}")
    return metrics
