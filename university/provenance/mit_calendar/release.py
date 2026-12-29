"""Offline source links and independent verification of the MIT workbook.

Only hyperlink relationships and ZIP metadata are added to the Artifact Tool
export. Values and cached answers must already be correct when they arrive.
"""
from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from string import ascii_uppercase as COL
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from ..atlas_book import _annotate, require, R
from .workbook import derive

RELEASE = Path(__file__).with_name("mit.xlsx")
NAMES = ("Enrollment","Programs","Major counts","Faculty","Affiliations",
         "Composition","Calendar","Sources","Notes")
PANES = ("B5","D5","C5","B5","B5","B5","C5","B5","B5")
TABLES = ("A4:W14","A4:O912","A4:E558","A4:L13","A4:M13","A4:G10","A4:I10","A4:G48","A4:D21")
# Reviewed instructions, warnings, headers and field guide. The measured data
# and formulas have their own independent, cell-by-cell comparisons below.
GUIDE = "4e032499c512b0237aea20c5bd51e9a5f4d1ffb797c0e33c6046c8bcab931409"


def _parts(payload):
    basic = {"xl/workbook.xml","xl/styles.xml","xl/theme/theme1.xml","xl/sharedStrings.xml",
             "_rels/.rels","xl/_rels/workbook.xml.rels","[Content_Types].xml"}
    for n in range(1,10):
        basic.update({f"xl/worksheets/sheet{n}.xml",f"xl/worksheets/_rels/sheet{n}.xml.rels",
                      f"xl/tables/table{n}.xml"})
    with ZipFile(BytesIO(payload)) as z:
        require(len(z.namelist())==len(basic) and set(z.namelist())==basic,"Unexpected workbook part")
        return {p:z.read(p) for p in sorted(basic)}


def expected(d):
    """Evaluate each arithmetic assertion from the frozen evidence, without Excel."""
    cells,expr,links = ([{} for _ in NAMES] for _ in range(3))
    sources = {row[0]:row[5] for row in d["sources"]}
    require(len(sources)==44,"Source key collision")

    def row(tab, n, items, linked=""):
        for c, value in zip(COL, items):
            addr = f"{c}{n}"
            if isinstance(value,tuple):
                expr[tab][addr],value = value
            if value is not None:
                cells[tab][addr] = value
            if c in linked:
                links[tab][addr] = sources[value]

    for n,r in enumerate(d["years"],5):
        year,ug,grad,every,second,broad = r[:6]
        declared = ug - r[6] - (r[11] or 0) - r[12]
        records = [x for x in d["programs"] if x[0]==year]
        counts = [x for x in d["entries"] if x[0]==year]
        diffs = [(f"=SUM(G{n}:L{n})-B{n}",sum(x for x in r[6:12] if x is not None)-ug),
                 (f"=B{n}+C{n}-D{n}",ug+grad-every),(f"=B{n}+E{n}-F{n}",ug+second-broad)]
        for kind in ("programs","entries"):
            for j,(role,target) in enumerate([("primary",declared),("secondary",second)]):
                tail = f"-E{n}" if j else f"-B{n}+G{n}+SUM(L{n}:M{n})"
                if kind=="programs":
                    f = f"=SUMIF('Programs'!$K$5:$K$912,${'NO'[j]}{n},'Programs'!$F$5:$F$912)"
                    subtotal = sum(x[5] for x in records if x[1]==role)
                else:
                    f = f"=SUMIF('Major counts'!$A$5:$A$558,$A{n},'Major counts'!${'CD'[j]}$5:${'CD'[j]}$558)"
                    subtotal = sum(x[j+2] for x in counts if x[j+2] is not None)
                diffs.append((f+tail,subtotal-target))
        require(all(x[1]==0 for x in diffs),f"Annual difference in {year}")
        row(0,n,[*r,*diffs],"NOP")
    for n,r in enumerate(d["programs"],5):
        row(1,n,r,"K")
    for n,r in enumerate(d["entries"],5):
        row(2,n,r,"E")

    for n,r in enumerate(d["faculty"],5):
        ranks=sum(r[2:5])
        roles=sum(r[2:8])
        affiliations=sum(x for x in r[9:16] if x is not None)
        adjusted=affiliations-(r[16] or 0)
        require(ranks==r[1]==adjusted and roles==r[8],"Faculty mismatch")
        row(3,n,[*r[:9],r[17],(f"=SUM(C{n}:E{n})-B{n}",ranks-r[1]),
                 (f"=SUM(C{n}:H{n})-I{n}",roles-r[8])],"J")
        row(4,n,[r[0],*r[9:],(f"=SUM(B{n}:H{n})",affiliations),
                 (f"=K{n}-SUM(I{n})",adjusted),
                 (f"=L{n}-SUMIF('Faculty'!$A$5:$A$13,$A{n},'Faculty'!$B$5:$B$13)",adjusted-r[1])],"J")

    iso = {r[0]:r[4] for r in d["iso"]}
    for n,r in enumerate(d["iso"],5):
        row(5,n,[*r,"ISO",(f"=SUM(B{n}:D{n})-E{n}",sum(r[1:4])-r[4])],"F")
    lookup = next(r for r in d["years"] if r[0]==2019)
    for j,(label,base,other,sign) in enumerate([
            ("Undergraduate","Undergraduate","Special UG","+"),
            ("Graduate","Graduate","Special G","+"),
            ("All levels","Total","Exchange/Visiting","-")]):
        n = 14+j
        number=iso[base]+(iso[other] if sign=="+" else -iso[other])
        official=lookup[j+1]
        v=COL[j+1]
        row(5,n,[label,base,other,2019,
            (f"=SUMIF($A$5:$A$10,$B{n},$E$5:$E$10){sign}SUMIF($A$5:$A$10,$C{n},$E$5:$E$10)",number),
            (f"=SUMIF('Enrollment'!$A$5:$A$14,$D{n},'Enrollment'!${v}$5:${v}$14)",official),
            (f"=E{n}-F{n}",number-official)])
    labels={"flexible":"Flexible","major_year":"Major and year","year":"Year"}
    for n,(terms,kind,local,away,missing,minutes,gap) in enumerate(d["policy"],5):
        require(local+away+missing==100,"Requirement shares")
        row(6,n,[terms,labels[kind],local/100,away/100,missing/100,minutes,None if gap is None else gap/100,
                 "Study",(f"=SUM(C{n}:E{n})",1)],"H")
    for n,r in enumerate(d["sources"],5):
        row(7,n,[*r[:4],datetime.fromisoformat(r[4]),*r[5:]])
        links[7]["F"+str(n)]=r[5]
    for n,key in enumerate(("Totals","P2019","M2019","Totals","P2020","S2018","M2020","M2021","M2022",
                           "F2017","F2025","F2020","F2025","ISO","Study","July","June"),5):
        links[8]["D"+str(n)]=sources[key]
    return cells,expr,links


