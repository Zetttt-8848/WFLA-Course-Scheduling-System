"""Boston University engineering stocks, transfer flows and two published cohort margins."""
from __future__ import annotations

import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "bu_engineering.json"
URL = "https://www.bu.edu/eng/files/2022/09/2020-21-UPO-Annual-Report-WEB.pdf"
YEARS = tuple(f"20{i}-{i+1}" for i in range(11, 21))
AXIS = " ".join(y[2:] for y in YEARS)
PROGRAMS = ("Biomedical", "Computer", "Electrical", "Mechanical", "Undeclared")
OTHER = "Aerospace + Manufacturing"
ENTRY = ("Transfer Students", "IUTs from SEP", "IUTs other", "Total to ENG")
LEAVE = ("Withdrawals", "IUTs Out", "Total Out")
CAPACITY_EXAMPLES = ["EK 103", "EK 125", "EK 210", "EK 301", "EK 307"]


def _table(p, title, labels):
    check(title+" Academic Year "+AXIS+" " in p, title)
    s = p.split(title+" Academic Year "+AXIS+" ", 1)[1]
    out = {}
    for label in labels:
        m = re.match(re.escape(label) + r" ((?:\d+ ){10})", s)
        check(m, label)
        out[label] = list(map(int, m[1].split()))
        s = s[m.end():]
    return out


def _bars(page, legend, ticks, count=10):
    suffix = " ".join(map(str, ticks))+" "+AXIS+" "+legend
    matches = re.findall(r"(?<!\S)((?:-?\d+ ){" + str(count) + "})"+re.escape(suffix), page)
    check(len(matches) == 1, legend)
    return list(map(int, matches[0].split()))


def _parse(p):
    for i, text in p.items():
        check(text.startswith(f"Undergraduate Programs Annual Report AY20-21 {i-3} "), "Page identity")
    for i in (14, 15, 16):
        check("BU Institutional Research Fall Mid-Semester I reports for corresponding AY" in p[i], "Fall scope")
    check("during the academic year (Fall and Spring)" in p[11] and
          "Transfers (IUTs) from other schools and colleges within Boston University" in p[11] and
          "Withdrawals include all students who leave the University for all reasons" in p[12], "Flow definitions")
    examples = re.search(r"planning capacity needs for freshmen and sophomore level courses \(e.g. (EK [\d, EK]+)\)", p[11])
    check(examples, "Course examples")
    entry = _table(p[11], "Table 2.2 Transfer Students & IUTs In", ENTRY)
    leave = _table(p[12], "Table 2.3 Withdrawals & IUTS Out", LEAVE)
    chart = _bars(p[11], "Transfer Students and IUTs In Transfer Students IUTs - SEP IUTs - other Figure 2.4",
                  range(0, 121, 20), 22)
    out = _bars(p[12], "Withdrawals and IUTs Out Withdrawals IUTs out of ENG Figure 2.5", range(0, 161, 20), 20)
    net = _bars(p[13], "Net Flow into ENG", range(-20, 71, 10))
    check("80 left the College while 89 entered the College" in p[13], "Final flow")
    all_students = _bars(p[14], "Total Undergraduate Enrollment Figure 3.1", range(1000, 1901, 100))
    bme = _bars(p[15], "Biomedical Engineering Figure 3.2", range(0, 701, 100))
    ece = _bars(p[15], "Electrical and Computer Engineering Computer Electrical Figure 3.3", range(0, 601, 100), 30)
    check("350 students to 343 students" in p[15] and "129 students in AY 20-21 compared to 144" in p[15],
          "ECE series order")
    mechanical = _bars(p[16], "Mechanical Engineering Manufacturing Aerospace Mechanical Figure 3.4",
                       range(0, 701, 100), 12)
    check("Since AY12-13, the Mechanical Engineering Department has only offered the bachelor’s degree in Mechanical"
          in p[16], "Legacy programs")
    undeclared = _bars(p[16], "Undeclared Majors", range(0, 151, 50))
    n = re.search(r"Class of 2021 \((\d+) freshmen; (\d+) seniors\)", p[17])
    dist = re.search(r"((?:\d+% ){9})0% 20% 40% Biomed Comp Elec Mech Undec Class of 2021 Freshmen Seniors", p[17])
    check(n and dist, "Class of 2021")
    pct = [int(v[:-1]) for v in dist[1].split()]
    return {
        "midsemester_I_fig3_1_to_3_5": {
            "Biomedical": bme, "Computer": ece[10:20], "Electrical": ece[:10],
            "ECE total": ece[20:], "Mechanical": mechanical[:10], "first_ay_legacy_labels": mechanical[10:],
            "Undeclared": undeclared, "College of Engineering": all_students},
        "table2_2": entry, "table2_3": leave, "fig2_7_net": net,
        "fig2_4": {"IUTs other": chart[:10], "IUTs from SEP": chart[10:12], "Transfer Students": chart[12:]},
        "fig2_5": {"IUTs Out": out[:10], "Withdrawals": out[10:]},
        "planning_examples": examples[1].split(", "),
        "fig3_6_class_2021": {"Freshmen": {"students": int(n[1]), "pct": dict(zip(PROGRAMS, pct[:5]))},
                             "Seniors": {"students": int(n[2]), "pct": dict(zip(PROGRAMS, pct[5:]+[None]))}}}


