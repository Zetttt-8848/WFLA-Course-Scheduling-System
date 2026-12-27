"""Blair catalog year 2026-27. Read semester-hour cells separately from course labels."""
from __future__ import annotations

from collections import defaultdict
import re

from ...verify import require

# Published page, first and last y in points rounded to nearest integer, directory key.
BOUNDS = {
    "performance": (8, 129, 349, "performance"),
    "composition": (8, 395, 616, "composition"),
    "integrated": (9, 119, 423, "integrated"),
    "jazz": (9, 478, 699, "jazz"),
    "instrumental_teacher": (17, 142, 639, "teacher"),
    "vocal_teacher": (20, 156, 653, "teacher"),
    "arts": (30, 366, 697, "arts"),
    "owen": (38, 225, 593, None),
}
DEGREES = {"performance": "Music Performance", "composition": "Music Composition",
           "integrated": "Music Integrated Studies", "jazz": "Jazz Studies",
           "teacher": "Music Education (Blair-to-Peabody)", "arts": "Musical Arts"}
YEARS = ["FIRST YEAR", "SOPHOMORE YEAR", "JUNIOR YEAR", "SENIOR YEAR"]
SEASONS = ("fall", "spring")
SUBJECT = r"(?:MUKH|MUTH|MTEC|MUSE|MUSL|MUSO|COMP|JAZZ|MUED|EDUC|SPED|GTR|MCON|PIAN|MPED|BUS|ECON)"
NO = r"\d{4}W?"
LABEL = re.compile(r"\b("+SUBJECT+r") ("+NO+r")\b")
ORDER = re.compile(r"^("+SUBJECT+r") ("+NO+r")(?:-|, |; |/)(\d{4}W?|\d{3}x)\b")
RANGES = ("MUED 1020-1040", "MUED 1010-1040", "MUSL 3220-3240", "MUSL 3220-40")
CHECKLIST = {10: "brass", 11: "composition", 12: "harp", 13: "integrated", 14: "integrated",
             15: "instrumental_teacher", 16: "instrumental_teacher", 18: "vocal_teacher",
             19: "vocal_teacher", 21: "jazz", 22: "percussion", 23: "piano",
             24: "strings", 25: "voice", 26: "woodwinds", 27: "arts", 28: "arts", 29: "arts"}


def rowmap(page):
    lines = defaultdict(list)
    for x, y, _, _, token, *_ in page.get_text("words"):
        lines[round(y)].append((round(x), token))
    return ((y, sorted(line)) for y, line in sorted(lines.items()))


def interval(q):
    parts = [float(v) if "." in v else int(v) for v in q.split("-")]
    require(1 <= len(parts) <= 2 and 0 <= parts[0] <= parts[-1], "invalid credit interval")
    return [parts[0], parts[-1]]


