"""Edition-sensitive reference joins. Never treat a historical condition as a current registration rule."""
from __future__ import annotations

from collections import Counter

from . import rules, records
from ...model import packed
from ...verify import require

ANNUAL = ("https://lsa.umich.edu/content/dam/lsa-site-assets/documents/saa-documents/"
          "course-bulletin/LSA-Bulletin-2025-26.pdf")
LEGACY = {
    "ECON 251": {
        "page": 682, "statistics_grade_min": "C-",
        "statistics_one_of": ["ECON 249", "STATS 206", "STATS 250", "STATS 280", "ECON 451",
                              "IOE 265", "STATS 412", "STATS 426"],
        "other_group_grade_min": "C",
        "also_one_of": ["ECON 210", "MATH 115", "MATH 116", "MATH 121", "MATH 156", "MATH 185",
                        "MATH 186", "MATH 205", "MATH 215", "MATH 255", "MATH 256", "MATH 285", "MATH 295",
                        "MATH 296"]},
    "ECON 452": {
        "page": 685, "statistics_grade_min": "C-",
        "statistics_one_of": ["ECON 451", "ECON 453", "STATS 426"]},
}


def compare_pairs():
    for pair in rules.econ_method_pairs():
        prior = LEGACY.get(pair["econometrics"])
        relation = ("unobserved" if prior is None else
                    "listed" if pair["statistics"] in prior["statistics_one_of"] else "not_listed_in_group")
        yield {**pair, "role": "compare_one_prerequisite_group_only", "major_term": "Winter 2026 - Fall 2026",
               "legacy_edition": "2025-26", "legacy_relation": relation,
               "legacy_source": ANNUAL + "#page=" + str(prior["page"]) if prior else None,
               "current_eligibility": None}


def course_comparison():
    """Aggregate by exact course code only. No student trajectories or use of AP awards as course registrations."""
    from ..michigan.records import load_paths
    from university.policies.michigan import pathway_coverage

    plans = load_paths()
    version, = records.versions("Fall 2026", key="economics")
    require(version["program_id"] == plans["program_id"], "different program identity")
    credits = plans["listing_credits"]
    csp = {v["course"]: v for v in pathway_coverage()}
    require(credits.keys() == csp.keys(), "different course universes")
    for course, value in sorted(credits.items()):
        direct = [row["line"] for row in version["rows"] if course in row["codes"]]
        inherited = [row["line"] for row in version["rows"] if course in row["shared_prefix"]]
        observed = csp[course]
        yield {"course": course, "program_id": version["program_id"],
               "major_rule_url": version["url"], "major_rule_lines": direct, "shared_prefix_lines": inherited,
               "published_major_window": [version["effective"], version["through"]],
               "sample_cu_edition": "2025-26", "annual_credits": value,
               "credits_in_2026_ap_note": rules.ECON["credits_in_ap_note"].get(course),
               "section_subset": "Fall 2026 CSP", "components": observed["components"],
               "observed_class_ids": observed["listed_class_ids"],
               "verified_bundles": None, "individual_demand": None, "complete_supply": None}


def compare():
    rows = list(course_comparison())
    return {"catalog_matches_across_editions": dict(Counter(v["legacy_relation"] for v in compare_pairs())),
            "courses": len(rows), "course_mentions": sum(bool(v["major_rule_lines"]) for v in rows),
            "earlier_annual_credit_labels": sum(bool(v["annual_credits"]) for v in rows),
            "course_codes_in_csp": sum(bool(v["observed_class_ids"]) for v in rows),
            "rows": rows}


if __name__ == "__main__":
    print(packed(compare()))
