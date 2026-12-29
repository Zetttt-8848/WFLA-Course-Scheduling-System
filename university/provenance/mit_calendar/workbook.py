"""One public workbook index for MIT's two generations of primary sources."""
from __future__ import annotations

import argparse
from pathlib import Path

from ...campus.runner import save
from .collect import read, HISTORY, STAFF, SETTINGS, ROOT, check, mit
from .review import verification, total


def derive():
    old = read(HISTORY)
    verified = verification(old)
    later = mit.read("mit_enrollment.json")
    mit.validate(later)
    combined = [*old,*later]
    annual, majors, entries, headcounts, sources = [],[],[],[],[]
    stamps = {}
    def source(key,label,url,locator,unit,when,sha=None):
        check(key not in stamps and url.startswith("https://"),"Duplicate or nonpublic source")
        stamps[key]=url
        sources.append([key,label,locator,unit,when,url,sha])

    source("Totals","MIT Registrar","https://registrar.mit.edu/stats-reports/enrollment-statistics-year/all",
           "All years, first table, 2017–18 through 2026–27",
           "People at fall census",SETTINGS["extracted_utc"])
    for y,item in enumerate(combined,2017):
        p,s,c = (item[k] for k in ("primary","secondary","check"))
        when=item.get("extracted_utc",SETTINGS["extracted_utc"])
        check(y==item.get("year",y) and item.get("term","Fall "+str(y))=="Fall "+str(y),"Wrong timestamp")
        for kind,prefix in (("primary","P"),("secondary","S"),("check","M")):
            info=item["sources"][kind]
            key=prefix+str(y)
            source(key,"MIT Registrar",info["url"],f"Fall {y}, table 1, {kind}",
                   {"primary":"Primary, people","secondary":"Second major entries",
                    "check":"Major entries including shared fractions"}[kind],
                   when, info.get("normalized_table_sha256",info.get("table_sha256")))
            if kind=="check":
                for code,(a,b) in sorted(c["program_totals"].items()):
                    entries.append([y,code,a,b,key])
                continue
            for r in item[kind]["programs"]:
                co=r["duplicate_rows"]
                check(len(co)<=1,"Unexpected number of cross-listed copies")
                majors.append([y,kind,r["code"],r["title"],r["school"],r["total"],
                               *(r["by_year"].get(str(v)) for v in range(2,6)),
                               key,r["source_row"],co[0]["school"] if co else None,
                               co[0]["source_row"] if co else None,
                               ", ".join(r.get("blank_years",[])) or None])
        check([p["total"],p["graduates"],p["students_total"]]==SETTINGS["all_rows"][str(y)],
              "Campus totals differ")
        annual.append([y,p["total"],p["graduates"],p["students_total"],s["total"],c["totals"][2],
                       *(p["by_year"][str(k)] for k in range(1,6)),p.get("special"),
                       p["undesignated_sophomores"],"P"+str(y),"S"+str(y),"M"+str(y)])
    for r in [*STAFF["rows"],STAFF["current_html"]]:
        y = r.get("year",2025)
        key = "F"+str(y)
        pages = tuple(sorted(set(r.get("pages", {}).values())))
        file = ("MIT Facts "+str(r["edition"])+", PDF pages "+", ".join(map(str,pages))
                if pages else "Website, Faculty and Instructional staff")
        source(key,"MIT Facts",r["url"],file,"Headcounts and affiliations",SETTINGS["extracted_utc"],
               r.get("sha256"))
        t=verified["faculty"][y]
        headcounts.append([y,r["faculty"],*r["staff"],*r["schools"],t["reported_shared"],key])
    source("ISO","International Students Office",SETTINGS["iso_url"],
           "2019–20, Student Body Composition. Indexed version. Live file returned 403.",
           "People by degree level",SETTINGS["extracted_utc"])
    paper=SETTINGS["paper"]
    source("Study","Barnhart et al.",paper["file"],
           "Section 3.1 pp. 17–18, Table 3 p. 22. "+paper["doi"],
           "Student-course requirements",paper["checked_utc"],paper["pdf_sha256"])
    for k in ("june","july"):
        source(k.title(),"MIT News",SETTINGS["news_"+k],"2020 announcement",
               "Calendar policy",SETTINGS["extracted_utc"])
    check(len(annual)==10 and len(headcounts)==9 and len(sources)==44,"Missing source")
    for row in annual:
        y,n,grad,people,doubles,m,*_=row
        check(total(row[6:12])==n and n+grad==people and n+doubles==m,"Annual census")
        for i,role in enumerate(("primary","secondary")):
            details=[x for x in majors if x[:2]==[y,role]]
            target = n-row[6]-(row[11] or 0)-row[12] if i==0 else doubles
            check(sum(x[5] for x in details)==target==sum(
                (x[2+i] or 0) for x in entries if x[0]==y), "Major counts")
    return dict(years=annual, programs=majors, entries=entries, faculty=headcounts, sources=sources,
                roles=STAFF["staff_names"], schools=STAFF["school_names"],
                policy=paper["table3"],iso=[[k,*a] for k,a in SETTINGS["iso_rows"].items()])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    args=cli.parse_args()
    index=derive()
    if args.out:
        check(not args.out.exists(),"Use a new workbook input location")
        save(args.out,index)
    print({k:len(v) for k,v in index.items()})


if __name__=="__main__":
    main()
