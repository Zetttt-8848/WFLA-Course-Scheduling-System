"""Annual undergraduate credit activity, IPEDS 2024–25. No term or personal load is synthesized."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
import io
from zipfile import ZipFile

from ...source import BASE, read as census
from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "e12.json"
ACT, HEAD, IC = "EFIA2025", "EFFY2025", "IC2024"
MEMBERS = {ACT: "efia2025.csv", HEAD: "effy2025.csv", IC: "ic2024_rv.csv",
           **{table + "_Dict": table.lower() + ".xlsx" for table in (ACT, HEAD, IC)}}
LABELS = {1: "Semester", 2: "Quarter", 3: "Trimester", 4: "Four-one-four plan"}
FIELDS = ["ACTTYPE", "CDACTUA", "XCDACTUA", "CNACTUA", "XCNACTUA", "EFTEUG", "XEFTEUG", "FTEUG", "XFTEUG"]
GROUPS = {2: "ug", 3: "seeking", 4: "first_time", 5: "other_seeking",
          11: "non_seeking", 19: "transfer_in", 20: "continuing"}
OFFSETS = {0: "all", 20: "ft", 40: "pt"}
LEVELS = {g + offset: status + "_" + name for g, name in GROUPS.items()
          for offset, status in OFFSETS.items()}
EQUATIONS = [(n + o, a + o, b + o) for n, a, b in ((2, 3, 11), (3, 4, 5), (5, 19, 20)) for o in OFFSETS]
EQUATIONS.extend((i, i + 20, i + 40) for i in GROUPS)
TERM = "2024-07-01/2025-06-30"
META = {
    "school_id": "IPEDS-41", "period": TERM,
    "scope": "UNITID reporting unit. Undergraduate credit hours attempted across the entire 12-month window.",
    "reference": "https://nces.ed.gov/Ipeds/use-the-data/download-survey-material/2025/12-month%20enrollment/package_9_110.pdf",
    "inputs": {ACT: "Instructional activity, provisional July 2026",
               HEAD: "Unduplicated headcount, provisional July 2026",
               IC: "Predominant calendar, final revised September 2026"},
    "EFFYALEV": {str(k): name for k, name in sorted(LEVELS.items())},
    "headcount_measure": "EFYTOTLT",
    "headcount_flags": "All observed cells XEYTOTLT=R. Null means no matching EFFYALEV row, not a reported zero.",
    "equations": [[n, a, b] for n, a, b in EQUATIONS],
    "units": {"CDACTUA": "credit hours", "CNACTUA": "clock hours",
              "EFTEUG": "NCES estimated annual FTE", "FTEUG": "reported annual FTE, may default to EFTEUG",
              "CALSYS": "IPEDS predominant calendar, not a campus scheduling template"},
    "CALSYS": {str(k): label for k, label in LABELS.items()},
    "not_observed": ["term distribution", "course pair counts", "per-person workload", "credit hours by cohort"],
}


def schools():
    cross = {r["school_id"]: r["unitid"] for r in census("crosswalk.json")}
    annual = {r["school_id"]: r["unitid"] for r in census("institutions.json")}
    check(len(cross) == len(set(cross.values())) == 41 and cross == annual, "IPEDS crosswalk")
    return cross


def dictionary(name, raw):
    """Assert release, codes and interpretation using the public NCES workbook for the same data year."""
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        parts = [" ".join(str(x).split()) for row in book["Introduction"].values for x in row if x]
        check(parts[0].endswith("2024-25") and parts[3] == name, name)
        if name == IC:
            check(parts[1] == "(Final/revised release)" and parts[7] == "IC2024_RV" and
                  parts[9] == "September 2026", name)
        else:
            check(parts[1] == "(Provisional release)" and parts[5] == "July 2026" and
                  "July 1 2024 - June 30 2025" in parts[7].replace(",", ""), name)
        variable = {HEAD: "EFFYALEV", ACT: "ACTTYPE", IC: "CALSYS"}[name]
        codes = {int(row[3]): row[4] for row in book["Frequencies"].values if row[0] == variable}
        columns = {row[1]: row[5] for row in book["Varlist"].values}
        if name == ACT:
            check(codes[2] == "Credit hours", variable)
            check(all(columns[k] == "X" + k for k in ("CDACTUA", "CNACTUA", "EFTEUG", "FTEUG")), "E12 flags")
            desc = {r[1]: " ".join(str(r[2]).replace("_x000D_", "").split()) for r in book["Description"].values}
            check("credit hours attempted" in desc["CDACTUA"] and "divided by 30" in desc["EFTEUG"] and
                  "divided by 45" in desc["EFTEUG"] and "set to the estimated FTE" in desc["FTEUG"], name)
        elif name == HEAD:
            check(columns["EFYTOTLT"] == "XEYTOTLT", "E12 headcount flag")
            for offset, prefix in [(0, "All"), (20, "Full-time"), (40, "Part-time")]:
                for i, tail in [(2, "Undergraduate total"), (3, "Degree/certificate-seeking total"),
                                (4, "First-time"), (5, "Other degree/certificate-seeking"),
                                (11, "Non-degree/certificate-seeking"), (19, "Transfer-ins"), (20, "Continuing")]:
                    label = codes[i + offset]
                    check(label.startswith(prefix + " students, Undergraduate") and label.endswith(tail), label)
        else:
            check(all(codes[k] == label for k, label in LABELS.items()), "Calendar codes")
        flags = {r[0]: r[1] for r in book["Imputation values"].values}
        check(flags["R"] == "Reported" and flags["G"] == "Data generated from other data values" and
              flags["A"] == "Not applicable", name)
    finally:
        book.close()


def select(name, raw, cross):
    inverse = {str(v): k for k, v in cross.items()}
    rows = {school: {} for school in cross}
    with io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        fields = [x.strip().upper() for x in next(reader)]
        check(fields[0] == "UNITID" and len(set(fields)) == len(fields), name)
        for values in reader:
            if not values or values[0].strip() not in inverse:
                continue
            row = dict(zip(fields, (v.strip() for v in values), strict=True))
            school = inverse[row["UNITID"]]
            current = rows[school]
            if name == HEAD:
                level = int(row["EFFYALEV"])
                if level not in LEVELS:
                    continue
                check(str(level) not in current and row["XEYTOTLT"] == "R", (name, school, level))
                current[str(level)] = int(row["EFYTOTLT"])
                continue
            check(not current, (name, school))
            if name == IC:
                current["CALSYS"] = int(row["CALSYS"])
            else:
                current.update({k: row[k] if k.startswith("X") else int(row[k]) if row[k] else None for k in FIELDS})
    check(all(rows.values()), "Missing IPEDS reporting unit")
    if name == HEAD:
        return {k: {str(i): row.get(str(i)) for i in LEVELS} for k, row in rows.items()}
    return rows


def fetch(key):
    url = BASE + key + ".zip"
    raw = get(url, maximum=24_000_000)
    with ZipFile(io.BytesIO(raw)) as data:
        item, = [i for i in data.infolist() if i.filename == MEMBERS[key]]
        check(item.file_size <= 30_000_000, key)
        content = data.read(item)
    name = key.removesuffix("_Dict")
    if key != name:
        dictionary(name, content)
        selection = {}
    else:
        selection = select(name, content, schools())
    fingerprint = sha256(content).hexdigest()
    info = source_record(url, raw, {"member_sha256": fingerprint, "rows": selection})
    return key, {**info, "member": MEMBERS[key], "member_sha256": fingerprint}, selection


def reconcile(unit, activity, head, calendar, fall):
    check(set(activity) == set(FIELDS) and set(head) == set(META["EFFYALEV"]), unit)
    check(set(calendar) == {"CALSYS"} and type(calendar["CALSYS"]) is int and
          calendar["CALSYS"] in LABELS, "Calendar")
    check(activity["ACTTYPE"] == 2 and activity["XCDACTUA"] == "R" and activity["CNACTUA"] is None and
          activity["XCNACTUA"] == "A" and activity["XEFTEUG"] == "G" and activity["XFTEUG"] in {"R", "G"}, unit)
    check(all(type(activity[k]) is int and activity[k] > 0 for k in ("CDACTUA", "EFTEUG", "FTEUG")), unit)
    divisor = 45 if calendar["CALSYS"] == 2 else 30
    hours = activity["CDACTUA"]
    check((hours * 2 + divisor) // (2 * divisor) == activity["EFTEUG"], "Estimated FTE " + unit)
    delta = activity["FTEUG"] - activity["EFTEUG"]
    check(not delta or activity["XFTEUG"] == "R", "Generated FTE differs from estimate")
    check(all(v is None or type(v) is int and v >= 0 for v in head.values()), unit)
    check(all(head[str(i)] is not None for i in (2, 3, 4, 5, 19, 20, 22)) and head["2"] > 0, unit)
    completed = 0
    for total, a, b in EQUATIONS:
        n, x, y = head[str(total)], head[str(a)], head[str(b)]
        if n is not None:
            present = [v for v in (x, y) if v is not None]
            check(sum(present) <= n, "Component exceeds total")
            if len(present) == 2:
                check(x + y == n, (unit, total, a, b))
                completed += 1
    return {"observed_cells": sum(v is not None for v in head.values()), "complete_equations": completed,
            "annual_minus_fall_ug": head["2"] - fall, "fte_divisor": divisor, "reported_minus_estimated_fte": delta,
            "credit_hours_per_annual_ug": round(hours / head["2"], 6)}


def fall_margins():
    return {r["school_id"]: r["undergraduates"] for r in census("institutions.json")}


def collect():
    with ThreadPoolExecutor(max_workers=2) as pool:
        batch = list(pool.map(fetch, MEMBERS))
    sources = {k: source for k, source, _ in batch}
    facts = {k: selected for k, _, selected in batch if selected}
    fall = fall_margins()
    controls = {k: reconcile(k, facts[ACT][k], facts[HEAD][k], facts[IC][k], fall[k]) for k in schools()}
    data = {**META, "crosswalk": schools(), "sources": sources, "facts": facts, "controls": controls}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "IPEDS annual reporting metadata")
    facts = data["facts"]
    cross = schools()
    check(data["crosswalk"] == cross and set(data["sources"]) == set(MEMBERS) and set(facts) == {ACT, HEAD, IC}
          and all(set(vals) == set(cross) for vals in facts.values()), "E12 source set")
    for key, member in MEMBERS.items():
        info = data["sources"][key]
        check(info["url"] == BASE + key + ".zip" and info["member"] == member, key)
        check(info["selected_sha256"] == digest({"member_sha256": info["member_sha256"],
                                                  "rows": facts.get(key, {})}), key)
    fall = fall_margins()
    controls = {k: reconcile(k, facts[ACT][k], facts[HEAD][k], facts[IC][k], fall[k]) for k in cross}
    check(controls == data["controls"], "E12 checks")
    return [{"term": TERM, "unit": k, "annual_ug": facts[HEAD][k]["2"],
             "credit_hours": facts[ACT][k]["CDACTUA"], **controls[k]} for k in cross]


def progress_rows():
    data = read(FILE)
    for row in validate(data):
        school = row.pop("unit")
        yield from progress({"school_id": school}, [row], "ipeds_e12_2024_25_credit_activity", FILE,
                            "annual_only_no_term_distribution_or_course_pairs")


if __name__ == "__main__":
    cli(FILE, validate, collect)
