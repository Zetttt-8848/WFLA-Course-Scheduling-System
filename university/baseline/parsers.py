"""Frozen FA26 selectors only. Input must be public timetable text or official XML."""
import re
from datetime import datetime
import xml.etree.ElementTree as ET

def clock(value):
    return datetime.strptime(value.strip(),'%I:%M%p').strftime('%H:%M')
def date(value,fmt):
    return datetime.strptime(value,fmt).date().isoformat()
def mins(value):
    h,m=map(int,value.split(':'))
    return 60*h+m

def cornell(data,url):
    blocks=data.split('Class Number & Section Details\n')[1:]
    assert len(blocks)==data.count('Meeting Pattern')
    for r in blocks:
        x=r.split('Instructors')[0].strip().splitlines()
        ref,course,code,m=x[:4]
        sub,num=course.split()
        if not 1100<=int(num)<5000:continue
        assert ref.isdecimal() and len(x) in (5,7) and m=='Meeting Pattern', x
        a,b=x[-1].split(' - ')
        first=date(a+', 2026','%b %d, %Y')
        last=date(b,'%b %d, %Y')
        days=start=end=None
        if len(x)==7:
            days=x[4]
            start,end=map(clock,x[5].split(' - '))
        typ,section=code.split()
        yield dict(id=15,subject=sub,course=course,ref=ref,section=section,type=typ,days=days,start=start,end=end,first=first,last=last,url=url)

def illinois(data,url):
    for c in ET.fromstring(data).iter('cascadingCourse'):
        course=c.attrib['id']
        sub,num=course.split()
        if not 100<=int(num)<400:continue
        for s in c.iter('detailedSection'):
            if s.findtext('statusCode')!='A' or s.findtext('sectionStatusCode')!='A':continue
            ref=s.attrib['id']
            section=s.findtext('sectionNumber')
            first,last=[date(s.findtext(tag),'%m-%d-%yZ') for tag in ['startDate','endDate']]
            meetings=s.findall('meetings/meeting')
            assert meetings
            for m in meetings:
                days=start=end=None
                if m.findtext('start')!='ARRANGED':
                    start,end=map(clock,(m.findtext('start'),m.findtext('end')))
                    days=m.findtext('daysOfTheWeek').strip()
                yield dict(id=39,subject=sub,course=course,ref=ref,section=section,type=m.findtext('type'),days=days,start=start,end=end,first=first,last=last,url=url)

NYU = "https://cs.nyu.edu/dynamic/courses/schedule/?semester=fall_2026"
WAKE = "https://math.wfu.edu/semester-schedule/"
# Intersection of the published undergraduate MTH catalogue and the timetable.
WAKE_UG = set(
    "104 105L 106 111 112 113 117 121 165 172 205 225 243 251 253 283 "
    "311 317 321 331 351 355 357 383".split()
)


def snapshot(root,name):
    data = (root / name).read_text(encoding="utf-8-sig").replace("\u200b", "")
    if "Fall 2026" not in data:
        raise ValueError("Check term in " + name)
    return data


def wall_minutes(clock):
    """Hours given on a 12-hour clock. Without AM/PM return minutes mod 720."""
    h, m, ap = re.fullmatch(r"([1-9]|1[012]):([0-5]\d) ?([AP]M)?", clock).groups()
    return (int(h) % 12 + 12 * int(ap == "PM")) * 60 + int(m)


def hhmm(n):
    return f"{n // 60:02d}:{n % 60:02d}"


def meeting(school, subject, number, ref, section, kind, days, start, end, note):
    if not 0 <= start < end < 1440 or end - start > 180:
        raise ValueError((ref, start, end))
    return dict(id=school, subject=subject, course=f"{subject} {number}", ref=ref,
                section=section, type=kind, days=days, start=hhmm(start), end=hhmm(end),
                first=None, last=None, url=NYU if school == 32 else WAKE, note="，".join(note))


def nyu(root):
    cancelled = set()
    for block in re.split(r"(?m)(?=^CSCI-UA\.)", snapshot(root,"nyCS.txt"))[1:]:
        head = block.partition("Course Description:")[0].splitlines()
        number, section = re.fullmatch(r"CSCI-UA\.(\d{4})-(\d{3})", head[0]).groups()
        if "CANCELLED" in head:
            cancelled.add((number, section))
            continue
        index = next(i for i, line in enumerate(head) if re.fullmatch(r"\(\d+\)", line))
        ref = head[index][1:-1]
        kind = "Recitation" if "Recitation" in head[index + 1] else "未标注"
        note = ["线上"] if any(line.startswith("Online") for line in head) else []
        if "MATH-UA.0243" in head:
            note.append("与 MATH-UA.0243 合列")
        [(days, a, b)] = re.findall(
            r"(?m)^([MTWRFSU]+) (\d{1,2}:\d\d)-(\d{1,2}:\d\d[AP]M)$", "\n".join(head))
        # Only the end has an AM/PM marker. Take the latest preceding occurrence
        # of the first clock time, including 11:00-1:30PM and 12:30-1:45PM.
        end = wall_minutes(b)
        start = end - ((end - wall_minutes(a)) % 720)
        yield meeting(32, "CSCI-UA", int(number), ref, section, kind, days, start, end, note)
    if cancelled != {("0101", "009"), ("0101", "011"), ("0475", "001")}:
        raise ValueError("Review cancelled sections")


def wake(root):
    for block in re.split(r"(?m)(?=^MTH )", snapshot(root,"wfu.txt"))[1:]:
        title, period, _ = block.split(" | ", 2)
        number, section = re.match(r"MTH (\d{3}L?)-([A-Z0-9]+)", title).groups()
        if number not in WAKE_UG:
            if not number.startswith(("6", "7")):
                raise ValueError("Check undergraduate catalogue for " + number)
            continue
        ref = f"MTH {number}-{section}"
        kind = "Lab" if " Lab" in title else "未标注"
        note = [period] if period != "Full Semester" else []
        if "/ STA" in title:
            note.append(f"与 STA 310-{section} 合列")
        pairs = re.findall(
            r"(?m)(?:^|\| )([MTWRFSU]+) \| (\d{1,2}:\d\d [AP]M) - (\d{1,2}:\d\d [AP]M)", block)
        if len(pairs) != (2 if ref == "MTH 112-E" else 1):
            raise ValueError("Review meeting pattern for " + ref)
        if len(pairs) == 2:
            note.append("同一班列出两组上课日")
        for days, a, b in pairs:
            yield meeting(41, "MTH", number, ref, section, kind, days, wall_minutes(a), wall_minutes(b), note)
