"""Read the first published MIT Registrar table for each fall, without retaining source HTML."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from ...census import mit
from ...campus.protocol import digest
from ...campus.runner import read
from ...campus.schema import check

ROOT = Path(__file__).parent
SETTINGS = read(ROOT/"sources.json")
STAFF = read(ROOT/"staff.json")
HISTORY = ROOT/"observed.json"


def url(year,kind):
    if year == 2023 and kind == "secondary":
        return mit.url(year,kind).replace("/2023-", "/enrollment-second-major-2023-")
    return mit.url(year,kind)


def get(cache,filename,link,*,online=False,sha=None):
    target = cache/filename
    if not target.exists():
        check(online, "Need the named local source or opt into the public source replay")
        parts = urlsplit(link)
        check(parts.scheme == "https" and parts.hostname in
              ("registrar.mit.edu","iso.mit.edu","facts.mit.edu","adelarue.github.io"),
              "Unrecognized institutional or author source")
        request = Request(link,headers={"User-Agent":"WFLA-public-academic-tables/1"})
        with urlopen(request,timeout=40) as stream:
            final = urlsplit(stream.geturl())
            check(final.scheme=="https" and final.hostname==parts.hostname,"Unexpected source redirect")
            data = stream.read(32_000_000)
        check(0<len(data)<32_000_000,"Unexpected download size")
        if sha is not None:
            check(sha256(data).hexdigest()==sha, "Different PDF. Preserve the prior document.")
        cache.mkdir(exist_ok=True,parents=True)
        with target.open("xb") as handle:
            handle.write(data)
        sleep(.8)
    raw = target.read_bytes()
    if sha is not None:
        check(sha256(raw).hexdigest()==sha, "Source bytes changed")
    return raw


def section(table,year,kind):
    """Exclude trailing footnotes. Preserve column positions and source row numbers."""
    stop, = [i for i,r in enumerate(table,1) if r and r[0]=="Grand Total"]
    work = []
    for r in table[:stop]:
        fields = [r[0]] + [v or "-" for v in r[1:]]
        if kind=="secondary" and year==2017 and "School" in r[0]:
            fields[0] = "Total" if r[0].endswith(" Total") else r[0].upper()
        work.append(fields)
    if kind=="check":
        output = mit.totals_only(work)
        components = []
        for n,row in enumerate(work,1):
            if not row[0] or "," not in row[0] or row[0].isupper():
                continue
            _,code = mit.program(row[0])
            p,s,total = map(mit.amount,row[1:4])
            components.append(dict(source_row=n, code=code, primary=p, secondary=s, total=total))
        output["fragments"] = components
        return output
    measured = mit.primary_or_secondary(work,kind)
    for record in measured["programs"]:
        original = table[record["source_row"]-1]
        width = len(mit.YEARS[kind])
        record["blank_years"] = [k for k,v in zip(mit.YEARS[kind],original[1:1+width],strict=True) if v==""]
        check(record["school"],"Unknown school heading")
    if kind=="primary":
        (i,special), = [(i,r) for i,r in enumerate(work,1) if r[0].startswith("Special Undergraduates")]
        check(all(x=="-" for x in special[1:5]),"Special student standing changed")
        measured["special"] = mit.amount(special[5])
        measured["special_source_row"] = i
        measured["graduate_parts"] = list(map(mit.amount,work[-1][6:10]))
    return measured


def history(cache,*,online=False):
    output = []
    for year in SETTINGS["terms"]:
        item = dict(school_id="mit.edu",year=year,sources={})
        for kind in mit.PATHS:
            link = url(year,kind)
            raw = get(cache,f"{year}-{kind}.html",link,online=online)
            table = mit.parse_html(raw,year)
            item[kind] = section(table,year,kind)
            item["sources"][kind] = dict(url=link,table=1,rows=len(table),
                                         normalized_table_sha256=digest(table))
        output.append(item)
    return output


def table_one(blob):
    parser = mit.FirstTable()
    parser.feed(blob.decode("utf8"))
    return parser.rows


def ancillary(cache,*,online=False):
    """Compare the independent official annual series."""
    rows = table_one(get(cache,"all.html",SETTINGS["all"],online=online))
    for y,cells in SETTINGS["all_rows"].items():
        entry, = [r for r in rows if r and r[0] == f"{y}-{int(y)+1}"]
        check(list(map(mit.amount,entry[1:4]))==cells, "Registrar total changed")
    return True


def composition(cache,*,online=False):
    """Compare the separate ISO composition table when available."""
    groups = table_one(get(cache,"iso.html",SETTINGS["iso_url"],online=online))
    named = {v[0].replace("–","").replace("  "," "):v[1:5] for v in groups if v and len(v)>=5}
    for label,expected in SETTINGS["iso_rows"].items():
        check(list(map(mit.amount,named[label]))==expected,"ISO enrollment changed")
    return True


def pdf_tables(cache,*,online=False):
    """Additional local replay. PDF parsing is never required for offline checks."""
    import pymupdf
    import re

    def page(doc, number):
        text = doc[number-1].get_text()
        return " ".join(text.replace("\u00ad","").split())

    def number(line,pattern):
        matches = re.findall(pattern,line)
        check(len(matches)==1,"No unique source label "+pattern)
        return int(matches[0].replace(",",""))

    count = r"(\d[\d,]*)"
    for item in STAFF["rows"]:
        pdf = get(cache, f'facts{item["edition"]}.pdf',item["url"],online=online,sha=item["sha256"])
        with pymupdf.open(stream=pdf,filetype="pdf") as doc:
            p = item["pages"]
            head = page(doc,p["professors"])
            staff = page(doc,p["staff"]).split("Postdoctoral Scholars",1)[0]
            schools = page(doc,p["units"])
            staff = re.split(r"(?:Teaching|Instructional) Staff(?:, October \d{4})? Category Number",staff)[-1]
            faculty = number(head,count+r" Faculty \(professors of all ranks\)")
            check(faculty==item["faculty"], "Faculty heading changed")
            for name,expected in zip(STAFF["staff_names"],item["staff"],strict=True):
                check(number(staff,r"\b"+re.escape(name)+" "+count)==expected, "Instructional role changed")
            if item["year"]>=2020:
                schools = schools.split("Distribution of Faculty",1)[1].split("Instructional Staff",1)[0]
                schools = schools.replace("One-hundred thirty-nine","139")
                check("included in both counts" in schools and
                      number(schools,count+" faculty shared between")==item["engineering_computing_overlap"],
                      "Department overlap no longer agrees")
            for name,expected in zip(STAFF["school_names"],item["schools"],strict=True):
                if expected is not None:
                    check(number(schools,re.escape(name)+" "+count)==expected,"Unit count changed")
    source = SETTINGS["paper"]
    pdf = get(cache,"scheduling.pdf",source["file"],online=online,sha=source["pdf_sha256"])
    with pymupdf.open(stream=pdf,filetype="pdf") as doc:
        check(len(doc)==source["pdf_pages"],"Unrecognized manuscript")
        text = page(doc,18)
        check(all(f"{v:,}" in text for v in (4287,620,4054,1455,114,115,26,763)) and
              all(x in text for x in ("6.57","3.40","19.46","5.33")), "Published study summary changed")
        results = page(doc,22)
        for terms,label,a,b,c,minutes,_ in source["table3"]:
            group = {"year":"Year","major_year":"Major-Year","flexible":"Flexible"}[label]
            check(f"{terms} {group} {a}% {b}% {c}% {minutes}" in results,"Calendar policy changed")
