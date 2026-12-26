"""Emory Registrar report. Frozen chart transcriptions with independent row controls."""
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "emory_term.json"
URL = "https://registrar.emory.edu/_includes/documents/sections/about/2024-25-annual-report.pdf"
RAW = "108e0fc830a7b065beba0a2f33c92ccd761b16cbfe7e210578247e8aba24e6e7"
SCHOOLS = ["Allied Health", "Business", "College", "Graduate", "Law", "Medical", "Public Health",
           "Nursing", "Theology", "Oxford"]
PAGES = {"student_fte": 13, "headcount": 13, "credit_hours_taught": 14,
         "undergraduate_degree": 17, "graduate_degree": 18, "special_non_degree": 16}
SERVICES = ["room_reservations", "classes_scheduled", "cross_registration_incoming_enrolled",
            "cross_registration_outgoing_enrolled"]

# Manual reading of each numeric chart label; no raster or document embedded.
CHARTS = {
    "2022": {
        "student_fte": [495.2, 1782.4, 5753.4, 1765.4, 884, 622.7, 1143, 1169.9, 361.4, 1049],
        "headcount": [497, 1884, 5783, 1966, 909, 928, 1229, 1253, 422, 1049],
        "credit_hours_taught": [8115, 27944, 92406, 19113, 12762, 13979, 15094, 15758, 4639, 17603],
        "undergraduate_degree": [26, 1019, 5750, None, None, None, None, 227, None, 1049],
        "graduate_degree": [471, 784, None, 1883, 904, 592, 1195, 1026, 407, None],
        "special_non_degree": [0, 81, 33, 83, 5, 336, 34, 0, 15, 0],
        "printed_totals": [15026.4, 15920, 227412, 8071, 7262, 587],
        "all_full_part": [14406, 1514],
        "annual_services": [3337, 12619, 73, 52],
    },
    "2023": {
        "student_fte": [492, 2054.9, 5693.1, 1817.1, 861.5, 640.8, 1007, 1271.6, 364.5, 973],
        "headcount": [493, 2159, 5730, 2022, 885, 950, 1068, 1341, 425, 973],
        "credit_hours_taught": [7942, 32834, 91622, 19612, 12602, 13875, 13229, 17444, 4592, 16104],
        "undergraduate_degree": [23, 1266, 5695, None, None, None, None, 295, None, 973],
        "graduate_degree": [470, 803, None, 1932, 883, 605, 1044, 1045, 415, None],
        "special_non_degree": [0, 90, 35, 90, 2, 345, 24, 1, 10, 0],
        "printed_totals": [15175.5, 16046, 229855, 8252, 7197, 597],
        "all_full_part": [14550, 1496],
        "annual_services": [3960, 13104, 66, 38],
    },
    "2024": {
        "student_fte": [530.9, 2228.1, 5530.7, 1886.1, 820.4, 646.3, 940, 1346.2, 342.4, 969.3],
        "headcount": [528, 2328, 5567, 2094, 842, 1033, 976, 1406, 423, 970],
        "credit_hours_taught": [8443, 35317, 89439, 20510, 11965, 14074, 12434, 18856, 4081, 16211],
        "undergraduate_degree": [61, 1370, 5525, None, None, None, None, 347, None, 970],
        "graduate_degree": [471, 872, None, 2029, 842, 611, 960, 1059, 408, None],
        "special_non_degree": [2, 86, 42, 65, 0, 422, 19, 0, 15, 0],
        "printed_totals": [15240.4, 16167, 231329, 8273, 7252, 651],
        "all_full_part": [14630, 1546],
        "annual_services": [3852, 12986, 73, 39],
    },
}


def collect():
    raw = get(URL, maximum=11_000_000)
    check(sha256(raw).hexdigest() == RAW, "New report version. Re-read the chart labels before use.")
    facts = {"schools": SCHOOLS.copy(), "pages": PAGES.copy(), "service_labels": SERVICES.copy(),
             "years": deepcopy(CHARTS)}
    return {"school_id": "emory.edu", "facts": facts, "sources": {"report": source_record(URL, raw, facts)}}


def _summary(year, chart):
    for key in PAGES:
        row = chart[key]
        check(len(row) == len(SCHOOLS) and all(x is None or
              (type(x) in ((int, float) if key == "student_fte" else (int,)) and x >= 0) for x in row),
              (year, key, "numeric cells"))
    sums = [sum(Decimal(str(v)) for v in chart[k] if v is not None) for k in PAGES]
    differences = [s - Decimal(str(t)) for s, t in zip(sums, chart["printed_totals"], strict=True)]
    check(differences == [0, 0, 1, 0, 0, 0], (year, "published column discrepancies"))
    # Published school totals and level totals are independent series. No allocation of residuals.
    by_level = [chart[k] for k in ("undergraduate_degree", "graduate_degree", "special_non_degree")]
    deltas = {}
    for i, name in enumerate(SCHOOLS):
        diff = sum(row[i] for row in by_level if row[i] is not None) - chart["headcount"][i]
        if diff:
            deltas[name] = diff
    expected = {"Allied Health": 6, "Public Health": 3} if year == "2024" else {}
    check(deltas == expected, (year, "school-level discrepancies"))
    fte, hc, credit, ug, grad, special = chart["printed_totals"]
    check(sum(chart["all_full_part"]) == ug + grad + special == hc + sum(deltas.values()),
          (year, "pp.13, 15, 19"))
    return {"term": "Fall " + year, "schools": len(SCHOOLS),
            "reported_undergraduate_units": sum(v is not None for v in chart["undergraduate_degree"]),
            "undergraduate_degree": ug, "graduate_degree": grad, "special_non_degree": special,
            "all_student_fte": fte, "all_headcount_p13": hc, "all_headcount_by_load_p19": ug + grad + special,
            "level_minus_p13": sum(deltas.values()), "all_credit_hours_p14": credit,
            "credit_hours_rows_minus_total": int(differences[2])}


def validate(data):
    f, src = data["facts"], data["sources"]["report"]
    check(data["school_id"] == "emory.edu" and src["url"] == URL and src["observed_sha256"] == RAW
          and src["selected_sha256"] == digest(f), "Report provenance")
    check(f["schools"] == SCHOOLS and list(f["pages"].items()) == list(PAGES.items())
          and f["service_labels"] == SERVICES and set(f["years"]) == set(CHARTS), "Report labels")
    stats = []
    for yr in sorted(CHARTS):
        values = f["years"][yr]
        stats.append(_summary(yr, values))
        check(digest(values) == digest(CHARTS[yr]), (yr, "pinned chart values"))
        stats.append({"term": f"AY {yr}-{str(int(yr) + 1)[2:]}",
                      **dict(zip(SERVICES, values["annual_services"], strict=True))})
    return stats


def rows():
    """One school per fall. Each measure has its own source page. No totals or annual flows."""
    data = read(FILE)
    validate(data)
    for yr, values in data["facts"]["years"].items():
        for i, name in enumerate(SCHOOLS):
            cols = {k: values[k][i] for k in PAGES}
            residual = sum(cols[k] for k in ("undergraduate_degree", "graduate_degree", "special_non_degree")
                           if cols[k] is not None) - cols["headcount"]
            yield {"term": "Fall " + yr, "school": name, **cols,
                   "reported_levels_minus_headcount": residual, "pages": PAGES.copy(), "url": URL}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "emory_enrollment_and_service_v1", FILE,
                        "report_scope_conflicts_no_joint_requests_or_teacher_hours")


if __name__ == "__main__":
    cli(FILE, validate, collect)
