"""NCSES GSS aggregate primary funding mechanisms, distinct from IPEDS job counts."""
from collections import defaultdict

from ...source import read as ipeds_read
from ..common import check, digest
from . import gss_io as io
from .audit import progress, read

FILE = "gss_support.json"
SCENARIO = "ncses_gss_primary_support_v1"
BLOCKER = "graduate_primary_support_with_possible_imputation_not_appointments_or_undergrad_teaching_hours"
NATIONAL = {
    2024: [635, 715, 13251, 596638, 86581, 136582, 322037, 22115, 22510, 274601, 64466, 114072],
    2025: [635, 714, 13394, 573138, 88615, 135102, 296301, 20563, 21125, 276837, 68052, 113977],
}


def _mapping():
    records = ipeds_read("crosswalk.json")
    result = {r["unitid"]: r["school_id"] for r in records}
    check(len(records) == len(result) == len(set(result.values())), "UNITID mapping")
    return result


def collect():
    facts, sources = {}, {}
    mapping = _mapping()
    facts["national"], sources["national"] = io.published()
    for year in NATIONAL:
        facts[str(year)], sources[str(year)] = io.extract(year, set(mapping))
    return {"facts": facts, "sources": sources, "mapping_sha256": digest(mapping)}


def _check_year(f, year, mapping):
    n = f["national"]
    check([n[k] for k in ("institutions", "schools", "records")] + n["support"] == NATIONAL[year],
          "NCSES guide and national controls")
    schools, fields = f["schools"], f["fields"]
    check({r[0] for r in schools.values()} == set(mapping), "Institutional coverage")
    check(all(len(v) == 5 and v[-1] in {"G", "M", "N", "O", "P", "D", "V", "H", "A", "B", "U"}
              for v in schools.values()), "School types")
    check(all(len(k) == 3 and k.isdigit() and v for k, v in fields.items()), "Field labels")
    seen = set()
    for sid, code, denominator, ta in f["rows"]:
        check(str(sid) in schools and code in fields, "School or field")
        check((sid, code) not in seen, "Duplicate GSS cell")
        seen.add((sid, code))
        check(type(denominator) is int and type(ta) is int and 0 <= ta <= denominator, "GSS TA universe")
    check({str(s) for s, _ in seen} == set(schools), "Empty school")
    check(all(sum(row[2+i] for row in f["rows"]) <= x for i, x in enumerate(n["support"][:2])),
          "Selected cells exceed national totals")


def validate(data):
    mapping = _mapping()
    check(data["mapping_sha256"] == digest(mapping), "UNITID mapping changed")
    facts, sources = data["facts"], data["sources"]
    check(set(facts) == set(sources) == {"national", *map(str, NATIONAL)}, "Report keys")
    for k in facts:
        url, pin = ((io.NATIONAL_URL, io.NATIONAL_PIN) if k == "national"
                    else (io.SOURCE.format(k), io.PINS[int(k)][0]))
        source = sources[k]
        check(source["url"] == url and source["observed_sha256"] == pin and
              source["selected_sha256"] == digest(facts[k]), "Source selection " + k)
    summary = []
    for year in NATIONAL:
        fact = facts[str(year)]
        check(fact["year"] == year and fact["national"]["support"] == facts["national"][str(year)],
              "Independent Table 1-13")
        _check_year(fact, year, mapping)
        summary.extend(_summaries(fact, mapping))
    return summary


def _summaries(f, mapping):
    groups = defaultdict(list)
    for row in f["rows"]:
        groups[f["schools"][str(row[0])][0]].append(row)
    for unit in sorted(mapping, key=mapping.get):
        group = groups[unit]
        yield {"term": f"Fall {f['year']}", "school_id": mapping[unit], "unitid": unit,
               "gss_schools": len({r[0] for r in group}), "gss_fields": len({r[1] for r in group}),
               "gss_school_field_rows": len(group), "covered_full_time": sum(r[2] for r in group),
               "primary_ta_support": sum(r[3] for r in group)}


def rows(year, school_id=None):
    """Only GSS cells in the source. Do not replace absent school × field pairs with zero."""
    data = read(FILE)
    validate(data)
    mapping = _mapping()
    if year not in NATIONAL or (school_id is not None and school_id not in mapping.values()):
        raise ValueError("Unknown GSS year or university")
    f = data["facts"][str(year)]
    for sid, code, denominator, ta in f["rows"]:
        unit, inst, name, label, kind = f["schools"][str(sid)]
        if school_id is not None and mapping[unit] != school_id:
            continue
        yield {"school_id": mapping[unit], "year": year, "unitid": unit, "institution_id": inst,
               "gss_school_id": sid, "institution_name": name, "gss_school_name": label,
               "gss_school_type": kind, "gss_code": code, "gss_field": f["fields"][code],
               "imputed": None, "undergraduate_teaching_hours": None,
               "url": io.SOURCE.format(year), "source_sheet": "Support",
               "covered_full_time": denominator, "primary_ta_support": ta}


def comparison_2024():
    """Separate frames and roles. Unknown IPEDS values stay unknown."""
    prior = {r["unitid"]: r for r in ipeds_read("institutions.json")}
    for r in validate(read(FILE)):
        if r["term"] != "Fall 2024":
            continue
        ref = prior[r["unitid"]]
        check(ref["school_id"] == r["school_id"] and ref["staff_year"] == 2024, "IPEDS time or scope")
        yield {**r, "ipeds_teaching_assistants": ref["teaching_assistants"],
               "ipeds_full_time_graduates": ref["graduates_full_time"]}


def progress_rows():
    for r in validate(read(FILE)):
        yield from progress({"school_id": r.pop("school_id")}, [r], SCENARIO, FILE, BLOCKER)


def main():
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay"])
    args = p.parse_args()
    stored = read(FILE)
    status = validate(stored)
    if args.mode == "replay":
        new = collect()
        check(validate(new) == status and digest(new["facts"]) == digest(stored["facts"]),
              "GSS source selection changed")
    print({"mode": args.mode, "school_years": len(status)})


if __name__ == "__main__":
    main()
