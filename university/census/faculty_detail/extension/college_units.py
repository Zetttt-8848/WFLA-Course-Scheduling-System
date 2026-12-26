"""Separate 2025-26 source scopes for Georgetown and Notre Dame and CDS B1 comparisons."""
from __future__ import annotations

import argparse
import json
import re
from time import sleep

from ..common import check, digest, get, source_record
from . import cds_entry
from .audit import progress, read

FILE = "college_units.json"
GT, ND = "georgetown.edu", "nd.edu"
URLS = {GT: "https://www.georgetown.edu/about/key-facts/",
        ND: "https://catalog.nd.edu/undergraduate/general-information/academic-profile/"}
GT_UNITS = ("College of Arts & Sciences", "School of Foreign Service", "Georgetown University in Qatar",
            "McDonough School of Business", "Berkley School of Nursing", "School of Health",
            "School of Continuing Studies", "Graduate School of Arts and Sciences",
            "McCourt School of Public Policy", "Law Center", "School of Medicine")
ND_UNITS = ("College of Arts and Letters", "Mendoza College of Business", "College of Science",
            "College of Engineering", "School of Architecture", "Keough School of Global Affairs")


def _number(s):
    return int(s.replace(",", ""))


def _gt(t):
    segment = t.split("Back to Top Enrollment (Fall 2025) Anchor Enrollment (Fall 2025) ")[1]
    details, footnote = segment.split("Source: Official Enrollment Statistics Fall 2025", 1)
    check("Prepared by the Office of the University Registrar" in footnote[:100], "Registrar source")
    rows = []
    for i, label in enumerate(GT_UNITS):
        check(details.startswith(label+" "), "Missing "+label)
        details = details.removeprefix(label+" ")
        if i+1 < len(GT_UNITS):
            body, remainder = details.split(GT_UNITS[i+1], 1)
            details = GT_UNITS[i+1]+remainder
        else:
            body = details
        note = "[Programs Reorganized in Summer 2026]"
        pattern = r"(Undergraduate|Graduate|Professional): ([\d,]+)"
        values = {k.lower(): _number(v) for k, v in re.findall(pattern, body)}
        check(values and not re.sub(pattern, "", body.replace(note, "")).strip(), "Unknown unit field")
        rows.append({"unit": label, "undergraduate": values.get("undergraduate"),
                     "graduate": values.get("graduate"), "professional": values.get("professional"),
                     "approximate": False, "programs_reorganized_summer_2026": note in body})
    return {"period": "Fall 2025", "source_section": "Enrollment (Fall 2025)", "unit_rows": rows,
            "undergraduate_control_in_source": None}


def _nd(t):
    opening = t.split("In the 2025-26 academic year, there were a total of ")[1].split(" offers curricula")[0]
    total, details = opening.split(" enrolled undergraduate students. ", 1)
    rows = []
    for i, label in enumerate(ND_UNITS):
        pat = ("enrolled in the "+re.escape(label)+r" was (approximately )?([\d,]+)\." if i == 0
               else r"(approximately )?([\d,]+) students in the "+re.escape(label))
        m = re.search(pat, details)
        check(m, "Missing " + label)
        rows.append({"unit": label, "undergraduate": _number(m[2]), "graduate": None,
                     "professional": None, "approximate": bool(m[1])})
    return {"period": "2025-26 academic year", "source_section": "Degrees and Academic Programs",
            "unit_rows": rows, "undergraduate_control_in_source": _number(total)}


def collect():
    from bs4 import BeautifulSoup
    d = {"facts": {}, "sources": {}}
    for k, url in URLS.items():
        if d["facts"]:
            sleep(1.0)
        raw = get(url)
        root = BeautifulSoup(raw, "html.parser")
        t = " ".join((root.find("main") or root).get_text(" ", strip=True).split())
        f = _gt(t) if k == GT else _nd(t)
        d["facts"][k] = f
        d["sources"][k] = source_record(url, raw, f)
    return d


def validate(d):
    check(set(d["sources"]) == set(d["facts"]) == set(URLS), "Missing source")
    controls = {x["school_id"]: x for x in read("../../cds_extension.json")}
    b1 = cds_entry.validate(read(cds_entry.FILE))
    out = {}
    for k, labels in [(GT, GT_UNITS), (ND, ND_UNITS)]:
        s, f = d["sources"][k], d["facts"][k]
        rows = f["unit_rows"]
        check(s["url"] == URLS[k] and s["selected_sha256"] == digest(f) and
              re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Changed source")
        expected = "Fall 2025" if k == GT else "2025-26 academic year"
        check(f["period"] == expected and tuple(r["unit"] for r in rows) == labels and
              all(r[v] is None or type(r[v]) is int and r[v] >= 0 for r in rows
                  for v in ("undergraduate", "graduate", "professional")), "Source scope")
        ug = [r["undergraduate"] for r in rows if r["undergraduate"] is not None]
        subtotal, control = sum(ug), f["undergraduate_control_in_source"]
        cds = controls[k]
        check(cds["undergraduates"] == b1[k]["undergraduates"] and
              cds["edition"] == "2025–26", "CDS B1")
        if k == GT:
            other = sum(v for r in rows for v in [r["graduate"], r["professional"]] if v is not None)
            check(ug == [3483, 1461, 537, 1392, 170, 383, 471, 11] and control is None and
                  [r["unit"] for r in rows if r["programs_reorganized_summer_2026"]] == [GT_UNITS[7]] and
                  other == 11264 and subtotal == cds["undergraduates"] == 7908 and
                  other-cds["graduates"] == -733, "Registrar unit coverage")
        else:
            other = None
            check([r["unit"] for r in rows if r["approximate"]] == [ND_UNITS[0]] and
                  ug == [1763, 1922, 1265, 1484, 212, 147] and control == 8934 and
                  control-subtotal == 2141 and control-cds["undergraduates"] == -16, "Catalog coverage")
        out[k] = {"term": expected, "undergraduate_units": len(ug), "undergraduate_subtotal": subtotal,
                  "approximate_subtotal": any(r["approximate"] for r in rows),
                  "stated_undergraduates": control, "unitemized_approximate": control-subtotal if k == ND else None,
                  "cds_fall_2025_ug": cds["undergraduates"],
                  "control_or_subtotal_minus_cds": (control if k == ND else subtotal)-cds["undergraduates"],
                  "graduate_and_professional_subtotal": other,
                  "graduate_and_professional_minus_cds": other-cds["graduates"] if other is not None else None,
                  "year_by_unit": None, "course_registration": None}
    return out


def rows(school_id, *, all_units=False):
    d = read(FILE)
    check(school_id in validate(d), "Unknown campus")
    f = d["facts"][school_id]
    return [{"school_id": school_id, "period": f["period"], "url": URLS[school_id], **r}
            for r in f["unit_rows"] if all_units or r["undergraduate"] is not None]


def progress_rows():
    for k, info in validate(read(FILE)).items():
        yield from progress({"school_id": k}, [info], "undergraduate_unit_counts_cds_comparison", FILE,
                            "not_year_by_major_no_imputation_or_transfer_of_campus_scope")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay"])
    args = p.parse_args()
    d = read(FILE)
    results = validate(d)
    if args.mode == "replay":
        fresh = collect()
        check(validate(fresh) == results and digest(fresh["facts"]) == digest(d["facts"]), "Source changed")
        print(json.dumps({"changed_raw_same_selected": [k for k in URLS if
                          d["sources"][k]["observed_sha256"] != fresh["sources"][k]["observed_sha256"]]}))
    print(json.dumps(results))


if __name__ == "__main__":
    main()
