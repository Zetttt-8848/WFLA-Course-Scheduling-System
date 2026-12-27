"""Cross-tabulations, exclusions, explicit residuals and checks on proxy statistics."""
from __future__ import annotations

from collections import Counter
import re

from ...campus.runner import read
from ...campus.schema import check
from ...census import mit
from .collect import HISTORY, ROOT, SETTINGS, STAFF, url


def total(values):
    data = [v for v in values if v is not None]
    check(all(type(v) is int and v>=0 for v in data),"Invalid headcount")
    return sum(data) if data else None


def family(name,year):
    # In 2017 each administrative half can have a separate Course suffix.
    # This is a split of one institutional program, not two student groups.
    if year == 2017:
        name = re.sub(r" \(Course \d+\)$","",name)
    return mit.family(name)


def academic(item):
    p, s, c = item["primary"], item["secondary"], item["check"]
    year = item["year"]
    check(item["school_id"] == "mit.edu", "Wrong institution")
    for k,meta in item["sources"].items():
        check(meta["url"] == url(year,k) and meta["table"]==1 and meta["rows"]>40
              and re.fullmatch("[0-9a-f]{64}",meta["normalized_table_sha256"]),"Wrong source table")
    check(set(item["sources"]) == mit.PATHS.keys(), "Annual table absent")
    students = [p["total"],p["graduates"],p["students_total"]]
    check(students == SETTINGS["all_rows"][str(year)] and sum(students[:2])==students[2]
          and total(p["graduate_parts"])==p["graduates"],"Registrar campus reconciliation")
    check(c["totals"] == [p["total"],s["total"],p["total"]+s["total"]],
          "Secondary records counted as people")
    check(p["total"]==total(p["by_year"].values())+p["special"] and
          s["total"]==total(s["by_year"].values()),"Special or second-major discrepancy")
    mapped = {}
    for record in c["fragments"]:
        pair = mapped.setdefault(record["code"],[None,None])
        a,b,t = [record[k] for k in ("primary","secondary","total")]
        check(t is not None and (a or 0)+(b or 0)==t, "Misread major fragment")
        for i,n in enumerate([a,b]):
            if n is not None:
                check(n>=0 and (n*2).is_integer() if type(n) is float else type(n) is int and n>=0,
                      "Not a whole or half count")
                pair[i] = (pair[i] or 0)+n
    check(mapped == c["program_totals"], "Split administrative rows do not add up")
    deviations = {}
    for index,kind in enumerate(("primary","secondary")):
        part = item[kind]
        table = part["programs"]
        seen = set()
        observed, expected = Counter(),Counter()
        for row in table:
            code = row["code"]
            check(code not in seen and row["school"] and all(x["school"] and
                  x["source_row"] != row["source_row"] for x in row["duplicate_rows"]),"Unresolved program")
            seen.add(code)
            check(tuple(row["by_year"])==mit.YEARS[kind] and total(row["by_year"].values())==row["total"]
                  and all(row["by_year"][k] is None for k in row["blank_years"]), "Program subtotal")
            observed[family(code,year)] += row["total"]
        for key in mit.YEARS[kind]:
            values = [row["by_year"][key] for row in table]
            if key=="2" and kind=="primary":
                values.append(p["undesignated_sophomores"])
            check(total(values)==part["by_year"][key], "Standing reconciliation failed")
        for code,pair in mapped.items():
            if pair[index] is not None:
                expected[family(code,year)] += pair[index]
        amount = part["total"]
        if kind == "primary":
            amount -= p["special"]+p["by_year"]["1"]+p["undesignated_sophomores"]
        check(amount == sum(expected.values()) == sum(observed.values()), "Program count total differs")
        delta = {key:observed[key]-expected[key] for key in sorted(expected.keys()|observed.keys())
                 if expected[key]!=observed[key]}
        # Preserve both observations. Do not allocate a year of study to a guessed program.
        if delta:
            deviations[kind] = delta
    expected = {2021:{"primary":{"XXI-M":1,"XXI-M2":-1}},
                2022:{"secondary":{"I-ENG":1,"X-ENG":-1}}}.get(year,{})
    check(deviations==expected, "Unexpected program residual, inspect each official table")
    return dict(year=year,undergraduates=p["total"],graduates=p["graduates"],headcount=p["students_total"],
                first=p["by_year"]["1"],standing=p["by_year"],special=p["special"],
                undeclared_year2=p["undesignated_sophomores"],second_majors=s["total"],
                program_rows={k:len(item[k]["programs"]) for k in mit.YEARS},
                excluded_copies={k:sum(len(v["duplicate_rows"]) for v in item[k]["programs"])
                                 for k in mit.YEARS}, published_entries=c["totals"][2],
                standing_less_major_table=deviations)


def teaching(item,*,web=False):
    schools, staff = item["schools"],item["staff"]
    check(len(schools)==len(staff)==7 and total(staff[:-1]) == staff[-1]
          and total(staff[:3])==item["faculty"] and item["teaching_hours"] is None
          and item["verified_teaching_undergraduates"] is None,"Staff type mismatch")
    if web:
        check(item["month"]=="2025-10" and item["overlap_by_unit"]==[146,3,7,None,1,2,None],
              "Whole college overlaps across five schools")
        shared = total(item["overlap_by_unit"])
        check(shared==schools[3],"Unclear 2025 affiliation")
    else:
        check(item["edition"]==item["year"]+1 and item["url"].startswith("https://facts.mit.edu/")
              and re.fullmatch("[0-9a-f]{64}",item["sha256"]),"Publication mismatch")
        shared = item["engineering_computing_overlap"]
        check((item["year"]<2020 and schools[3] is None and shared is None)
              or (item["year"]>=2020 and 0<shared<=min(schools[0],schools[3])),
              "Unrecognized faculty overlap")
    gross = total(schools)
    check(gross-(shared or 0)==item["faculty"],"School counts duplicate or omit a person")
    return dict(affiliations=gross,reported_shared=shared,faculty=item["faculty"],staff=staff[-1])


