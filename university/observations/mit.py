"""Match MIT Fall 2026 registrar meetings to direct undergraduate catalog level evidence."""
from __future__ import annotations
from collections import Counter,defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import argparse
import json
import re
import time

PDF="https://registrar.mit.edu/sites/default/files/2026-09/Fall2026ClassroomScheduleSeptember29.pdf"
INDEX="https://catalog.mit.edu/subjects/"
RULES="https://catalog.mit.edu/mit/procedures/term-regulations-exam-policies/"
UNITS="https://registrar.mit.edu/faculty-curriculum-support/curriculum-schedule-planning/proposing-subject/calculating-instructional"
HELP="https://student.mit.edu/catalog/help.html"
MATH="https://math.mit.edu/academics/classes.php"
RELEASE=Path(__file__).resolve().parent/"mit-fall"
EDITION="2026-12-20"
H=re.compile(r"^\s*([A-Z0-9]+\.[A-Z0-9]+)\s*\(([^)]*)\)")
S=re.compile(r"^(LEC|LAB|REC|DES|QUIZ|[LRBDZ][0-9]{2})(?: |\.)")
T=r"(?:1[012]|[1-9])(?:\.(?:00|15|30|45))?"
D=r"[MTWRFSU]+"
CID=r"[0-9A-Z]+\.[0-9A-Z]+"
COLS=["course","pdf_page","units","undergrad_source","same_as","meets_with","flags","sections"]
PARTS=["code","page","line","room","status","slots","explicit_first","explicit_last","inferred_length"]
SLOTS=["days","begin","finish","class_begin","class_finish"]


def _get(path,url,allow_fetch):
    if not path.exists():
        if not allow_fetch:
            raise FileNotFoundError(path.name)
        path.parent.mkdir(exist_ok=True,parents=True)
        for attempt in range(3):
            try:
                with urlopen(url,timeout=25) as response:
                    raw=response.read()
                if not raw.startswith(b"%PDF") and b"<html" not in raw.lower():
                    raise ValueError("Unexpected content type")
                path.write_bytes(raw)
                time.sleep(.65)
                break
            except OSError:
                if attempt==2:
                    raise
                time.sleep(1.5+attempt)
    return path.read_bytes()


def subjects(cache,fetch,sources):
    from bs4 import BeautifulSoup
    index=_get(cache/"subjects.html",INDEX,fetch)
    sources["index"]=dict(url=INDEX,sha256=sha256(index).hexdigest(),locator="Subject listing index")
    keys=sorted({a["href"].split("/")[2] for a in BeautifulSoup(index,"lxml").select("a[href]")
                 if re.fullmatch("/subjects/[0-9a-z]+/",a["href"])})
    levels=defaultdict(set)
    confirmed=defaultdict(list)
    for key in keys:
        page=INDEX+key+"/"
        raw=_get(cache/"subjects"/(key+".html"),page,fetch)
        html=BeautifulSoup(raw,"lxml")
        blocks=html.select(".courseblock")
        if not blocks:
            raise ValueError("Catalog structure changed")
        sources[key]=dict(url=page,sha256=sha256(raw).hexdigest(),
                          locator="courseblocktitle + courseblockterms, exact single ID and explicit U",blocks=len(blocks))
        for ix,row in enumerate(blocks,1):
            name=row.select_one(".courseblocktitle")
            period=row.select_one(".courseblockterms")
            if name is None or period is None:
                continue
            cid=name.get_text(" ",strip=True).split()[0].removesuffix("[J]")
            if not re.fullmatch(CID,cid):
                continue
            term=period.get_text(" ",strip=True)
            level=term[:1] if re.match(r"^[UG]\s*\(",term) else "dated_or_other"
            levels[cid].add(level)
            if level=="U":
                confirmed[cid].append([key,ix,"Fall" in term])
    return levels,confirmed


def _clock(minutes):
    if not 0<=minutes<=1439:
        raise ValueError("Outside day")
    return f"{minutes//60:02}:{minutes%60:02}"


def _number(token,eve=False):
    h,_,m=token.partition(".")
    hour=int(h)
    return (hour+12*(hour<8 or eve and hour!=12))*60+int(m or "0")


def decode(s):
    """Conservative interpretation of recurring daytime and explicit PM strings."""
    rows=[]
    implicit=False
    for item in s.split(","):
        eve=re.fullmatch(fr"({D}) EVE \(({T})(?:-({T}))? PM\)",item)
        match=eve or re.fullmatch(fr"({D})({T})(?:-({T}))?",item)
        if not match:
            return [],None
        days,a,b=match.groups()
        if len(set(days))!=len(days):
            return [],None
        start=_number(a,bool(eve))
        end=_number(b,bool(eve)) if b else start+60
        implicit|=not b
        if b and end<=start and end<12*60:
            end+=12*60
        if not 15<=end-start<=8*60 or not 7*60<=start<end<24*60:
            return [],None
        rows.append([days,_clock(start),_clock(end),_clock(start+5),_clock(end-5)])
    return rows,implicit


