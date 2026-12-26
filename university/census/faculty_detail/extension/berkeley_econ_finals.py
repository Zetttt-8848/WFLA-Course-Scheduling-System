"""Fall 2026 Economics. Actual posted final windows kept apart from Registrar guidelines."""
from __future__ import annotations

import argparse
import csv
from datetime import date
import io
from itertools import combinations, product
import json
import re
from time import sleep

from . import berkeley_econ_current as snapshot
from . import berkeley_econ_history as history
from . import berkeley_econ_pairs as core
from . import berkeley_sections as b
from .audit import progress, read
from ..common import check, digest, get, source_record

FILE = "berkeley_econ_finals.json"
GROUPS = "https://www.registrar.berkeley.edu/calendars/final-exam-groups/"
SCHEDULING = ("https://www.registrar.berkeley.edu/faculty-staff-resources/"
              "aacademic-classroom-scheduling/final-exam-scheduling/")
SHEET = ("https://docs.google.com/spreadsheets/d/e/"
         "2PACX-1vTTlRUM8zSeNEoM5QRNgyADEwPe6CCPRFjFxRNAyu_T4KR9gLRVq2P5TfX-Evp4RYk3ei_vGTRYTpFs/")
CSV = SHEET+"pub?gid=442186080&single=true&output=csv"
LINK = SHEET+"pubhtml?gid=442186080&single=true&widget=true&headers=false"
COMMON = {"ECON 140": 3, "ECON 1": 6, "ECON 100B": 6}
MWF = {480: 4, 540: 16, 570: 16, 600: 1, 660: 2, 720: 18, 750: 18, 780: 12,
       840: 15, 900: 8, 930: 8, 960: 13, 990: 13}
TR = {480: 11, 540: 7, 570: 7, 600: 19, 660: 9, 720: 17, 750: 17, 780: 17, 840: 5, 900: 20,
      930: 20, 960: 20}
LABELS = [
    "MWF & MTWTF, 10 am", "MWF & MTWTF, 11 am", "Chem 1A, 1B, 3A, 3B, 4A, & 4B, 32, Econ 140",
    "MWF & MTWTF, 8 am", "TuTh, 2 pm", "Econ 1 & 100B, UGBA 101B, DATA C8", "TuTh, 9 & 9:30 am",
    "MWF & MTWTF, 3 & 3:30 pm", "TuTh, 11 am", "Online courses* & Elementary Foreign Languages**",
    "TuTh, 8 am and all Saturday & Sunday", "MWF & MTWTF, 1 pm; **STATS 20**", "MWF & MTWTF, 4 & 4:30 pm",
    "TuTh, at or after 5 pm", "MWF & MTWTF, 2 pm **EPS 7**", "MWF & MTWTF, 9 & 9:30 am",
    "TuTh, 12, 12:30, & 1 pm", "MWF & MTWTF, 12 & 12:30 pm",
    "TuTh, 10 am; MWF, at or after 5 pm; English 1A, 1B, R1A, & R1B", "TuTh, 3, 3:30, & 4 pm",
]


