"""UW–Madison Fall 2026 FIG joint-registration templates. No inferred headcounts or seats."""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "wisconsin_figs.json"
URLS = {
    "catalog": "https://figs.wisc.edu/catalog/",
    "detail": "https://figs.wisc.edu/26fig01",
    "rules": "https://figs.wisc.edu/choose/",
    "introduction": "https://figs.wisc.edu/",
}
META = {
    "school_id": "wisc.edu", "term": "Fall 2026", "scope": "First-Year Interest Groups, Madison",
    "source_tables": {"catalog": "2026 FIG Catalog, table 75", "detail": "First linked detail, embedded table 76"},
    "selection": "Published group packages, including slots explicitly marked optional. Not registrations.",
    "units": "Credits per course within package. Registration number belongs to a course slot, not to every meeting.",
    "time": "Local recurring weekday clock times only. R Thursday. Both endpoints must state AM/PM.",
    "class_key": "Exact course label + component type + section. Not a cross-listing equivalence relation.",
    "missing": ["current student counts", "individual eligibility", "actual course pair enrollment",
                "confirmed quotas and capacity", "availability", "room assignments", "exceptions",
                "exact component dates", "travel times", "cross-listings", "instructor availability"],
}
RESERVATIONS = {
    "for students advised by the Letters & Science Honors Program": "LS_Honors_advised",
    "for students advised by the School of Education": "Education_advised",
    "for students admitted directly into the College of Engineering": "Engineering_direct_admission",
    "for students advised by the School of Nursing": "Nursing_advised",
}
CLOCK = re.compile(r"(?:(?P<kind>[A-Za-z]+) (?P<section>\d+): )?"
                   r"(?P<start>\d\d?:\d\d)(?P<m1> [ap]m)?\s*[–-]\s*"
                   r"(?P<end>\d\d?:\d\d)(?P<m2> [ap]m)? (?P<days>[MTWRF]+)")
SUBJECT = re.compile(r"[A-Za-z][A-Za-z0-9’+&\s\-,./()]* \d+[A-Z]?")


def soup(raw):
    from bs4 import BeautifulSoup
    return BeautifulSoup(raw, "html.parser")


def text(cell):
    return " ".join(cell.get_text(" ").split())


def flag(value):
    if not value:
        return None
    if value.startswith("If you are advised outside the School of Pharmacy, please contact") and \
            "for approval to enroll" in value:
        return "Pharmacy_external_advising_approval"
    check(value in RESERVATIONS, "Unfamiliar reservation")
    return RESERVATIONS[value]


def credits(s):
    match = re.fullmatch(r"(\d+)(?: \(or (\d+)\))?", s)
    check(match, "Unrecognized credit label")
    options = [int(k) for k in match.groups() if k]
    check(options == sorted(set(options)) and min(options) >= 1, "Credit options")
    return options


def read_rows(raw, number):
    html = soup(raw)
    if number == 75:
        check("2026 FIG Catalog" in text(html), "Catalog year")
    table, = html.select("table.wpDataTableID-" + str(number))
    head = [text(v) for v in table.select("tr")[0].select("th,td")]
    check(len(head) == len(set(head)), "Duplicate fields")
    for tr in table.select("tbody tr"):
        cells = tr.find_all("td", recursive=False)
        check(len(cells) == len(head), "Row width")

        def value(k):
            return text(cells[head.index(k)])

        key = value("fig_id")
        check(key.isdigit(), "FIG id")
        yield key, value


def catalog(raw):
    rows = {}
    for key, value in read_rows(raw, 75):
        subjects = []
        for i in range(1, 5):
            entry = value(f"class{i}_subject_url")
            if entry:
                check(i == len(subjects)+1, "Internal gap")
                subjects.append(entry.removeprefix("+ "))
        check(key not in rows and value("FIG has two classes") in ("", "yes"), "Catalog label")
        check(not value("open seats"), "Open seats field changed. Review separately.")
        rows[key] = {"credits": credits(value("credits")), "subjects": subjects,
                     "two": value("FIG has two classes") == "yes", "restriction": flag(value("reserved"))}
    return rows