def _bounds(clause):
    if clause=="ENDS OCT 23":return None,"2026-10-23"
    if clause=="ENDS OCT 30":return None,"2026-10-30"
    if clause=="BEGINS OCT 26":return "2026-10-26",None
    if clause=="BEGINS NOV 2":return "2026-11-02",None
    if clause=="MEETS 10/2 TO 12/4":return "2026-10-02","2026-12-04"
    return None,None


def _component(text,page,ordinal,code):
    token=text[14:49].rstrip(" .")
    room=text[49:].strip()
    room=room if re.fullmatch(r"[A-Z0-9]+-[A-Z0-9]+",room) else None
    notes=re.search(r" \(((?:ENDS|BEGINS|MEETS) [^()]+)\)$",token)
    first,last=_bounds(notes[1]) if notes else (None,None)
    if notes and (first or last):
        token=token[:notes.start()]
    slots,inferred=decode(token)
    if not slots:
        state=("cancelled" if "SUBJECT CANCELLED" in token else "exam" if "FINAL EXAMINATION" in token
               else "arranged" if "TO BE ARRANGED" in token else "review")
    else:
        state="timed"
    return [code,page,ordinal,room,state,slots,first,last,inferred]


def extract(cache,fetch=False):
    import pymupdf
    cache=Path(cache)
    sources={}
    levels,ug=subjects(cache,fetch,sources)
    raw=_get(cache/"fall.pdf",PDF,fetch)
    pdf=pymupdf.open(stream=raw,filetype="pdf")
    if "CLASS SCHEDULES FALL TERM 2026-2027" not in pdf[0].get_text():
        raise ValueError("Wrong classroom schedule")
    sources["schedule"]=dict(url=PDF,sha256=sha256(raw).hexdigest(),pages=len(pdf),
                              locator="Subject identifier, unit tuple, section, schedule and room columns")
    current=None
    all_codes=set()
    counts=Counter()
    records=[]
    for page_number,page in enumerate(pdf,1):
        textlines=page.get_text().splitlines()
        skipped=set()
        for n,text in enumerate(textlines,1):
            if n in skipped:
                continue
            head=H.match(text)
            if head:
                cid,units=head.groups()
                if cid in all_codes:raise ValueError("Repeated subject header")
                all_codes.add(cid)
                current=None
                if levels[cid]!={"U"} or not ug[cid]:
                    counts["graduate_only" if levels[cid]=={"G"} else "unresolved_or_other"]+=1
                    continue
                vals=units.split()
                triple=list(map(int,vals)) if len(vals)==3 and all(x.isdigit() for x in vals) else None
                current=[cid,page_number,triple,ug[cid],[],[],{},[]]
                records.append(current)
                continue
            if not current or not text.strip():
                continue
            part=S.match(text)
            if part:
                if len(text)==14 and n+1<len(textlines) and textlines[n]=="("+current[0]+" CONTINUED.)":
                    text+=textlines[n+1]
                    skipped.update((n+1,n+2))
                    counts["split_rows_reassembled"]+=1
                child=_component(text,page_number,n,part[1])
                if child[4]=="cancelled":
                    current[-2]["cancelled"]=True
                # Truncated Tuesday suffix is explicitly completed in the preceding PDF note.
                if ("M EVE (8.30-10 PM),T EVE (7-8.30" in text and n>1
                        and "*TUES: 7-8:30PM" in textlines[n-2]):
                    child[4]="timed"
                    child[5],child[8]=decode("M EVE (8.30-10 PM),T EVE (7-8.30 PM)")
                    current[-2]["note_completion"]=[page_number,n-1]
                if child[4]=="review" and text[14:49].rstrip(" .").endswith(","):
                    current[-2].setdefault("incomplete_pattern",[]).append([page_number,n])
                current[-1].append(child)
                continue
            if text.startswith(". . ."):
                note=text[14:].rstrip(" .").strip()
                rel=re.fullmatch(r"\((SAME AS|MEETS WITH) ([^)]*)\)",note)
                if rel:
                    links=re.findall(CID,rel[2])
                    current[4 if rel[1]=="SAME AS" else 5].extend(links)
                    continue
                a,b=_bounds(note.removeprefix("*"))
                flags=current[-2]
                if a:flags["first"]=a
                elif b:flags["last"]=b
                elif note=="*SUBJECT CANCELLED":flags["cancelled"]=True
                elif note=="*SEC 7: FRIDAY 1PM IN 32-082":
                    flags["room_exceptions"]=[dict(code="L07",days="F",begin="13:00",room="32-082",
                                                  source=[page_number,n])]
                elif note=="*TO BE ARRANGED":flags["arranged"]=True
                else:flags.setdefault("manual_review",[]).append([page_number,n])
            elif re.match(r"^(?:[MTWRF]+[0-9]|[MTWRF]+ EVE|\*|\d.*[.][ ]+[.] )",text):
                current[-2].setdefault("continuation_review",[]).append([page_number,n])
    pdf.close()
    counts.update(undergraduate_code_matches=len(records),mixed_level_headers=len(all_codes))
    meta=dict(school_id="mit.edu",term="2026-fall",source_snapshot=EDITION,version="mit-timing-v1",
              extractor=pymupdf.__version__,sources=sources,counts=dict(counts),columns=COLS,parts=PARTS,slots=SLOTS,
              rules=dict(clock=RULES,units=UNITS,notation=HELP,check=MATH))
    return meta,records