def singleton_bounds(n,d):
    """Singleton sets. With D sets, N people and S singleton sets, N >= S + 2(D-S)."""
    check(type(n) is int and type(d) is int and 0<d<=n,"Wrong distinct count")
    return [max(0,2*d-n),d if d==n else d-1]


def assignment_interval(n,m,absent):
    """Bounds for an illustration with m required items for each of n people."""
    check(all(type(x) is int for x in (n,m,absent)) and n>0 and m>0 and 0<=absent<=m*n,
          "Invalid course counts")
    return [max(0,n-absent),n-(absent+m-1)//m]


def reconcile_extra(inputs=SETTINGS):
    iso = inputs["iso_rows"]
    target = iso["Total"]
    check(all(sum(x[:3])==x[3] for x in iso.values()) and
          [sum(v[k] for key,v in iso.items() if key!="Total") for k in range(4)]==target,
          "International office composition doesn't reconcile")
    compare = [iso[k][3]+iso[s][3] for k,s in (("Undergraduate","Special UG"),("Graduate","Special G"))]
    campus = inputs["all_rows"]["2019"]
    discrepancy = [a-b for a,b in zip(compare,campus[:2],strict=True)]
    check(sum(compare)==target[3]-iso["Exchange/Visiting"][3] and discrepancy==[11,6],
          "ISO comparison changed")
    paper = inputs["paper"]
    check(len(paper["table3"])==6 and inputs["adopted_terms"]==2 and inputs["pass_95"] is None,
          "Policy universe changed")
    pairs=set()
    for terms,label,campus,remote,miss,minutes,gap in paper["table3"]:
        pairs.add((terms,label))
        check(campus+remote+miss==100 and min(campus,remote,miss,minutes)>=0 and
              (gap is None or minutes==720),"Table 3 transcription check")
    check(pairs=={(t,k) for t in (2,3) for k in ("year","major_year","flexible")},"Missing comparison")
    return dict(iso_counts_with_special=compare, difference=discrepancy,
                singleton_bounds={k:singleton_bounds(paper[k]["people"],paper[k]["distinct_sets"])
                                  for k in ("term_planning","sloan")})


def verification(data):
    check([item["year"] for item in data]==SETTINGS["terms"]==list(range(2017,2024)),
          "Check chronology")
    staffing = STAFF["rows"]
    check([item["year"] for item in staffing]==list(range(2017,2025)), "Missing edition")
    counts = {item["year"]:teaching(item) for item in staffing}
    counts[2025] = teaching(STAFF["current_html"],web=True)
    historical=read(ROOT.parents[1]/"census"/"faculty_detail"/"mit.edu.json")
    for item in staffing[-3:]:
        term = str(item["year"])+"-10"
        old = historical["facts"][term]
        check(old["school_counts"]==item["schools"] and old["instructional_staff"]==item["staff"]
              and old["reported_professors"]==item["faculty"] and
              historical["sources"][term]["url"]==item["url"], "Different prior PDF transcription")
    later=mit.read("mit_enrollment.json")
    for item in later:
        y = item["term"].split()[1]
        p = item["primary"]
        check([p["total"],p["graduates"],p["students_total"]]==SETTINGS["all_rows"][y],
              "A more recent Registrar snapshot no longer agrees")
    return dict(academic=[academic(row) for row in data], faculty=counts,extra=reconcile_extra())


def progress_rows():
    verified = verification(read(HISTORY))
    for line in verified["academic"]:
        y = line["year"]
        yield dict(school_id="mit.edu",term=f"{y}-fall",scenario_id="historical_standing_and_majors",
                   run_id="mit-historical-series-1",evidence_type="real_partial",
                   coverage=line, N=None,K=None,hard_violations=None,pass_95=None,status="reference_only",
                   artifact_path="university/provenance/mit_calendar/observed.json",
                   blocker="standing_and_second_major_tabs_no_linked_course_requests_or_eligibility")
    for y in range(2017,2025):
        yield dict(school_id="mit.edu",term=f"{y}-fall",scenario_id="verified_october_faculty_series",
                   run_id="mit-historical-staff-1",evidence_type="real_partial",N=None,K=None,
                   hard_violations=None,pass_95=None,status="reference_only",coverage=verified["faculty"][y],
                   artifact_path="university/provenance/mit_calendar/staff.json",
                   blocker="headcount_only_unknown_teaching_permissions_and_appointments")
    yield dict(school_id="mit.edu",term="2019-fall",scenario_id="composition_margins_and_calendar_proxies",
               run_id="mit-historical-differences-1",evidence_type="real_partial",N=None,K=None,
               hard_violations=None,pass_95=None,status="reference_only",coverage=verified["extra"],
               artifact_path="university/provenance/mit_calendar/README.md",
               blocker="iso_scope_unresolved_and_distinct_historical_baskets_are_proxy_statistics")
