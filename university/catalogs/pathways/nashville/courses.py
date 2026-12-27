"""Link exact course headings only. Catalog clauses retain edition and non-course gates."""
from __future__ import annotations

from collections import defaultdict
import re

from ...verify import require
from .peabody import expand

HEADER = re.compile(r"^([A-Z]{2,6}(?:-[A-Z]{2})?)\s*([1-9]\d{3}[A-Z]?)\s*-\s")
UNITS = re.compile(r"\[(\d*\.\d+|\d+)(?:\s*[-–]\s*(\d*\.\d+|\d+))?\]")
TAGS = {
    "pre": r"\bpre[ -]?req", "co": r"\bco[ -]?req", "consent": r"consent|permission|approval",
    "standing": r"limited to|open only|junior|senior|sophomore|first.year",
    "repeat": r"repeat", "restriction": r"not open|no credit|not eligible|exclu|credit for",
    "concurrent": r"concurrent|co.enrol", "recommended": r"recommend",
}


def clauses():
    """All clauses apply conjunctively unless qualified. A clause names alternatives."""
    rules = defaultdict(list)

    def one(course, timing, *options, **meta):
        rules[course].append({"timing": timing, "any_of": list(options), **meta})

    def each(course, timing, *options, **meta):
        for name in options:
            one(course, timing, name, **meta)

    def pair(a, b):
        one(a, "same", b)
        one(b, "same", a)

    each("CHEM 2100", "before", "CHEM 1602", "CHEM 1602L")
    one("CHEM 2100", "same", "CHEM 2100L")
    one("CS 2212", "before", external=["one_cs_course", "two_calculus_semesters"])
    one("CS 1100", "exclude_prior", "CS 1104")
    for c, cap in (("CS 1100", 4), ("DS 1100", 4), ("CS 1101", 3)):
        one("CS 1104", "exclude_prior", c, exception="permission", combined_max_credit=cap)
    one("DS 1000", "standing", year_levels=["freshman", "sophomore", "junior"])
    one("DS 1000", "repeat_credit", "PSCI 2300")
    for num in (3214, 3215, 3216):
        c = f"EDUC {num}"
        one(c, "before", "EDUC 3212")
        each(c, "same", *(f"EDUC {v}" for v in (3214, 3215, 3216) if v != num))
    for c in ("EDUC 3240", "SSED 3240"):
        each(c, "same", *(v for v in ("EDUC 3240", "SSED 3240", "SCED 3240") if v != c))
    for c in ("EDUC 4952", "EDUC 4953", "SPED 4951"):
        one(c, "before", external=["student_teaching_admission"])
    one("SPED 4951", "same", "SPED 4950")
    for k in ("ENED", "MTED", "SCED", "SSED"):
        pair(k+" 3370", k+" 3371")
        one(k+" 3370", "before", "EDUC 3310", external=["instructor_permission"])
    one("MTED 3250", "before", "MTED 2200")
    one("MTED 3251", "before", "MTED 2200", review="MTED_2200_mentions_possible_concurrency")
    one("MTED 3251", "same", "MTED 3250")
    one("SPEDH 3871", "before", "SPED 1210")
    for num in (3308, 3318, 3328, 3338, 3358):
        c = f"SPEDH {num}"
        one(c, "before", "SPED 1210")
        if num in (3328, 3338, 3358):
            one(c, "before", review="second_subject_omitted", printed_number="3338" if num == 3358 else "3308")
        if num in (3318, 3338, 3358):
            one(c, "same", "SPED 3871", units=1, review="literal_prefix")
    pair("SPEDS 3661", "SPEDS 3667")
    one("SPEDS 3661", "before", "SPED 3871", terms=["fall", "spring"], review="literal_prefix")
    each("SPEDS 3667", "before", *expand("SPED", "1210 2120 2450"), *expand("SPEDS", "3300 3330 3312 3350"),
         review="first_block_literal_prefix")
    one("SPEDS 3312", "before", "SPED 2310")
    for c in ("SPEDS 3312", "SPEDS 3330"):
        one(c, "same", "SPEDS 3871")
    each("SPEDS 3871", "before", *expand("SPED", "1210 2110 2430"))
    each("SPEDS 3871", "same", "SPED 2310", "SPEDS 3330", if_season="fall", review="literal_prefix")
    each("SPEDS 3871", "same", "SPED 2450", "SPEDS 3312", "SPED 3328", if_season="spring", review="literal_prefix")
    for a, b in (("SPEDH 3348", "SPEDS 2430"), ("SPEDS 2430", "SPEDH 3348")):
        one(a, "exclude_prior", b, exception="permission", combined_max_credit=3)
    stats = ["PSY-PC 2110", "PSY 2100", "ECON 1500", "MATH 2810"]
    one("HOD 2260", "before", *stats, "MATH 2820")
    one("HOD 2100", "repeat_credit", "BUS 1400", may_substitute_in="business_minor")
    one("HOD 3200", "before", external=["introductory_statistics", "instructor_permission"])
    one("HODC 3262", "standing", year_levels=["sophomore", "junior", "senior"],
        external=["hod_major", "hod_minor"])
    each("HODC 3352", "before", "HOD 1300", "HOD 2100", "HOD 2500", external=["equivalent"])
    capstone = expand("HOD", "4950 4951 4952 4953")
    for c in ["HOD 4949"]+capstone:
        when = "before_or_same" if c == "HOD 4949" else "before"
        each(c, when, *expand("HOD", "1250 1300 2100 2500 2700"))
        one(c, when, "HOD 2400", if_structure="hod_track")
        if c in capstone:
            one(c, "before", "HOD 4949")
            each(c, "same", *(x for x in capstone if x != c))
    for c in ("HODE 3205", "HODE 3215"):
        one(c, "before", "HOD 2700", "PSCI 1100")
    for c in ("HODL 3204", "HODL 3234"):
        one(c, "same", "HOD 2100")
    one("HODL 3264", "before_or_same", "HOD 2100")
    one("HODL 3274", "before", "HODL 3204", "HODL 3234")
    one("PSY 2150", "before", "PSY 2100", "PSY-PC 2110")
    for c in ("NSC 3270", "PSY 3270", "PSY 4218"):
        one(c, "before", "DS 1100", *expand("CS", "1100 1101 1103 1104"), review="literal_slash",
            external=["advanced_programming"] if c != "PSY 4218" else [])
        if c != "PSY 4218":
            one(c, "before", "MATH 1200", "MATH 1300", external=["advanced_calculus"])
    one("NSC 3270", "no_credit_after", "NSC 6270", "PSY 6270")
    one("PSY 3840", "standing", year_levels=["junior", "senior"], term_units_max=3)
    for c in ("PSY 3840", "PSY-PC 3850", "PSY-PC 3860"):
        one(c, "before", external=["faculty_sponsor_permission"])
        one(c, "before", external=["undergraduate_director_permission"])
    for c in ("PSY 3980", "PSY 3981"):
        one(c, "standing", external=["department_honors"])
    one("PSY 3890", "before", "PSY 3750")
    one("PSY 3891", "before", "PSY 3120")
    for c in ("PSY 4998", "PSY 4999"):
        one(c, "before", "PSY 3980", "PSY 3981")
    one("PSY-PC 2120", "before", *stats, external=["ap_statistics_5"])
    for c in ("PSY-PC 2170", "PSY-PC 3722", "PSY-PC 3724"):
        # Keep an unordered bag, not an evaluated expression, when AND/OR precedence is unclear.
        refs = ["PSY-PC 2110", "PSY 2100", "PSY-PC 2120"] if c == "PSY-PC 3724" else (
            ["PSY-PC 1250", "PSY-PC 1205", "PSY-PC 1207", "PSY 1200"]+stats)
        one(c, "before", references=refs, review="mixed_and_or",
            ap_statistics_5_mentioned=c != "PSY-PC 3724")
    for c in ("PSY-PC 2250", "PSY-PC 2257", "PSY-PC 2400", "PSY-PC 2600", "PSY-PC 2200"):
        one(c, "before", "PSY-PC 1205", "PSY-PC 1207", "PSY-PC 2250" if c == "PSY-PC 2200" else "PSY-PC 1250",
            "PSY 1200", review="1205_1207_slash")
    one("PSY-PC 2500", "before", "PSY-PC 1250")
    one("PSY-PC 3180", "before", "PSY-PC 3130", "PSY-PC 3140")
    one("PSY-PC 3650", "before", "PSY 1200", "PSY 1250", "PSY-PC 1205", "PSY-PC 1207", "PSY-PC 1250")
    for n in (3980, 3981, 4998, 4999):
        one(f"PSY-PC {n}", "standing", external=["psychology_human_development_honors"],
            year_level="junior" if n < 4000 else "senior")
    # All music relations below are lookbacks to the older subject catalog, never
    # substituted for Blair 2026–27 handbook data or used to infer current eligibility.
    one("COMP 2301", "standing", external=["composition_major"])
    one("JAZZ 2100", "standing", external=["bmus_jazz", "bmusarts_jazz"])
    for n in range(2302, 2305):
        one(f"COMP {n}", "before", f"COMP {n-1}")
    for n in range(1131, 1135):
        extra = {"external": ["placement"]} if n < 1133 else {"recommended_min_grade": "C-"}
        one(f"MUKH {n}", "before", f"MUKH {n-1}", **extra)
        one(f"MUKH {n}", "exclude_prior", "MUKH 2133", "MUKH 2134")
    for a, b in ((2100, 2110), (2200, 2220), (2300, 2330)):
        pair(f"MUTH {a}", f"MUTH {b}")
    for target, dep, grade in ((2200, 2100, None), (2220, 2110, None), (2300, 2200, "C-"),
                               (2330, 2220, None), (2400, 2300, "C-"), (3110, 2100, "B-")):
        one(f"MUTH {target}", "before", f"MUTH {dep}", grade_min=grade)
    one("MUSL 2100", "exclude_prior", "MUSL 1100")
    for c in ("MUSL 2100", "MUSL 2200W"):
        choices = ["bmus", "bmusarts", "declared_second_major", "musical_literacy_with_instructor_permission"]
        if c == "MUSL 2200W":
            choices.append("declared_music_minor")
        one(c, "standing", external=choices)
    each("MUSL 3100", "before", "MUSL 2200W", "MUSL 2100", if_program="music_major_or_second",
         exception="instructor_permission")
    one("MUSL 3100", "before", "MUSL 2200W", "MUSL 1200", if_program="music_minor", exception="instructor_permission")
    for c in ("MUSO 1410", "MUSO 1420"):
        one(c, "before", "MUSO 1400", external=["instructor_permission"])
    one("MPED 3130", "same", "VOIC 4100", "VOIC 4200")
    one("MUED 2110", "before", "MUTH 2200")
    one("MUED 2110", "before", external=["instructor_approval"])
    one("MUED 3010", "before", "MUED 2100", former="MUED 2010")
    one("MUED 3871", "before", "MUED 3870")
    one("MUED 3872", "before", "MUED 3871")
    one("MUED 3872", "before", range_label="MUED 2110-2170", count=2)
    return dict(rules)