def _packed(obj):
    return json.dumps(obj,separators=(",",":"),sort_keys=True,ensure_ascii=False)


def write_release(path,meta,rows):
    path=Path(path)
    path.mkdir(parents=True,exist_ok=False)
    lines="".join(_packed(r)+"\n" for r in rows)
    info={**meta,"data_sha256":sha256(lines.encode()).hexdigest()}
    (path/"subjects.jsonl").write_text(lines,"utf8",newline="\n")
    (path/"sources.json").write_text(json.dumps(info,indent=2,ensure_ascii=False)+"\n","utf8",newline="\n")


def read_release(path=RELEASE):
    path=Path(path)
    info=json.loads((path/"sources.json").read_text("utf8"))
    lines=(path/"subjects.jsonl").read_text("utf8")
    if sha256(lines.encode()).hexdigest()!=info["data_sha256"]:
        raise ValueError("Changed undergraduate timetable")
    return info,[json.loads(r) for r in lines.splitlines()]


def courses(path=RELEASE):
    meta,rows=read_release(path)
    for r in rows:
        row=dict(zip(COLS,r,strict=True))
        parts=[]
        for item in row["sections"]:
            part=dict(zip(PARTS,item,strict=True))
            part["slots"]=[dict(zip(SLOTS,v,strict=True)) for v in part["slots"]]
            for t in part["slots"]:
                t["room"]=part["room"]
                for exception in row["flags"].get("room_exceptions",[]):
                    if (part["code"],t["days"],t["begin"])==(exception["code"],exception["days"],exception["begin"]):
                        t["room"]=exception["room"]
            parts.append(part)
        yield {**row,"sections":parts}


def summary(path=RELEASE):
    meta,_=read_release(path)
    subjects=list(courses(path))
    parts=[p for item in subjects for p in item["sections"]]
    count=Counter(p["status"] for p in parts)
    totals=meta["counts"]
    if totals["mixed_level_headers"]!=len(subjects)+totals["graduate_only"]+totals["unresolved_or_other"]:
        raise ValueError("Course level reconciliation failed")
    if len(subjects)!=len({row["course"] for row in subjects}) or len(subjects)!=totals["undergraduate_code_matches"]:
        raise ValueError("Duplicate subject or wrong count")
    for row in subjects:
        if not row["undergrad_source"] or not all(s[0] in meta["sources"] for s in row["undergrad_source"]):
            raise ValueError("Missing level attribution")
        for p in row["sections"]:
            if (p["status"]=="timed")!=bool(p["slots"]):
                raise ValueError("Clock classification mismatch")
            for x in p["slots"]:
                if not "00:00"<=x["begin"]<x["class_begin"]<x["class_finish"]<x["finish"]<"24:00":
                    raise ValueError("Meeting not ordered")
    return dict(**totals,section_lines=len(parts),timed=count["timed"],arranged=count["arranged"],
                exam=count["exam"],cancelled_lines=count["cancelled"],
                cancelled_codes=sum(bool(x["flags"].get("cancelled")) for x in subjects),
                other=count["review"],timed_with_room=sum(bool(p["room"] and p["slots"]) for p in parts),
                assumed_hour=sum(p["inferred_length"] is True for p in parts),
                at_least_one_time=sum(any(p["slots"] for p in x["sections"]) for x in subjects),
                unit_triplet=sum(bool(x["units"]) for x in subjects),
                same_as=sum(bool(x["same_as"]) for x in subjects),meets_with=sum(bool(x["meets_with"]) for x in subjects),
                note_review=sum(bool(x["flags"].get("manual_review") or x["flags"].get("continuation_review"))
                                for x in subjects))


if __name__=="__main__":
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--cache",type=Path,default="tmp/mit")
    cmd.add_argument("--fetch",action="store_true")
    cmd.add_argument("--replay",action="store_true")
    cmd.add_argument("--output",type=Path)
    args=cmd.parse_args()
    if args.replay or args.output or args.fetch:
        current,rows=extract(args.cache,args.fetch)
        if args.output:
            write_release(args.output,current,rows)
        else:
            stored,example=read_release()
            if example!=rows or stored["sources"]!=current["sources"]:
                raise SystemExit("Upstream change, retain the published baseline")
    print(json.dumps(summary(args.output or RELEASE)))
