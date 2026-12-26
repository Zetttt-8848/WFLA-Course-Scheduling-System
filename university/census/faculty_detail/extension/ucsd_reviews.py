"""Independent academic review data: service enrollments, majors and teaching assignments at UCSD."""

from __future__ import annotations

import re
import time

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "ucsd_reviews.json"
ROOT = "https://undergrad.ucsd.edu/_files/dept-reviews/"
PAGES = {
    "Mathematics": ("Math_2016-17_ug%20review.pdf", [3]),
    "Bioengineering": ("Bioengineering_2016-17_ug-program-review.pdf", [3]),
    "Biology": ("BIOL_2014-15_ugreview.pdf", [3, 10]),
    "Linguistics": ("Linguistics_2017-18_ugreview.pdf", [2]),
}


def _capture(pattern, text):
    match = re.search(pattern, text)
    check(match, f"UCSD review changed: {pattern[:35]}")
    return [int(x.replace(",", "")) for x in match.groups()]


def _math(s):
    m12, m16, f12, f16, ratio = _capture(
        r"2012-2016,.*?undergraduate math majors from (\d+) to (\d+) \(>318% increase\), "
        r"but the number of faculty increased by only two - from (\d+) to (\d+)\. "
        r"As of 2016, the ratio of undergraduate math majors to faculty is (\d+):1", s)
    enrolled, service = _capture(
        r"service teaching to the whole campus, with approximately ([\d,]+) students enrolled per year "
        r"\((\d+):1 student to math faculty ratio\)", s)
    usual, = _capture(r"standard faculty course load is (\d+) per year, with no credit for mentoring Ph.D.", s)
    check("includes statistics" in s and "Most lower-division classes are taught by Lectures and Visitors" in s, "Scope")
    return {"review": "2016-17", "includes_statistics": True,
            "majors_and_faculty": {"2012": [m12, f12], "2016": [m16, f16]},
            "majors_per_faculty_reported_2016": ratio, "annual_service_enrollment_approx": enrolled,
            "annual_service_ratio_reported": service, "nonmajor_count": None, "standard_courses_per_year": usual}


def _bioeng(s):
    lo, hi, lec = _capture(r"self-study document states that the average teaching load is (\d+)-(\d+) courses/year,"
                           r".*?closer to (\d+) standard lecture courses per year", s)
    ug, grad = _capture(r"Faculty teaching averages (\d+)% undergraduate courses and (\d+)% graduate courses", s)
    majors = _capture(
        r"four separate tracks offered by the department: \(1\) Bioengineering \((\d+) majors\), "
        r"\(2\) Bioengineering: Biotechnology \((\d+) majors\), \(3\) Bioengineering: Bioinformatics "
        r"\((\d+) majors\), and \(4\) Bioengineering: BioSystems \((\d+) majors\)", s)
    check("bioinformatics track is shared with Computer Science and Engineering and the Division of Biological Sciences"
          in s and "teaching release in the first two years" in s, "Joint program or instructor scope")
    return {"review": "2016-17", "track_majors": dict(zip(
        ["Bioengineering", "Biotechnology", "Bioinformatics", "BioSystems"], majors)),
        "student_census_term": None, "joint_track": "Bioinformatics", "other_unit_attribution": None,
        "self_study_mean_courses_per_year_range": [lo, hi], "annual_standard_lecture_mean_approx": lec,
        "mean_teaching_course_mix_pct": {"undergraduate": ug, "graduate": grad}, "early_career_releases": True}


def _biol(s, end):
    majors, teaching = _capture(r"Division currently has approximately (\d+) majors\. Ladder-rank faculty teach "
                                r"approximately 1\.5 courses per year\..*?Teaching faculty teach (\d+) courses per year", s)
    check("half of a graduate seminar, or half of a smaller upper-division undergraduate course" in s, "Shared load")
    repeated, = _capture(r"high LSOE teaching load \((\d+) courses, vs\. research faculty’s load of 1\.5\)", end)
    return {"review": "2014-15", "majors_approx": majors, "ladder_rank_courses_per_year_approx": "1.5",
            "teaching_faculty_courses_per_year": teaching, "lsoe_courses_check": repeated,
            "research_faculty_courses_check": "1.5", "undergraduate_only_teaching": None}