def supplemental_note(value):
    if not value:
        return None, None
    if value == "Includes 25 hours of community-based learning outside the classroom.":
        return None, 25
    notes = {"Plant Science 372": ("Plant Science 372", 11),
             "Scandinavian language": ("Scandinavian Studies", 10), "Art 508": ("Art Department 508", 10)}
    for start, (label, maximum) in notes.items():
        if value.startswith(start + " is optional for ") and value.endswith(f"({maximum} total)."):
            return label, None
    raise ValueError("Unrecognized optional or community-learning information")


def detail(raw):
    rows = {}
    for key, value in read_rows(raw, 76):
        check(key not in rows and value("fig") == "26fig" + key.zfill(2), "Details ID")
        elective, outside = supplemental_note(value("extra"))
        slots = []
        for i in range(1, 5):
            course, meetings, credit, code = [value(f"class{i}_" + tail) for tail in
                                              ("subjectcourse", "meeting", "credit", "classnumber")]
            if not course:
                check(not any([meetings, credit, code]), "Incomplete blank")
                continue
            check(i == len(slots)+1 and (SUBJECT.fullmatch(course) or course == "Scandinavian Studies"), "Course")
            check(re.fullmatch(r"\d+(?: cr)?", credit), "Credit value")
            check(re.fullmatch(r"\d{5}", code) or (not code and key == "52" and i == 3), "Class number")
            # Parse and audit the schedule before retaining only the course and time fields.
            split_meetings(meetings)
            slots.append({"course": course, "required": course != elective, "credits": int(credit.split()[0]),
                          "class_number": code or None, "meetings": meetings})
        check(sum(not s["required"] for s in slots) == int(elective is not None), "Optional slots")
        rows[key] = {"credits": credits(value("credits")), "restriction": flag(value("reserved")),
                     "community_hours": outside, "slots": slots}
    return rows


def rules(raw):
    page = text(soup(raw))
    for item in ("first-year students starting in Fall 2026", "simultaneously enroll in all of the classes",
                 "must enroll in these specific", "only available to students in the FIG",
                 "reserve equal numbers of seats", "You may be able to drop a single course",
                 "dropping a class within a FIG means dropping all classes", "not be able to enroll without permission"):
        check(item in page, "Program rules")
    return {"permission": True, "specific_sections": True, "simultaneous_enrollment": True,
            "main_seminar_restricted": True, "equal_reserved_seats_policy": True,
            "default_withdrawal": "all", "single_drop_possible_after_start": True}


def intro(raw):
    page = text(soup(raw))
    check("cohorts of twenty first-year" in page and "no FIGs for transfer students" in page and
          "same sections or labs" in page, "FIG scope")
    return {"nominal_group_size": 20, "transfer": False, "common_discussions_or_labs": True}


def minutes(hm, meridian):
    h, m = map(int, hm.split(":"))
    check(1 <= h <= 12 and 0 <= m < 60 and meridian in (" am", " pm"), "Clock")
    return (h % 12 + (12 if meridian == " pm" else 0)) * 60 + m