def _calendar(raw):
    text = raw.decode("utf-8-sig").replace("\r\r\n", "\n")
    title, headers, *rows = [r for r in csv.reader(io.StringIO(text)) if r]
    check(title[0] == "Fall 2026 Final Examination Calendar" and headers ==
          ["Exam Group", "Day", "Date", "Time", "For Class Start Times"] and len(rows) == 20, "Registrar edition")
    result = []
    clocks = {"8–11 am": 480, "11:30–2:30 pm": 690, "3–6 pm": 900, "7–10 pm": 1140}
    for i, (group, weekday, day, clock, description) in enumerate(rows, 1):
        target = date(2026, 12, 14+(i-1)//4)
        check(group == str(i) and weekday == ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")[target.weekday()]
              and day == f"12/{target.day}/2026" and clock in clocks and
              " ".join(description.split()) == LABELS[i-1], "Registrar exam group "+group)
        result.append({"group": i, "date": target.isoformat(), "start": clocks[clock], "end": clocks[clock]+180})
    return result


def guide_group(course, days, start, *, online=False):
    """Fall 2026 guideline only. Common group wins for these specifically named courses."""
    check(type(start) is int and 0 <= start < 1440 and days and set(days) <= set("MTWRFSU"), "Weekly input")
    if course in COMMON:
        return COMMON[course]
    if online:
        return 10
    if set(days) <= set("MWF"):
        return 19 if start >= 1020 else MWF.get(start)
    if set(days) <= set("TR"):
        return 14 if start >= 1020 else TR.get(start)
    return None


def _one(p):
    t0 = snapshot._utc()
    v, raw, h = b.main_page(p["url"])
    check(v == p, "Lecture or displayed registration changed "+p["class_number"])
    labels = [b.clean(tag) for tag in h.select(".section-content.final-exam")]
    item = {"lecture_ccn": p["class_number"], "course": p["course"], "labels": labels}
    return {"observation": item, "trail": snapshot._source(source_record(p["url"], raw, item), t0)}


def _policy():
    from bs4 import BeautifulSoup
    reports = {}
    for name, url in [("groups", GROUPS), ("schedule", SCHEDULING), ("calendar", CSV)]:
        if reports:
            sleep(1.4)
        raw = get(url)
        if name == "calendar":
            selection = _calendar(raw)
        else:
            h = BeautifulSoup(raw, "html.parser")
            text = b.clean(h.find("main") or h)
            if name == "groups":
                links = [a["src"] for a in h.select("iframe[src]") if "442186080" in a["src"]]
                check(links == [LINK] and "if the course schedule changes, then the exam group may also change" in text
                      and "The final exam calendar is only a guideline" in text and
                      "If a class is offered on M, W, F, MW, MF, or WF" in text and "If a class is offered on Tu or Th" in text,
                      "Fall guide or pattern qualification changed")
                selection = {"sheet": links[0], "guideline_only": True, "patterns": ["MWF", "TR"]}
            else:
                check("certain Chemistry and Economics courses belong to common exam groups" in text, "Common exams")
                selection = {"some_economics_exams_common": True}
        reports[name] = {"observation": selection, "trail": source_record(url, raw, selection)}
    return reports


def _verify_guide(d):
    records = d["policy"]
    check(set(records) == {"calendar", "schedule", "groups"}, "Policy scope")
    for key, url in (("calendar", CSV), ("schedule", SCHEDULING), ("groups", GROUPS)):
        obj = records[key]
        s = obj["trail"]
        check(s["url"] == url and s["selected_sha256"] == digest(obj["observation"]) and
              re.fullmatch("[a-f0-9]{64}", s["observed_sha256"]), "Policy reference")
    check(records["groups"]["observation"] == {"sheet": LINK, "guideline_only": True, "patterns": ["MWF", "TR"]} and
          records["schedule"]["observation"] == {"some_economics_exams_common": True}, "Policy scope")
    table = records["calendar"]["observation"]
    check(len(table) == 20, "Number of exam groups")
    for idx, row in enumerate(table):
        target = date(2026, 12, 14+idx//4).isoformat()
        check((row["date"], row["group"], row["start"], row["end"]-row["start"]) ==
              (target, idx+1, (480, 690, 900, 1140)[idx % 4], 180), "Exam group identity")
    return table


def _clock(text):
    return b.clock(text.lower())


def _overlap(left, right):
    if not left or not right:
        return None
    return left["date"] == right["date"] and max(left["start"], right["start"]) < min(left["end"], right["end"])


def _compare(rows):
    by_course = {r["course"]: r for r in rows}
    out = []
    for a, c in product(core.THEORY, core.METRICS):
        x, y = by_course[a], by_course[c]
        lx, ly = x["posted"], y["posted"]
        out.append({"theory": a, "econometrics": c, "lecture_ccns": [x["ccn"], y["ccn"]],
                    "posted_overlap": _overlap(lx, ly),
                    "posted_same_day": lx["date"] == ly["date"] if lx and ly else None,
                    "guideline_overlap": _overlap(x["guide"], y["guide"])})
    return out


def _plans(table):
    rows = []
    for p in history.historical_patterns():
        code, days, start = p["course"], p["days"], p["start"]
        group = guide_group(code, days, start)
        rows.append({"course": code, "days": days, "start": start, "room_end": p["room_end"],
                     "historical_terms": [x["period"] for x in p["examples"]],
                     "fall_2026_guideline": table[group-1] if group else None, "exam_approved": None,
                     "posted_for_retimed_section": None})
    return rows


def _posted(labels):
    check(isinstance(labels, list) and len(labels) <= 1, "Review final panel structure")
    if not labels:
        return None
    mt = re.fullmatch(r"([A-Z]{3}), DECEMBER (1[4-8])TH (\d\d:\d\d [ap]m) - (\d\d:\d\d [ap]m) (.+)", labels[0])
    check(mt, "Unknown final label")
    day = date(2026, 12, int(mt[2]))
    check(("MON", "TUE", "WED", "THU", "FRI")[day.weekday()] == mt[1], "Exam weekday")
    start, end = _clock(mt[3]), _clock(mt[4])
    check(end-start == 180, "Exam length")
    places = re.findall(r"RSF Fieldhouse|(?:[a-zA-Z./]+ )+[A-Z]?\d+", mt[5])
    check(" ".join(places) == mt[5] and len(set(places)) == len(places), "Room labels")
    return {"date": day.isoformat(), "start": start, "end": end, "rooms": places}


def validate(d):
    rows = _rows(d)
    pairs = _compare(rows)
    known = [r for r in rows if r["posted"]]
    check(len(rows) == 27 and [r["course"] for r in rows if not r["posted"]] == ["ECON 191"], "Exam coverage")
    check(all(r["posted_overlap"] is False for r in pairs) and
          [(r["theory"], r["econometrics"]) for r in pairs if r["posted_same_day"]] == [("ECON 100B", "ECON 141")],
          "Core exam pairs")
    same = [(a, c) for a, c in combinations(known, 2) if _overlap(a["posted"], c["posted"])]
    return [{"term": d["term"], "lecture_pages": len(rows), "posted_final_windows": len(known),
             "same_lecture_page_bytes": sum(r["same_lecture_sha256"] for r in rows),
             "meeting_and_exam_same_room_not_assumed": True,
             "multi_room_exams": sum(len(r["posted"]["rooms"]) > 1 for r in known),
             "room_assignments": sum(len(r["posted"]["rooms"]) for r in known),
             "guide_agrees": sum(r["guide_time_matches"] is True for r in rows),
             "guide_disagrees": sum(r["guide_time_matches"] is False for r in rows),
             "overlapping_final_pairs": len(same),
             "same_time_same_room_pairs": sum(bool(set(a["posted"]["rooms"]) & set(c["posted"]["rooms"]))
                                              for a, c in same),
             "core_sample_pairs": len(pairs), "sample_conflicts": 0, "sample_same_day": 1,
             "exam_capacity": None, "actual_coenrollment": None}]


def conflicts():
    rows = course_rows()
    return [{"left": a["ccn"], "right": c["ccn"], "left_course": a["course"], "right_course": c["course"],
             "overlap": _overlap(a["posted"], c["posted"])}
            for a, c in combinations(rows, 2)]


def _rows(d):
    table = _verify_guide(d)
    old = read(snapshot.FILE)
    snapshot.validate(old)
    check(d["school_id"] == "berkeley.edu" and d["term"] == "Fall 2026" and
          set(d["lectures"]) == set(old["facts"]), "Exam lecture coverage")
    rows = []
    for ccn, original in old["facts"].items():
        course = original["parent"]
        m, = course["meetings"]
        record = d["lectures"][ccn]
        val, trail = record["observation"], record["trail"]
        snapshot._source_check(trail, course["url"], val)
        check(val["lecture_ccn"] == ccn and val["course"] == course["course"], "Exam identity")
        group = guide_group(course["course"], m["days"], m["start"], online=m["room"] == "Internet/Online")
        guide = table[group-1] if group else None
        posted = _posted(val["labels"])
        if guide and posted:
            agrees = all(guide[k] == posted[k] for k in ("date", "start", "end"))
        else:
            agrees = None
        rows.append({"course": course["course"], "ccn": ccn, "lecture_enrollment": course["enrolled"],
                     "label_source": trail["url"], "retrieved_utc": trail["retrieved_utc"],
                     "same_lecture_sha256": trail["observed_sha256"] == old["sources"][ccn]["parent"]["observed_sha256"],
                     "posted": posted, "guide": guide, "guide_time_matches": agrees,
                     "exam_capacity": None, "attendance": None, "makeup_granted": None})
    return rows


def course_rows():
    return _rows(read(FILE))


def pair_rows():
    return _compare(course_rows())


def historical_slot_guidelines():
    return _plans(_verify_guide(read(FILE)))


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "berkeley_econ_displayed_finals", FILE,
                        "posted_windows_only_no_exam_capacity_or_approval_to_change")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["check", "replay"])
    p.add_argument("--ccn", action="append")
    args = p.parse_args()
    d = read(FILE)
    stats = validate(d)[0]
    if args.mode == "replay":
        keys = set(args.ccn or d["lectures"])
        check(keys <= set(d["lectures"]), "Unknown CCN")
        prior = read(snapshot.FILE)["facts"]
        active = _policy()
        changed = []
        for k, obj in active.items():
            check(digest(obj["observation"]) == digest(d["policy"][k]["observation"]), "Changed policy")
            if obj["trail"]["observed_sha256"] != d["policy"][k]["trail"]["observed_sha256"]:
                changed.append(k)
        for i, k in enumerate(sorted(keys)):
            if i:
                sleep(7.0)
            fresh = _one(prior[k]["parent"])
            check(fresh["observation"] == d["lectures"][k]["observation"], "Posted final changed "+k)
            if fresh["trail"]["observed_sha256"] != d["lectures"][k]["trail"]["observed_sha256"]:
                changed.append(k)
        stats["changed_bytes_same_selection"] = changed
        stats["reread_lectures"] = len(keys)
    elif args.ccn:
        p.error("--ccn requires replay")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