def slot(s, y, j, printed, n):
    x = {"y": y, "printed": printed, "codes": []}
    if printed == "***":
        require((n, y, j) == (38, 584, 1), "unexpected footnote")
        return {**x, "kind": "outside_degree", "units": None, "area": "owen"}
    x["units"] = [0, 1] if printed == "(1)" else interval(printed)
    s = s.lstrip("*")
    if s.startswith(RANGES):
        return {**x, "kind": "range", "pattern": " ".join(s.split()[:2])}
    if s.startswith("xxxx "):
        return {**x, "kind": "subject_needed", "pattern": "xxxx "+s.split()[1]}
    if s.startswith("MUSE 1020 or 2120"):
        return {**x, "kind": "one_of", "codes": ["MUSE 1020", "MUSE 2120"]}
    if s.startswith("MUSE Conducted"):
        return {**x, "kind": "menu_mentions", "labels": ["MUSE 1010", "MUSE 1020", "MUSE 2120"]}
    if s.startswith("PIAN 1100/MUED 1080"):
        return {**x, "kind": "slash_review", "labels": ["PIAN 1100", "MUED 1080"]}
    if s.startswith(("Lib.Arts; MUED", "Soc Sci; MUED")):
        return {**x, "kind": "paired_category", "labels": ["MUED 2100"], "review": "mixed_category_code"}
    if s.startswith("Free Elective/MUSO"):
        if j == 1:
            return {**x, "kind": "conditional", "labels": ["MUSO 1201"], "condition": "voice"}
        return {**x, "kind": "category", "area": "free"}
    if n == 38 and y in (428, 437, 510):
        labels = {428: ["ECON 1010", "ECON 1020"], 437: ["BUS 2100"], 510: ["ECON 3012"]}
        return {**x, "kind": "paired_category", "labels": labels[y], "review": "mixed_category_code"}
    match = ORDER.match(s)
    if match:
        sub, a, b = match.groups()
        labels = [f"{sub} {a}", f"{sub} {b}"]
        if sub == "MCON":
            return {**x, "kind": "slash_review", "labels": labels}
        if sub == "MUSL" and n in {17, 20}:
            return {**x, "kind": "conflicting_pair", "labels": labels, "review": "number_title_order_conflict"}
        if labels[j].endswith("x"):
            return {**x, "kind": "wildcard", "pattern": labels[j], "pair": labels}
        return {**x, "kind": "ordered", "codes": [labels[j]], "pair": labels}
    if match := LABEL.match(s):
        require(len(LABEL.findall(s)) == 1, f"compound course {n}/{y}")
        return {**x, "kind": "named", "codes": [match[0]]}
    for prefix, area in [
        ("MUSE Co", "chamber_corequisite"), ("MUSE Chamber", "chamber_instrumental"),
        ("MUSE Ensemble", "ensemble"), ("MPED", "pedagogy"), ("MUED Seminar", "music_ed_seminar"),
        ("Liberal Arts or", "liberal_or_area"), ("Liberal Arts/", "liberal_or_elective"),
        ("Liberal Arts", "liberal_arts"), ("Music electives", "music_liberal_or_area"),
        ("Foreign Language", "language"), ("Free elective", "free"), ("Free Elective", "free"),
        ("Owen Coursework", "owen"),
    ]:
        if s.startswith(prefix):
            return {**x, "kind": "category", "area": area}
    raise ValueError(f"unreviewed row at {n}/{y}")


def grid(book, key):
    n, start, stop, k = BOUNDS[key]
    terms = []
    current = None
    context = False
    for y, words in rowmap(book[n-1]):
        if not start <= y <= stop:
            continue
        left = " ".join(t for x, t in words if x < 405)
        right = [(x, t) for x, t in words if x >= 405]
        if left in YEARS:
            year = YEARS.index(left)+1
            current = [{"year": year, "season": s, "items": [], "specific_area": []} for s in SEASONS]
            terms.extend(current)
            context = False
            continue
        if left == "Specific areas:":
            context = True
            continue
        if not right:
            require(left.startswith(("All students", "ECON 1010")), f"unplaced {n}/{y}")
            continue
        require(len(right) == 2 and right[0][0] < 450 <= right[1][0], f"columns at {n}/{y}")
        for j, (_, printed) in enumerate(right):
            t = current[j]
            if not left:
                t.update(total=interval(printed), total_y=y)
                continue
            if printed in ("-", "--", "–", "—"):
                continue
            item = slot(left, y, j, printed, n)
            if context:
                item["applies_to"] = next(v for prefix, v in [
                    ("MUSE", "instrumental"), ("MUSO 14", "voice"), ("xxxx", "composition"),
                    ("MUSO 1130", "percussion")] if left.startswith(prefix))
            t["specific_area" if context else "items"].append(item)
    require(len(terms) in (4, 8) and all(t.get("total") for t in terms), f"semester coverage {key}")
    return {"id": key, "key": k, "page": n, "edition": "2026-27", "terms": terms}