def split_meetings(text_value):
    """One alternative list per slot. Do not infer missing meridians or asynchronous status."""
    if text_value.startswith("Norwegian:"):
        alt = re.fullmatch(r"Norwegian: (LEC .+?) or (LEC .+?) Swedish: (LEC .+?) Danish: (LEC .+)", text_value)
        check(alt, "Language options")
        options = []
        for language, block in zip(("Norwegian", "Norwegian", "Swedish", "Danish"), alt.groups(), strict=True):
            check(CLOCK.fullmatch(block), "Language option format")
            row, = split_meetings(block)
            options.append({"language": language, "components": row["components"]})
        return options
    out = []
    for i, block in enumerate(text_value.split(" + ")):
        if block == "Discussion Section Optional":
            out.append({"status": "optional_discussion", "kind": "DIS", "section": None})
            continue
        if block in ("LEC 1: Online", "LEC: Online"):
            out.append({"status": "online_time_unknown", "kind": "LEC", "section": "1" if "1" in block else None})
            continue
        m = CLOCK.fullmatch(block)
        check(m and (m["kind"] or i > 0), "Unrecognized component")
        item = {"kind": m["kind"].upper() if m["kind"] else None, "section": m["section"], "days": m["days"]}
        check(item["kind"] in {"LEC", "DIS", "LAB", "SEM", None} and len(set(item["days"])) == len(item["days"]),
              "Meeting kind or days")
        if m["m1"] and m["m2"]:
            start, end = minutes(m["start"], m["m1"]), minutes(m["end"], m["m2"])
            check(start < end, "Minutes out of order")
            item.update(status="timed", start=start, end=end)
        else:
            item.update(status="meridian_missing")
        out.append(item)
    return [{"language": None, "components": out}]


def template(group):
    return {"credits": group["credits"], "restriction": group["restriction"],
            "community_hours": group["community_hours"], "headcount": None, "seat_limit": None,
            "slots": [{**slot, "alternatives": split_meetings(slot["meetings"])} for slot in group["slots"]]}


def overlap(rows):
    collisions = []
    for (slot1, block1, x), (slot2, block2, y) in combinations(rows, 2):
        common = "".join(c for c in x["days"] if c in y["days"])
        if common and x["start"] < y["end"] and y["start"] < x["end"]:
            collisions.append([slot1, block1, slot2, block2, common])
    return collisions


def reconcile(facts):
    catalog_rows, detail_rows = facts["catalog"], facts["detail"]
    check(set(catalog_rows) == set(detail_rows) and detail_rows, "Catalog coverage")
    num, lectures, pairs = defaultdict(list), defaultdict(list), Counter()
    n = Counter()
    known, uncertain, conflicts = [], {}, {}
    for key in sorted(detail_rows, key=int):
        row, base = detail_rows[key], catalog_rows[key]
        check(row["credits"] == base["credits"] and row["restriction"] == base["restriction"], key)
        plan = template(row)
        compulsory, errors, times = [], [], []
        min_units = max_units = 0
        for pos, (slot, subject) in enumerate(zip(plan["slots"], base["subjects"], strict=True), 1):
            name = slot["course"]
            check(name == subject or name.rsplit(" ", 1)[0] == subject, "Subject " + key)
            check(type(slot["credits"]) is int and slot["credits"] > 0 and type(slot["required"]) is bool, key)
            max_units += slot["credits"]
            n["slots"] += 1
            if not slot["required"]:
                n["optional_slots"] += 1
                continue
            code = slot["class_number"]
            check(code and code.isdigit() and len(slot["alternatives"]) == 1, key)
            num[code].append((key, name, slot["meetings"], slot["credits"]))
            min_units += slot["credits"]
            compulsory.append(name)
            for j, block in enumerate(slot["alternatives"][0]["components"], 1):
                status = block["status"]
                n[status] += 1
                if status == "optional_discussion":
                    continue
                if status != "timed":
                    errors.append([pos, j, status])
                    continue
                times.append((pos, j, block))
                if block["kind"]:
                    identity = (name, block["kind"], block["section"])
                    lectures[identity].append([key, code, block["days"], block["start"], block["end"]])
        check(sorted({min_units, max_units}) == row["credits"], "Package credit sum " + key)
        check(len(compulsory) in (2, 3) and (len(compulsory) == 2) == base["two"], "Compulsory size " + key)
        check(len(set(compulsory)) == len(compulsory), key)
        n[f"required_{len(compulsory)}"] += 1
        n["restriction_rows"] += int(plan["restriction"] is not None)
        n["community_rows"] += int(plan["community_hours"] is not None)
        pairs.update(combinations(sorted(compulsory), 2))
        if overlap(times):
            conflicts[key] = overlap(times)
        if errors:
            uncertain[key] = errors
        else:
            known.append(key)
    for code, grp in num.items():
        check(len({tuple(r[1:]) for r in grp}) == 1, "Class number conflict " + code)
    for identity, grp in lectures.items():
        check(len({tuple(r[2:]) for r in grp}) == 1, "Component conflict " + str(identity))
    shared = [{"course": course, "type": kind, "section": sec, "figs": [r[0] for r in rows],
               "class_numbers": [r[1] for r in rows]}
              for (course, kind, sec), rows in sorted(lectures.items()) if len(rows) > 1]
    return {"counts": dict(n), "complete_required_clocks": known, "unknown_required_clocks": uncertain,
            "overlaps_in_known_clocks": conflicts, "unique_required_class_numbers": len(num),
            "required_numbers_in_multiple_groups": {k: [r[0] for r in v] for k, v in num.items() if len(v) > 1},
            "shared_timed_components": shared, "distinct_required_courses": len({k for pair in pairs for k in pair}),
            "distinct_required_subject_pairs": len(pairs), "required_subject_pair_occurrences": sum(pairs.values())}


