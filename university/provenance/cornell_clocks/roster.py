"""Aggregate printed clock rows. Never combine roster keys with anonymous enrollment keys."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations.review import read, require
from .fetch import INDEX, SEARCH
from .patterns import CATALOG, classify, minutes

HERE = Path(__file__).resolve().parent
POLICIES = HERE.parents[1] / "policies"
PROFILE_SHA = "30ec6e207c4819d78ff8ba02e3b13a455506f68ca5a3efe2e2694ef56f22c30c"
FA26_SHA = "778d92af9b95091d3979fa694217ef178fd2d262b17362027e00f52cc345b93e"


def profile():
    obj = read(POLICIES / "profiles.json")["cornell.edu"]
    require(digest(obj) == PROFILE_SHA, "Review the prior Cornell profile")
    templates = {(p["days"], p["start"], p["end"]) for p in obj["templates"]}
    require(templates < CATALOG and len(templates) == len(obj["templates"]),
            "Catalog comparison requires review")
    return obj, templates


def _date(value):
    return datetime.strptime(value, "%m/%d/%Y").date().isoformat() if value else None


def _clock(t):
    return datetime.strptime(t, "%I:%M%p").strftime("%H:%M") if t else None


def historical(folder):
    idx = read(folder.resolve() / "_subjects.json")
    subjects = idx["facts"]
    require(idx["url"] == INDEX and len(subjects) == len(set(subjects)) > 0, "Check subject index")
    for code in sorted(subjects):
        require(re.fullmatch("[A-Z0-9]{1,10}", code), "Unknown subject")
        part = read(folder.resolve() / ("subject_" + code + ".json"))
        require(part["url"] == SEARCH + code, "Unexpected roster URL")
        for cl in part["facts"]:
            require(cl["subject"] == code, "Wrong subject")
            for g in cl["groups"]:
                term = (g["sessionCode"], _date(g["sessionBeginDt"]), _date(g["sessionEndDt"]))
                for sec in g["sections"]:
                    for mtg in sec["meetings"] or [{}]:
                        yield (cl["acadCareer"], sec["campus"], sec["location"], str(sec["classNbr"]),
                               sec["ssrComponent"], sec["instructionMode"], *term,
                               mtg.get("classMtgNbr"), (mtg.get("pattern") or "").replace("Su", "U") or None,
                               _clock(mtg.get("timeStart")), _clock(mtg.get("timeEnd")),
                               _date(mtg.get("startDt")), _date(mtg.get("endDt")))


def manifest(folder):
    index = read(folder.resolve() / "_subjects.json")
    sources = {}
    for code in ["_subjects", *sorted(index["facts"])]:
        require(code == "_subjects" or re.fullmatch("[A-Z0-9]{1,10}", code), "Invalid code")
        filename = ("_subjects" if code == "_subjects" else "subject_" + code) + ".json"
        d = read(folder.resolve() / filename)
        require(d["url"] == (INDEX if code == "_subjects" else SEARCH + code), "Source drift")
        sources[code] = {"sha256": digest(d["facts"]), "retrieved": d["retrieved"],
                         "raw_sha256": d["raw_sha256"], "list_count": len(d["facts"])}
    return sources


def contemporary():
    root = POLICIES / "rosters" / "cornell.edu"
    index = read(root / "index.json")
    require(digest(index) == FA26_SHA, "Review current archive")
    for part in index["parts"]:
        raw = (root / part["name"]).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == part["sha256"], "Prior shard changed")
        lines = raw.decode("utf8").splitlines()
        require(len(lines) == part["records"], "Prior shard length")
        for line in lines:
            m = dict(zip(index["columns"], json.loads(line), strict=True))
            yield tuple(m[k] for k in ("career", "campus", "location", "ref", "type", "mode",
                                       "part_of_term", "session_first", "session_last", "meeting_number",
                                       "days", "start", "end", "first", "last"))


def summary(observations, term):
    """One clock record per unique section/meeting identity and matching scope fields."""
    require(term in ("2019-fall", "2026-fall"), "Unreviewed term")
    _, original = profile()
    total = subject_ug = selected_raw = 0
    scoped = set()
    for row in observations:
        total += 1
        if row[0] != "UG":
            continue
        subject_ug += 1
        if row[1:3] != ("MAIN", "ITH"):
            continue
        selected_raw += 1
        scoped.add(row)
    by_id = defaultdict(set)
    by_session = defaultdict(Counter)
    by_component = defaultdict(Counter)
    status = Counter()
    shapes = Counter()
    flags = Counter()
    clock_histogram = Counter()
    by_weekday = Counter()
    unknown = 0
    windows = defaultdict(set)
    plain = defaultdict(Counter)
    identities = set()
    for row in scoped:
        (_, _, _, num, component, mode, sess, sstart, send, meet, days, begin, end, first, last) = row
        require(num.isdecimal() and sess and component, "Unexpected section keys")
        identity = (num, meet)
        require(identity not in identities, "Divergent release for a section-meeting pair")
        identities.add(identity)
        windows[sess].add((sstart, send))
        complete = bool(days and begin and end and begin < end)
        by_id[num].add(complete)
        group = by_session[sess]
        typ = by_component[component]
        group["records"] += 1
        typ["records"] += 1
        if not complete:
            unknown += 1
            continue
        result = classify(days, begin, end)
        group["fixed"] += 1
        typ["fixed"] += 1
        status[result["archive"] if term == "2019-fall" else result["catalog"]] += 1
        shapes[minutes(end) - minutes(begin)] += 1
        clock_histogram[begin, end] += 1
        by_weekday[days] += 1
        if first and first == last:
            flags["single_date"] += 1
        if result["protected_overlap"]:
            flags["protected"] += 1
        if result["evening"]:
            flags["evening"] += 1
        if result["exam_evening"]:
            flags["exam_evening"] += 1
        if result["catalog"] == "ambiguous_noon":
            flags["noon"] += 1
        if (begin, end) == ("14:00", "16:30"):
            flags["afternoon_150"] += 1
        if result["protected_overlap"] and result["catalog"] == "listed":
            flags["listed_and_protected"] += 1
        if (begin, end) == ("10:10", "11:25"):
            flags["morning_75"] += 1
        if term == "2026-fall" and (days, begin, end) in original:
            flags["existing_template"] += 1
        if first and last:
            require(first <= last, "Dates out of order")
            plain[sess][(first, last)] += 1
    sessions = {}
    for name in sorted(by_session):
        ranges = windows[name]
        require(len(ranges) == 1, "Session dates differ")
        start, finish = next(iter(ranges))
        require(start <= finish and start[:4] == finish[:4] == term[:4], "Session term mismatch")
        most = sorted(plain[name].items(), key=lambda v: (-v[1], v[0]))
        sessions[name] = {"session_window": [start, finish], "records": by_session[name]["records"],
                          "fixed": by_session[name]["fixed"], "dated_fixed": sum(plain[name].values()),
                          "modal_meeting_span": list(most[0][0]) if most else None,
                          "modal_records": most[0][1] if most else 0}
    durations = {str(i): shapes.pop(i, 0) for i in (50, 75, 115, 145, 150, 180)}
    durations["other"] = sum(shapes.values())
    busiest = sorted(clock_histogram.items(), key=lambda v: (-v[1], v[0]))
    top_windows = [{"start": start, "end": end, "records": n} for (start, end), n in busiest[:10]]
    weekday_summary = {k: by_weekday.pop(k, 0) for k in ("M", "T", "W", "R", "F", "MW", "TR", "MWF")}
    weekday_summary["other"] = sum(by_weekday.values())
    return dict(term=term, all_rows=total, ug_rows=subject_ug, ithaca_rows=selected_raw,
                repeated=selected_raw - len(scoped), records=len(scoped), sections=len(by_id),
                all_clocks=sum(v == {True} for v in by_id.values()),
                partial_clocks=sum(len(v) > 1 for v in by_id.values()),
                no_clocks=sum(v == {False} for v in by_id.values()),
                fixed=len(scoped) - unknown, no_fixed_clock=unknown, durations=durations,
                top_windows=top_windows, weekdays=weekday_summary,
                pattern_review=dict(sorted(status.items())), flags=dict(sorted(flags.items())),
                sessions=sessions, components={k: {"records": c["records"], "fixed": c["fixed"]}
                                              for k, c in sorted(by_component.items())})
