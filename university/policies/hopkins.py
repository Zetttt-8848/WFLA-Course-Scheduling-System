"""Audit privately regenerated, nonpersonal JHU public search extracts.

No login, API client or network is used here. Only the aggregate and
fingerprints ship in this edition. Full rows are generated locally.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from . import _clock, _days, hopkins_cs, load_profiles, teaching_dates, term_tables

HOST = "https://courses.jhu.edu/"
CALENDAR = "https://registrar.jhu.edu/academic-calendar/"
PEABODY = "https://peabody.jhu.edu/academics/academic-calendar-resources/registrar/academic-calendar/"
DATA = Path(__file__).with_name("hopkins-audit.json")
LEVELS = {"lower":"Lower Level Undergraduate", "upper":"Upper Level Undergraduate"}
# Independently read from the unfiltered Fall 2026 page. Counts refer to
# search records, not credits or students. Never splice them into a newer run.
FACETS = dict(
    source=HOST+"?terms=Fall+2026", observed="2026-12-26", locator="Fall 2026 / Level",
    all_rows=10150, counts={"Doctoral":386,"Graduate":4582,"Graduate Independent Academic Work":1519,
                           "Independent Academic Work":1061,"Lower Level Undergraduate":1415,
                           "Post-Doctoral":1,"PostDoctoral":72,"Upper Level Undergraduate":1114})
SCHOOLS = ("Krieger School of Arts and Sciences", "Whiting School of Engineering")
# Registrar 2026-27, Fall Break row, KSAS and WSE columns.
DIVISION_DAYS = ("2026-10-22", "2026-10-23")
SIZE = 30
PAGE_KEYS = {"term","level","source","number","total","first","last","retrieved","rows"}
ROW_KEYS = {"course","section","school","departments","location","method","credits","limit","status",
            "schedule","flags","display_schedule","heading_clocks"}
INTERVAL_KEYS = {"first","last","days","start","end","component","tba","extra"}
FLAGS = {"notes","restricted","prerequisites","corequisites","reserved","consent","crosslist",
         "linked_hint","exclusions","component_hint"}


def _source(level, page):
    fields = [("levels",level), ("terms","Fall 2026")]
    if page > 1:
        fields.insert(0, ("page",str(page)))
    return HOST+"?"+urlencode(fields)


def _stamp(value, pattern):
    parsed = datetime.strptime(value, pattern)
    return parsed


def _digest(rows):
    encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",",":"))
    return sha256(encoded.encode("utf-8")).hexdigest()


def _page(page, key, number, total):
    level = LEVELS[key]
    if set(page) != PAGE_KEYS or page["number"] != number or page["source"] != _source(level,number):
        raise ValueError("Check source or page number")
    if type(total) is not int or not 1 <= total <= 5000:
        raise ValueError("Check level counts")
    if page["term"] != "Fall 2026" or page["level"] != level or page["total"] != total:
        raise ValueError("Term or explicit level changed")
    first, last = (number-1)*SIZE+1, min(number*SIZE,total)
    if (page["first"],page["last"]) != (first,last) or first>last or len(page["rows"])!=last-first+1:
        raise ValueError("Page truncated or shifted")
    _stamp(page["retrieved"],"%Y-%m-%dT%H:%M:%S.%fZ")


def _days_normalized(token):
    if token=="S":
        # A lone S is not converted to Saturday or Sunday without a local key.
        return None
    pattern = r"Th|Sa|Su|M|T|W|F"
    parts = re.findall(pattern, token)
    if "".join(parts) != token:
        raise ValueError("Unknown published weekday")
    result = "".join({"Th":"R","Sa":"S","Su":"U"}.get(s,s) for s in parts)
    _days(result)
    return result


def _interval(item, row, profile):
    if set(item) != INTERVAL_KEYS:
        raise ValueError("Check meeting fields")
    first, last = (_stamp(item[k],"%m-%d-%Y").date().isoformat() for k in ("first","last"))
    if first > last or first[:4]!="2026":
        raise ValueError("Check meeting dates")
    days = start = end = projected = projection_source = None
    exception_days = []
    if any(item[k] is not None for k in ("days","start","end")):
        if not all(item[k] for k in ("days","start","end")) or item["tba"]:
            raise ValueError("Partial or conflicting meeting clock")
        days = _days_normalized(item["days"])
        start, end = (_stamp(item[k],"%I:%M %p").strftime("%H:%M") for k in ("start","end"))
        _clock(start,end)
        cal = profile["calendar"]
        if (days and row["school"] in SCHOOLS and row["location"] == "Homewood Campus"
                and cal["first"] <= first <= last <= cal["last"]):
            projected = list(teaching_dates(profile,days,first,last,start=start,end=end,exclude=DIVISION_DAYS))
            projection_source = CALENDAR
        elif (days and row["school"] == "The Peabody Institute" and row["location"] == "Peabody"
              and row.get("subterm") == "PY Fall 2026" and first == "2026-08-31" and last == "2026-12-19"):
            # Published search dates extend through finals. The 14th is a
            # make-up day. Do not assume normal Monday meetings on that day.
            local = dict(profile,calendar=dict(cal,last="2026-12-13"))
            projected = list(teaching_dates(local,days,first,"2026-12-13",start=start,end=end,
                                            exclude=DIVISION_DAYS))
            exception_days = ["2026-12-14"]
            projection_source = PEABODY
    return dict(first=first,last=last,days=days,published_days=item["days"],start=start,end=end,component=item["component"],
                tba=item["tba"],extra_segment=item["extra"],calendar_dates=projected,
                makeup_to_check=exception_days, projection_source=projection_source,
                room=None, attendance_dates=None)


def _row(row, page, rank, profile):
    if not ROW_KEYS <= set(row) <= ROW_KEYS | {"subterm"} or not set(row["flags"]) <= FLAGS:
        raise ValueError("Check fields or flags")
    if not re.fullmatch(r"[A-Z]{2,4}\.\d{3}\.[A-Z0-9]{3,5}",row["course"]) or not re.fullmatch(
            r"[A-Z0-9]{1,5}",row["section"]):
        raise ValueError("Review identifier")
    if row["limit"] is not None and (type(row["limit"]) is not int or row["limit"]<0):
        raise ValueError("Review enrollment limit")
    if "subterm" in row and not re.fullmatch(r"PY Fall 2026|Fall 2026 Full Session|Fall 2026 Session (?:I|II|III|IV)",row["subterm"]):
        raise ValueError("Unexpected session")
    parts = [_interval(item,row,profile) for item in row["schedule"]]
    observed = sum(bool(x["days"]) for x in parts)
    mismatch = observed != row["heading_clocks"]
    unique, repeated = [], 0
    for part in parts:
        if not part["days"] or part not in unique:
            unique.append(part)
        else:
            repeated += 1
    complete = bool(unique) and not mismatch and all(p["days"] and not p["extra_segment"] for p in unique)
    projected = complete and all(p["calendar_dates"] for p in unique)
    return dict(school_id="jhu.edu", term="2026-fall", subterm=row.get("subterm"),
                course=row["course"],section=row["section"],level=page["level"],school=row["school"],
                departments=list(dict.fromkeys(d.strip() for d in row["departments"])),location=row["location"],
                method="In-person" if row["method"]=="In-Person" else row["method"],published_method=row["method"],
                credits=row["credits"],section_max=row["limit"],status=row["status"],flags=row["flags"],
                intervals=unique, repeated_intervals=repeated, clock_count_mismatch=mismatch,
                fixed=complete, dates_projected=projected, source=page["source"],page=page["number"],
                row_in_level=rank, retrieved=page["retrieved"], calendar_source=CALENDAR,
                registration_verified=None, seat_available=None, shared_seat_pool=None,
                authorized_links=None, class_id=None, enrollment_count=None, room=None)


def _load(folder):
    root = Path(folder)
    if not root.is_dir():
        raise ValueError("Supply a directory of local, whitelisted observations")
    profile = load_profiles()["jhu.edu"]
    manifest, lookup, expected = [], {}, set()
    for key in LEVELS:
        total, number = None, 1
        while total is None or (number-1)*SIZE < total:
            file = root/f"{key}-{number:03}.json"
            expected.add(file.name)
            page = json.loads(file.read_text("utf8"))
            if total is None:
                total = page["total"]
            _page(page,key,number,total)
            for rank, record in enumerate(page["rows"],page["first"]):
                row = _row(record,page,rank,profile)
                sid = row["course"],row["section"]
                if sid in lookup:
                    raise ValueError("Repeated section key across pages or levels. Investigate before using.")
                lookup[sid] = row
            manifest.append(dict(level=key,number=number,first=page["first"],last=page["last"],
                                 total=total,retrieved=page["retrieved"],sha256=_digest(page["rows"])))
            number += 1
    actual = {f.name for key in LEVELS for f in root.glob(key+"-*.json")}
    if expected != actual:
        raise ValueError("Extra level pages")
    rows = list(lookup.values())
    _reference(rows)
    return rows, manifest


def _reference(rows):
    # The term search still lists sections called Canceled by the department.
    # Match old building labels only to unambiguous, identical clock intervals.
    previous = {(r["course"], r["section"]): r for r in
                term_tables.sections("jhu.edu",include_canceled=True)}
    department = {(r["course"],r["section"]): r for r in hopkins_cs.facts()}
    for row in rows:
        old = previous.get((row["course"],row["section"]))
        card = department.get((row["course"],row["section"]))
        row["prior_status"] = old["status"] if old else None
        row["prior_source"] = old["source"] if old else None
        row["prior_retrieved"] = old["retrieved"] if old else None
        known = row["status"] in ("Cancelled","Canceled") or (old and old["canceled"])
        row["known_canceled"] = True if known else None
        row["cs_reference"] = card["source"] if card else None
        row["department_limit"] = card["department_limit"] if card else None
        holds = []
        if known:
            holds.append("reported_canceled")
        if card and card["struck"]:
            holds.append("struck_in_department")
        if card and row["section_max"]!=card["department_limit"]:
            holds.append("disputed_limit")
        if old and old["section_max"]!=row["section_max"]:
            holds.append("earlier_limit_differs")
        if row["section_max"] is None:
            holds.append("no_limit")
        if not row["dates_projected"]:
            holds.append("missing_projected_dates")
        row["review_fields"] = holds
        for part in row["intervals"]:
            part["prior_place"] = None
            if old and not known and part["days"]:
                match = [ref for ref in old["groups"] if all(
                    part[k]==ref[k] for k in ("days","start","end"))]
                if len(match) == 1:
                    part["prior_place"] = match[0]["place"]


def sections(folder, *, include_canceled=False):
    """Check both complete levels first. Known cancellations are suppressed by default."""
    return (r for r in _load(folder)[0] if include_canceled or not r["known_canceled"])


def _flatten(rows):
    for r in rows:
        base = {k:v for k,v in r.items() if k != "intervals"}
        for i, interval in enumerate(r["intervals"],1):
            yield dict(base, **interval, interval_index=i, interval_count=len(r["intervals"]))


def meetings(folder, *, include_canceled=False):
    """A row with no published Schedule remains in sections() only. Never sum capacities here."""
    return _flatten(sections(folder,include_canceled=include_canceled))


def _compare_math(rows):
    now = {(r["course"],r["section"]):r for r in rows}
    earlier = list(term_tables.sections("jhu.edu",include_canceled=True))
    active = [r for r in earlier if not r["canceled"]]
    pairs = [(r,now[(r["course"],r["section"])]) for r in active if (r["course"],r["section"]) in now]
    canceled = sum((r["course"],r["section"]) in now for r in earlier if r["canceled"])
    def clocks(group):
        return {(m["days"],m["start"],m["end"]) for m in group if m["days"]}
    timed = [(a,b) for a,b in pairs if clocks(a["groups"]) and clocks(b["intervals"])]
    return dict(earlier=len(earlier), active=len(active), same_code_section=len(pairs),
                absent_active=len(active)-len(pairs), canceled_in_search=canceled,
                same_public_limit=sum(a["section_max"] is not None and a["section_max"] == b["section_max"]
                                      for a,b in pairs),
                both_timed=len(timed), identical_weekly_sets=sum(
                    clocks(a["groups"])==clocks(b["intervals"]) for a,b in timed),
                earlier_source=earlier[0]["source"],earlier_retrieved=earlier[0]["retrieved"])


def _counts(rows):
    return dict(sections=len(rows),courses=len({r["course"] for r in rows}),
                explicit_limits=sum(r["section_max"] is not None for r in rows),
                fixed=sum(r["fixed"] for r in rows),projected=sum(r["dates_projected"] for r in rows),
                schedule_lines=sum(len(r["intervals"]) for r in rows),
                known_canceled=sum(bool(r["known_canceled"]) for r in rows),
                unknown_status=sum(r["status"] is r["prior_status"] is None for r in rows),
                dated_limit_screen=sum(not r["review_fields"] for r in rows),
                multiple_intervals=sum(len(r["intervals"])>1 for r in rows),
                multi_department=sum(len(r["departments"])>1 for r in rows),
                restrictions_flag=sum("restricted" in r["flags"] for r in rows))


def _strata(rows,field):
    groups = defaultdict(list)
    for row in rows:
        labels = row[field] if isinstance(row[field],list) else [row[field]]
        for label in set(labels) or {None}:
            groups[label or "unspecified"].append(row)
    return {k:_counts(v) for k,v in sorted(groups.items())}


def _summarize(rows, manifest):
    clocks = list(_flatten(rows))
    retained = [r for r in rows if not r["known_canceled"]]
    facet_check = {k:sum(r["level"]==v for r in rows)==FACETS["counts"][v] for k,v in LEVELS.items()}
    return dict(school_id="jhu.edu",term="2026-fall",calendar=CALENDAR,peabody_calendar=PEABODY,
                prior_facet_observation=FACETS, matches_earlier_facets=facet_check, checked_days=sorted({
                    p["retrieved"][:10] for p in manifest}),
                search_urls={k:_source(v,1) for k,v in LEVELS.items()}, pages=manifest,
                totals=_counts(rows),excluding_known_canceled=_counts(retained),
                earlier_location_refs=sum(bool(c["prior_place"]) for c in clocks),
                source_rows=sum(p["last"]-p["first"]+1 for p in manifest),
                missing_limits=sum(r["section_max"] is None for r in rows),
                missing_credits=sum(r["credits"] is None for r in rows),
                empty_schedule=sum(not r["intervals"] for r in rows),
                repeated_intervals=sum(r["repeated_intervals"] for r in rows),
                clock_count_mismatch=sum(r["clock_count_mismatch"] for r in rows),
                review_fields=dict(sorted(Counter(k for r in rows for k in r["review_fields"]).items())),
                tba_intervals=sum(m["tba"] for m in clocks),
                dated_and_timed=sum(bool(m["days"]) for m in clocks),
                distinct_windows=len({(m["first"],m["last"]) for m in clocks}),
                components=dict(sorted(Counter(m["component"] or "unspecified" for m in clocks).items())),
                flags=dict(sorted(Counter(k for r in rows for k in r["flags"]).items())),
                breakdown={k:_strata(rows,k) for k in ("level","school","departments","location","method","subterm")},
                math_check=_compare_math(rows),actual_availability=None,student_demand=None)


def summary(folder=None):
    """Defaults to the aggregate. Supplying a folder always recomputes the audit."""
    return json.loads(DATA.read_text("utf8")) if folder is None else _summarize(*_load(folder))


def progress_rows():
    report = summary()
    yield dict(school_id="jhu.edu", term="2026-fall", scenario_id="jhu_public_undergraduate_search",
               run_id="jhu-two-levels-v1-20261226", evidence_type="real_partial",status="reference_only",
               blocker="two_explicit_levels_only_no_individual_eligibility_rooms_or_seat_availability",
               artifact_path="university/policies/HOPKINS.md", coverage=report["totals"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--folder",type=Path)
    cli.add_argument("--audit",type=Path)
    cli.add_argument("--compare",action="store_true")
    opts = cli.parse_args()
    if (opts.audit or opts.compare) and not opts.folder:
        cli.error("Both audit and comparison require a local source folder")
    report = summary(opts.folder)
    if opts.audit:
        with opts.audit.open("x",encoding="utf8") as stream:
            json.dump(report,stream,ensure_ascii=False,indent=2,sort_keys=True)
            stream.write("\n")
    if opts.compare:
        reference = summary()
        def stable(obj):
            obj = dict(obj)
            obj.pop("checked_days",None)
            obj["pages"] = [{k:v for k,v in p.items() if k!="retrieved"} for p in obj["pages"]]
            return obj
        if stable(report) != stable(reference):
            raise SystemExit("Page facts, denominator or counts differ. Keep a separate version.")
    print(json.dumps({k:report[k] for k in ("totals","math_check","components","flags")},indent=2))