def collect():
    import pymupdf
    raw = get(URL)
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        check(len(doc) == 38, "UPO report pages")
        facts = _parse({i: " ".join(doc[i-1].get_text().split()) for i in range(11, 18)})
    return {"school_id": "bu.edu", "years": list(YEARS), "facts": facts,
            "sources": {"upo": source_record(URL, raw, facts)}}


def _programs(f, i):
    s = f["midsemester_I_fig3_1_to_3_5"]
    v = {k: s[k][i] for k in PROGRAMS}
    if i == 0:
        v[OTHER] = sum(s["first_ay_legacy_labels"])
    return v


def _entry(f, i, chart=False):
    x = f["fig2_4" if chart else "table2_2"]
    return {k: x[k][i] if i < len(x[k]) else None for k in ENTRY[:3]}


def validate(d):
    f = d["facts"]
    check(d["school_id"] == "bu.edu" and d["years"] == list(YEARS) and set(d["sources"]) == {"upo"},
          "BU ENG period")
    source = d["sources"]["upo"]
    check(source["url"] == URL and source["selected_sha256"] == digest(f), "UPO source mismatch")
    check(f["planning_examples"] == CAPACITY_EXAMPLES, "Planning examples")
    s = f["midsemester_I_fig3_1_to_3_5"]
    check(set(s) == {*PROGRAMS, "ECE total", "College of Engineering", "first_ay_legacy_labels"} and
          set(f["table2_2"]) == set(ENTRY) and set(f["table2_3"]) == set(LEAVE) and
          set(f["fig2_4"]) == set(ENTRY[:3]) and set(f["fig2_5"]) == set(LEAVE[:2]), "Labels")
    for key in ("midsemester_I_fig3_1_to_3_5", "table2_2", "table2_3", "fig2_4", "fig2_5"):
        for label, v in f[key].items():
            short = label == "first_ay_legacy_labels" or key == "fig2_4" and label == ENTRY[1]
            check(len(v) == (2 if short else 10) and all(type(n) is int and n >= 0 for n in v), "Count")
    check(len(f["fig2_7_net"]) == 10 and all(type(n) is int for n in f["fig2_7_net"]), "Net flow")
    check(s["first_ay_legacy_labels"] == [20, 10] and s["Computer"][-2:] == [350, 343] and
          s["Electrical"][-2:] == [144, 129], "Program identification")
    check(f["fig3_6_class_2021"] == {
        "Freshmen": {"students": 408, "pct": dict(zip(PROGRAMS, [40, 9, 7, 27, 17]))},
        "Seniors": {"students": 453, "pct": dict(zip(PROGRAMS, [32, 25, 9, 34, None]))}}, "Class margins")
    result = []
    for i, y in enumerate(YEARS):
        programs = _programs(f, i)
        check(sum(programs.values()) == s["College of Engineering"][i] and
              programs["Computer"]+programs["Electrical"] == s["ECE total"][i], "Program totals")
        x, g = _entry(f, i), _entry(f, i, True)
        a, b = f["table2_2"][ENTRY[-1]][i], f["table2_3"][LEAVE[-1]][i]
        w, o = (f["table2_3"][label][i] for label in LEAVE[:2])
        check(sum(x.values()) == a and w+o == b and a-b == f["fig2_7_net"][i], "Flows")
        check([f["fig2_5"][k][i] for k in LEAVE[:2]] == [w, o] and
              sum(n for n in g.values() if n is not None) == a, "Flow chart")
        conflict = {k: n-x[k] for k, n in g.items() if n is not None and n != x[k]}
        check(conflict == ({"Transfer Students": 22, "IUTs other": -22} if i == 8 else {}),
              "Chart and table discrepancy")
        result.append({"term": "AY "+y, "fall_eng_students": sum(programs.values()),
                       "fall_undeclared": programs["Undeclared"], "ay_in": a, "ay_out": b, "ay_net": a-b,
                       "ay_internal_in_unambiguous": None if conflict else a-x[ENTRY[0]],
                       "ay_internal_out": o, "entry_breakdown_conflict": bool(conflict),
                       "students_registered_in_example_courses": None})
    return result


def _read(year):
    check(year in YEARS, "No BU ENG year")
    d = read(FILE)
    validate(d)
    return d["facts"], YEARS.index(year)


def rows(year=YEARS[-1]):
    """Fall mid-semester census, (program or legacy group, count). No college subtotals."""
    f, i = _read(year)
    return list(_programs(f, i).items())


def movement(year=YEARS[-1]):
    """Separate academic-year marginal transfers. No imputation of fall-only demand."""
    f, i = _read(year)
    x, g = _entry(f, i), _entry(f, i, True)
    leave = {k: f["table2_3"][k][i] for k in LEAVE[:2]}
    return {"year": year, "in_total": sum(x.values()), "in_table": x, "in_chart": g,
            "in_agreed": {k: n if g[k] is None or g[k] == n else None for k, n in x.items()},
            "out_by_reason": leave, "net": f["fig2_7_net"][i], "fall_only_in": None,
            "planning_examples": f["planning_examples"], "course_demands": None}


def endpoints():
    """Class of 2021, only published percentages and denominators. No flow matrix."""
    return _read(YEARS[-1])[0]["fig3_6_class_2021"]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "bu_eng_program_enrolment_and_annual_transfers", FILE,
                        "one_entry_split_conflict_term_course_and_individual_transitions_unobserved")


if __name__ == "__main__":
    cli(FILE, validate, collect)