def collect():
    facts, sources = {}, {}
    handlers = {"catalog": catalog, "detail": detail, "rules": rules, "introduction": intro}
    with ThreadPoolExecutor(max_workers=2) as pool:
        for name, raw in zip(URLS, pool.map(get, URLS.values()), strict=True):
            facts[name] = handlers[name](raw)
            sources[name] = source_record(URLS[name], raw, facts[name])
    data = {**META, "sources": sources, "facts": facts, "controls": reconcile(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[k] == v for k, v in META.items()), "UW Fig metadata")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(URLS), "Group reports")
    for k, url in URLS.items():
        src = data["sources"][k]
        check(src["url"] == url and src["selected_sha256"] == digest(facts[k]), "Source " + k)
    controls = reconcile(facts)
    check(controls == data["controls"], "FIG clocks and credits")
    n = controls["counts"]
    return [{"term": data["term"], "packages": len(facts["detail"]), "mandatory_slots": n["slots"]-n["optional_slots"],
             "optional_slots": n["optional_slots"], "full_required_clock_sets": len(controls["complete_required_clocks"]),
             "known_clashes": len(controls["overlaps_in_known_clocks"]),
             "required_subject_pair_occurrences": controls["required_subject_pair_occurrences"],
             "repeated_registration_codes": len(controls["required_numbers_in_multiple_groups"]),
             "shared_timed_components": len(controls["shared_timed_components"]), "observed_people": None}]


def templates():
    """Return JSON-compatible package labels; unknown enrollment and seat limits are always null."""
    d = read(FILE)
    validate(d)
    c = d["controls"]
    for key, group in d["facts"]["detail"].items():
        yield {"school_id": d["school_id"], "term": d["term"], "fig": key, **template(group),
               "complete_required_clock": key in c["complete_required_clocks"],
               "overlaps_in_known_clocks": c["overlaps_in_known_clocks"].get(key, [])}


def pair_rows():
    """One record per required pair in a published package. Never multiply by nominal cohort size."""
    for g in templates():
        required = [slot for slot in g["slots"] if slot["required"]]
        for left, right in combinations(required, 2):
            yield {"school_id": g["school_id"], "term": g["term"], "fig": g["fig"], "headcount": None,
                   "course1": left["course"], "course2": right["course"], "class1": left["class_number"],
                   "class2": right["class_number"], "source": URLS["detail"]}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "wisconsin_fig_fall2026_grouped_registration_templates", FILE,
                        "official_group_plan_not_observed_enrollment_missing_capacity_and_rooms")


if __name__ == "__main__":
    cli(FILE, validate, collect)