def rotation(page):
    records = []
    for y, pieces in rowmap(page):
        line = " ".join(t for x, t in pieces)
        if not re.match(r"(?:MREP|MUED|MPED) \d{4}", line):
            continue
        dates = re.search(r"([FS](?:all |pring )?\d\d) ([FS](?:all |pring )?\d\d) ((?:Every|Alternate) .+)$", line)
        require(dates, f"course cadence {y}")
        def date(t):
            return ["fall" if t[0] == "F" else "spring", 2000+int(t[-2:])]
        code = " ".join(line.split()[:2])
        records.append({"code": code, "y": y, "last": date(dates[1]), "next": date(dates[2]),
                        "cadence": dates[3].lower().replace(" ", "_"),
                        "instrument": {541: "strings", 554: "bass"}.get(y) if code == "MREP 2130" else None})
    require(len(records) == 22, "course rotation count")
    return records


def checklist(book):
    for n, key in CHECKLIST.items():
        for i, s in enumerate(book[n-1].get_text().splitlines(), 1):
            codes = [m[0] for m in LABEL.finditer(" ".join(s.split()))]
            if codes:
                yield {"page": n, "line": i, "track": key, "codes": codes,
                       "context": [tag for word, tag in [("prereq", "prerequisite"), ("coreq", "corequisite"),
                              ("semester", "timing"), ("also counted", "overlap")] if word in s.lower()]}


def rules():
    return {
        "basis": {"page": 6, "governing_catalog": ["entry", "graduation"],
                  "BMus": {"units": 126, "minimum_music": 80},
                  "BMusArts": {"units": 126, "minimum_music": 63, "specific_discipline_outside_music": 18,
                               "detail_page": 27}},
        "guidance_at_entry": {"pages": [8, 9], "without_keyboard_experience": "MUKH 1130"},
        "Y1": {"page": 42, "fall": "MUSL 2100", "spring": "MUSL 2200W"},
        "conducting": {"pages": [15, 21, 27], "code": "MCON 3000",
                       "before_all_of": [["MUKH 1134", "MUKH 2134"], ["MUTH 2220"], ["MUTH 2400"]]},
        "jazz": {"page": 21, "aural_IV": "MUTH 2446", "keyboard_last": "MUKH 1135",
                 "review": "conducting_prerequisite_lists_different_keyboard_codes"},
        "education": {
            "track": "integrated_teacher_education", "degree": "BMus", "page": 39,
            "review": {"year": 3, "season": "fall", "due_month_day": "10-01", "gpa_min": 2.5,
                       "min_grade": "C-", "other_liberal_core_courses": 2, "interview": True,
                       "courses": ["EDUC 1220", "SPED 1210", "MUTH 2200", "MUTH 2220", "MUSL 2200W", "MUED 3870"]},
            "year_5": {"degree": "MEd", "requires_separate_admission": True, "outside_scope": True},
            "adjust_electives": {"instrumental_teacher": {"page": 17, "percussion": {"MUSO 1130": 1},
                                                          "composition": {"performance_terms": 8, "units": 8}},
                                 "vocal_teacher": {"page": 20, "composition": {"performance_terms": 8, "units": 8}}}},
        "owen": {"page": 38, "spring_Y4": "owen_registration", "spring_Y4_owen_hours_apply_to_bmusarts": False},
    }


def audit(plan):
    """Check credit sums and first-year ordering without modifying a published grid."""
    terms = []
    for t in plan["terms"]:
        units = [sum(x["units"][j] for x in t["items"] if x["units"] is not None) for j in (0, 1)]
        a, b = units
        c, d = t["total"]
        state = "equal" if units == t["total"] else "overlap" if max(a, c) <= min(b, d) else "disjoint"
        order = None
        if t["year"] == 1:
            expected = rules()["Y1"][t["season"]]
            codes = [s for row in t["items"] for s in row["codes"] if s in ("MUSL 2100", "MUSL 2200W")]
            order = {"page42": expected, "grid": codes, "status": "title_label_review" if not codes else
                     "consistent" if expected in codes else "other_semester"}
        terms.append({"year": t["year"], "season": t["season"], "computed": units, "stated": t["total"],
                      "arithmetic": state, "year_one_music_history": order})
    return {"id": plan["id"], "terms": terms}