def audit(payload, *, design=False):
    """Reject changed denominators, gaps, missing fields, formulas, views or links."""
    from openpyxl import load_workbook

    pieces = _parts(payload)
    cells, expr, destinations = expected(derive())
    clean = load_workbook(BytesIO(payload))
    data = load_workbook(BytesIO(payload), data_only=True)
    require(tuple(clean.sheetnames)==NAMES and not clean.defined_names, "Wrong sheet list or named range")
    static=[{} for _ in NAMES]
    for i,s in enumerate(clean):
        require(s.sheet_state=="visible" and s.sheet_view.showGridLines is False and
                s.freeze_panes == PANES[i] and not s.merged_cells,"Unexpected view "+s.title)
        require(not any(r.hidden for r in s.row_dimensions.values()) and
                not any(c.hidden for c in s.column_dimensions.values()),"Hidden record")
        require([(t.ref, t.autoFilter.ref if t.autoFilter else None) for t in s.tables.values()]
                == [(TABLES[i],TABLES[i])],"Missing table or filter")
        values, formulas, links = {},{},{}
        for rec in s.iter_rows():
            for c in rec:
                p=c.coordinate
                require(c.data_type!="e" and not c.comment,"Cell error or hidden comment")
                if c.hyperlink:
                    links[p]=c.hyperlink.target
                if c.data_type=="f":
                    formulas[p]=c.value
                if c.value is None:
                    continue
                require(c.data_type!="b","A Boolean cannot replace a count")
                if c.row<=4 or i==8 or (i==5 and c.row in (12,13)) or (i==6 and c.row>11):
                    static[i][p]=c.value
                else:
                    values[p]=data[s.title][p].value
                if isinstance(cells[i].get(p),datetime):
                    require(c.is_date and c.number_format=="yyyy-mm-dd","Expected review date")
                if i==6 and c.column_letter in "CDEGI" and c.row in range(5,11):
                    require("%" in c.number_format,"Missing percent unit")
        for group,got,want in (("values",values,cells[i]),("formula",formulas,expr[i]),
                               ("links",links,{} if design else destinations[i])):
            if got!=want:
                different=sorted(k for k in got.keys()|want.keys() if k not in got or k not in want
                                 or got[k]!=want[k])
                raise ValueError(f"Different {group} on {s.title} at {different[:4]}")
    require(sha256(json.dumps(static,ensure_ascii=False,sort_keys=True).encode()).hexdigest()==GUIDE,
            "Source notes, warnings or labels changed")
    actual=[]
    for path,content in pieces.items():
        if path.endswith(".rels"):
            for rel in ET.fromstring(content):
                if rel.get("TargetMode")=="External":
                    require(rel.get("Type")==R+"/hyperlink","Unsupported external relationship")
                    actual.append(rel.get("Target"))
    require(sorted(actual)==([] if design else sorted(v for group in destinations for v in group.values())),
            "Extra external relationship")
    return dict(sheets=len(NAMES),filters=len(TABLES),cells=sum(map(len,cells))+sum(map(len,static)),
                formulas=sum(map(len,expr)),links=len(actual),urls=len(set(actual)))


def replay(payload, *, design=False):
    audit(payload,design=design)
    files = _parts(payload)
    links = expected(derive())[2]
    for i,group in enumerate(links,1):
        page=f"xl/worksheets/sheet{i}.xml"
        rel=f"xl/worksheets/_rels/sheet{i}.xml.rels"
        xml,rels=ET.fromstring(files[page]),ET.fromstring(files[rel])
        _annotate(xml,rels,group)
        for name,root in ((page,xml),(rel,rels)):
            files[name]=ET.tostring(root,encoding="utf-8",xml_declaration=True)
    output=BytesIO()
    with ZipFile(output,"w") as archive:
        for name,value in sorted(files.items()):
            archive.writestr(ZipInfo(name,date_time=(2026,12,27,0,0,0)),value,compress_type=ZIP_DEFLATED)
    result=output.getvalue()
    audit(result)
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--design",type=Path,help="A fresh MIT design from mit.mjs, before binding URLs")
    cli.add_argument("--out",type=Path,help="Create a separate, audited workbook without overwriting")
    args=cli.parse_args()
    payload=(args.design or RELEASE).read_bytes()
    if args.design or args.out:
        payload=replay(payload,design=bool(args.design))
    print(audit(payload))
    if args.out:
        args.out.parent.mkdir(exist_ok=True,parents=True)
        with args.out.open("xb") as f:
            f.write(payload)


if __name__=="__main__":
    main()
