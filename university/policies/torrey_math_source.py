"""Local import for a lawfully obtained UCSD Math Fall 2026 10/21 PDF.

No requests. Never saves text, staff, icons, course titles or free-form columns.
Both the visual row order and an independent checksum are verified before output.
"""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import re

from . import torrey_math as data

# Manually checked course order / number of primary display-code groups. This
# copes with merged cells in the first column and continuations across pages.
_COUNTS = (
    "002:2 003B 003C 004C:2 010A:5 010B:3 010C:2 011:2 018:4 020A:3 020B:3 "
    "020C:4 020D:2 020E:2 031AH 087 096 100A:2 102 103A:3 104A 105 109:4 111A 120A "
    "140A:2 142A:3 150A 152 153 154 170A:2 173A:2 180A:3 180C 181B 183 184 187A "
    "187B 188 189 190A 196 197"
)
ANCHORS = tuple(part.partition(":")[0] for part in _COUNTS.split()
                for _ in range(int(part.partition(":")[2] or "1")))
DISPLAY = re.compile(r"(\d{3}-\d{3}-(LE|DI|LA|SE|IT))\s+\2\b")
ONE_OFF = re.compile(r"\bMI\s+(?:Th|[MTWF])\s+\d")
TIME = re.compile(r"(MWF|TTh|Th|[MTWF])\s+(\d{1,2}:\d{2})\s*([AP]M)\s*-\s*"
                  r"(\d{1,2}:\d{2})\s*([AP]M)")
ROOM = re.compile(r"([A-Z]{2,8})\s+([A-Z0-9-]{2,6})(?=\s|$)")


def clock(t,am):
    h,m = map(int,t.split(":"))
    if not 1<=h<=12 or not 0<=m<60:
        raise ValueError("12-hour clock")
    return f"{h%12+12*(am=='PM'):02d}:{m:02d}"


def component(line,page):
    """Projection of one visual row. No title or lecturer reaches the result."""
    line=" ".join(line.split()).replace("–","-").replace("−","-")
    m = DISPLAY.search(line)
    if not m:
        return None
    sid = re.search(r"(\d{8})\s*$",line[:m.start()])
    r = dict.fromkeys(data.HEADER,"")
    r.update(page=str(page),display_code=m[1],id=sid[1] if sid else "")
    detail = line[m.end():].strip()
    tm = TIME.match(detail)
    if not tm:
        pending = re.match(r"(TBA|TBD)\b",detail)
        if not pending:
            raise ValueError(f"Check unsplit clock on page {page}")
        r["missing"]=pending[1]
        return r
    r.update(days=tm[1].replace("Th","R"),start=clock(tm[2],tm[3]),end=clock(tm[4],tm[5]))
    place = detail[tm.end():].strip()
    if not re.match(r"(TBA|TBD)\b",place):
        match = ROOM.match(place)
        if not match:
            raise ValueError(f"Check room on page {page}")
        r.update(building=match[1],room=match[2])
    return r


def project(pages):
    """Pages in visible reading order. Validate the entire snapshot including MI evidence."""
    current,idx = None,0
    rows,exams = [],[]
    for num,lines in enumerate(pages,1):
        for line in lines:
            parsed=component(line,num)
            if parsed is None:
                m=ONE_OFF.search(line)
                if m:
                    tm=TIME.search(line[m.start():])
                    stamp=re.search(r"\d{1,2}/\d{1,2}/2026",line)
                    if not current or not tm or not stamp:
                        raise ValueError(f"Unresolved dated row, page {num}")
                    d=datetime.strptime(stamp[0],"%m/%d/%Y").date()
                    if "MTWRFSU"[d.weekday()]!=tm[1].replace("Th","R"):
                        raise ValueError("Exam weekday mismatch")
                    exams.append((current["id"],d.isoformat(),clock(tm[2],tm[3]),clock(tm[4],tm[5])))
                continue
            if parsed["display_code"].endswith(("-LE","-SE","-IT")):
                if idx>=len(ANCHORS):
                    raise ValueError("New primary group")
                current=parsed
                current["course"]=ANCHORS[idx]
                idx+=1
            if current is None or current["display_code"][:3]!=parsed["display_code"][:3]:
                raise ValueError(f"Recheck group order on page {num}")
            parsed["course"]=current["course"]
            rows.append(parsed)
    if idx!=len(ANCHORS):
        raise ValueError("Missing primary groups")
    data.verify(rows)
    required = [(m["parent_id"],m["date"],m["start"],m["end"]) for r in data._normalized(rows)
                for m in data._special(r)]
    if sorted(exams)!=sorted(required):
        raise ValueError("Recheck MI dates and group affiliations")
    return rows


def lines_for_page(page):
    # Group by visual baseline rather than PDF stream order. Blank cells and
    # colored revisions can occur in separate text blocks.
    words = sorted(page.get_text("words"),key=lambda w:((w[1]+w[3])/2,w[0]))
    bands=[]
    for w in words:
        y = (w[1]+w[3])/2
        if not bands or y-bands[-1][0]>2:
            bands.append((y,[]))
        bands[-1][1].append((w[0],w[4]))
    return [" ".join(t for _,t in sorted(group)) for _,group in bands]


def extract(path):
    import pymupdf
    with pymupdf.open(path) as doc:
        if len(doc)!=13 or doc.needs_pass or not doc.is_pdf:
            raise ValueError("Use the unprotected original public PDF")
        if "10/21/2026" not in doc[0].get_text():
            raise ValueError("Unknown revision")
        return project(lines_for_page(page) for page in doc)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path)
    parser.add_argument("csv",type=Path)
    args=parser.parse_args()
    rows=extract(args.pdf)
    with args.csv.open("x",encoding="utf8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=data.HEADER)
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),data._digest(rows))


if __name__=="__main__":
    main()