def _ling(s):
    m, f, annual, lo, hi = _capture(
        r"current enrollment of approximately (\d+) majors.*?approximately (\d+) faculty members\. "
        r"The expected workload for regular faculty is (\d+) courses per year \(typically (\d+) - (\d+) undergraduate",
        s)
    ug, llp, hlp = _capture(
        r"\(2016-2017\), undergraduate linguistics courses had annual enrollments \(majors and non-majors\) "
        r"of ([\d,]+) students\. The LLP courses provided an additional ([\d,]+) total enrollments while "
        r"the HLP courses provided another (\d+)", s)
    check("majority of students enrolled in Linguistics courses are non-majors" in s
          and "Revelle and Eleanor Roosevelt Colleges utilize" in s and "many faculty cannot teach so many courses" in s,
          "Linguistics scope")
    return {"review": "2017-18", "current_majors_approx": m, "eight_year_stable_faculty_approx": f,
            "expected_courses_per_year": annual, "typical_undergraduate_courses_range": [lo, hi],
            "enrollment_year": "2016-17", "annual_enrollments": {"undergraduate_linguistics": ug,
            "LLP": llp, "HLP": hlp}, "nonmajor_count": None, "home_college_split": None}


def collect():
    result = {"school_id": "ucsd.edu", "departments": {}, "sources": {}}
    import pymupdf
    for name, fn in [("Mathematics", _math), ("Bioengineering", _bioeng), ("Biology", _biol), ("Linguistics", _ling)]:
        if result["sources"]:
            time.sleep(1)
        pdf, pages = PAGES[name]
        url = ROOT + pdf
        raw = get(url)
        check(raw.startswith(b"%PDF-"), "Expected UCSD PDF")
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            selected = [" ".join(doc[p - 1].get_text().split()) for p in pages]
        facts = {"pdf_pages": pages, **fn(*selected)}
        result["departments"][name] = facts
        result["sources"][name] = source_record(url, raw, facts)
    return result


def validate(d):
    parts = d["departments"]
    check(d["school_id"] == "ucsd.edu" and set(parts) == set(d["sources"]) == set(PAGES), "Review coverage")
    for unit, (path, pages) in PAGES.items():
        s = d["sources"][unit]
        x = parts[unit]
        check(s["url"] == ROOT + path and s["selected_sha256"] == digest(x)
              and x["pdf_pages"] == pages and x["review"] in path, unit)
    a, b, c, e = (parts[u] for u in PAGES)
    (m0, f0), (m1, f1) = (a["majors_and_faculty"][year] for year in ("2012", "2016"))
    check((m0, f0, m1, f1) == (572, 53, 2395, 55) and 100*(m1-m0) > 318*m0 and f1-f0 == 2
          and (2*m1+f1)//(2*f1) == a["majors_per_faculty_reported_2016"] == 44 and a["nonmajor_count"] is None,
          "Mathematics endpoints")
    mix, tracks = b["mean_teaching_course_mix_pct"], b["track_majors"]
    check(sum(mix.values()) == 100 and mix["undergraduate"] == 50 and len(tracks) == 4 and
          tracks[b["joint_track"]] == 133 and sum(tracks.values()) == 629 and
          b["other_unit_attribution"] is None and b["student_census_term"] is None, "Bioengineering")
    check(c["teaching_faculty_courses_per_year"] == c["lsoe_courses_check"] == 6 and
          c["ladder_rank_courses_per_year_approx"] == c["research_faculty_courses_check"] == "1.5"
          and c["undergraduate_only_teaching"] is None, "Biology workload")
    counts = e["annual_enrollments"]
    check(counts == {"undergraduate_linguistics": 2883, "LLP": 2215, "HLP": 359}
          and e["enrollment_year"] == "2016-17" and e["review"] == "2017-18"
          and e["nonmajor_count"] is None and e["home_college_split"] is None, "Linguistics")
    return [
        {"term": "2012", "math_majors": m0, "math_faculty": f0},
        {"term": "2016", "math_majors": m1, "math_faculty": f1},
        {"term": "2014-15 review", "biology_ladder_courses_approx": c["ladder_rank_courses_per_year_approx"],
         "biology_teaching_faculty_courses": c["teaching_faculty_courses_per_year"]},
        {"term": "2016-17 review", "bioengineering_track_entries": sum(tracks.values()),
         "bioengineering_mean_ug_course_mix_pct": mix["undergraduate"],
         "math_standard_courses": a["standard_courses_per_year"], "actual_ug_load": None},
        {"term": "2016-17", "linguistics_enrollments_3_categories": sum(counts.values()),
         "home_unit_breakdown": None, "distinct_students": None},
        {"term": "2017-18 review", "linguistics_expected_courses": e["expected_courses_per_year"],
         "typical_ug_courses_range": e["typical_undergraduate_courses_range"], "actual_ug_load": None},
    ]


def references():
    d = read(FILE)
    validate(d)
    return d["departments"]


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "ucsd_historical_department_reviews", FILE,
                        "historic_mixed_units_no_pooled_headcount_or_current_capacity")


if __name__ == "__main__":
    cli(FILE, validate, collect)