def targets(peabody, plans):
    result = defaultdict(set)
    for r in peabody:
        for g in r["groups"]:
            for row in g["rows"]:
                for code in row["codes"]:
                    result[code].add("peabody")
    for p in plans:
        if p["key"] is not None:
            for t in p["terms"]:
                for row in t["items"]+t["specific_area"]:
                    for code in row["codes"]:
                        result[code].add("blair_older_catalog_lookup")
    return result


def headings(doc):
    current = None
    for n in range(300, len(doc)+1):
        for i, text in enumerate(doc[n-1].get_text().splitlines(), 1):
            s = " ".join(text.split())
            if not s or s.startswith("Page "):
                continue
            if m := HEADER.match(s):
                if current:
                    yield (*current[:3], " ".join(current[3]))
                current = (m[1]+" "+m[2], n, i, [])
            elif current:
                current[3].append(s)
    if current:
        yield (*current[:3], " ".join(current[3]))


def definitions(doc, subjects):
    info = {}
    relations = clauses()
    for code, n, i, text in headings(doc):
        if code not in subjects:
            continue
        found = UNITS.findall(text)
        require(len(found) == 1 and code not in info and "Course Description" in text[:50], f"heading {code}")
        a, b = found[0]
        number = lambda v: float(v) if "." in v else int(v)
        rules = relations.get(code, [])
        for clause in rules:
            mentions = clause["any_of"]+clause.get("references", [])
            require(all(c.split()[1] in text for c in mentions), f"missing course number at {n} for {code}")
        info[code] = {"page": n, "line": i, "units": [number(a), number(b or a)],
                      "tags": [tag for tag, pattern in TAGS.items() if re.search(pattern, text, re.I)],
                      "clauses": rules}
    require(set(relations) <= set(info), "course not covered")
    for code in sorted(subjects):
        yield {"code": code, "roles": sorted(subjects[code]), "edition": "2025-26", "heading": info.get(code)}
