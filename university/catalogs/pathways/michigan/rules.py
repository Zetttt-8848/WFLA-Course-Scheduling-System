"""Facts reviewed separately from the undated examples. Not a degree audit."""

LINKS = {
    "paths": "https://lsa.umich.edu/content/dam/econ-assets/Econdocs/SAMPLE%20PATHS%20THROUGH%20THE%20MAJOR%201.pdf",
    "annual": "https://lsa.umich.edu/content/dam/lsa-site-assets/documents/saa-documents/course-bulletin/LSA-Bulletin-2025-26.pdf",
    "scope": "https://lsa.umich.edu/econ/undergraduates/requirements-for-the-major-and-minor.html",
    "next": "https://lsa.umich.edu/lsa/academics/majors-minors/economics-major.html",
}
PDF = {
    "paths": ("m-econ.pdf", "98c25e539f1c36a14e539de384099e5497bd260739a877260eb48f4c03e9ad32"),
    "annual": ("mlsa.pdf", "5667d12006823003a3ae10d8e75f01340924bc607a3cb283921ce048a493bcf4"),
}
LOCATORS = {
    "paths": (None, "pp. 1-2, six year x term grids, notes"),
    "annual": ("2025-26", "pp. 285-288 Winter 2026 economics major, 682, 684-5, 734-5, 805 course entries"),
    "scope": (None, "Paths Through the Major in Economics"),
    "next": ("Winter 2027", "Prerequisites, Requirements, Residency, Honors, effective Winter 2027"),
}
RULES = {
    "shared": {
        "sources": ["annual", "next"], "effective_versions": ["Winter 2026", "Winter 2027"],
        "prereqs_min_grade": "C", "declaration_major_gpa_min": 2.0, "major_credits_min": 30,
        "before_declaration_all_of": ["ECON 101", "ECON 102", "MATH 115"],
        "math_115_substitutes": ["ECON 210", *["MATH " + s for s in
                                  "116 121 156 185 186 205 215 276 285 295 296".split()]],
        "not_substitutes": {"ECON 101": ["ECON 101X"], "ECON 102": ["ECON 102X"], "MATH 115": ["MATH 120"]},
        "theory_all": ["ECON 401", "ECON 402"], "theory_recommended_order": ["ECON 401", "ECON 402"],
        "core_min_grade": "C-",
        "statistics_one_of": {"basic": ["DATASCI 101", "STATS 206", "STATS 250", "STATS 280"],
                              "intermediate": ["STATS 426", "ECON 451"], "advanced": ["ECON 453"]},
        "econometrics_one_of": {"basic": ["ECON 251"], "intermediate": ["ECON 452"], "advanced": ["ECON 454"]},
        "planning_prerequisites": {"ECON 451": ["MATH 116"], "ECON 453": ["MATH 215", "MATH 217"]},
        "elective_credits": {"min": 15, "levels": [300, 400], "department": "ECON",
                             "advanced_min": 9, "advanced_level": 400,
                             "advanced_requisite_any": ["ECON 401", "ECON 402"],
                             "advanced_on_ann_arbor_min": 4},
        "ann_arbor_required": ["ECON 401", "ECON 402"], "off_campus_advance_review": True,
    },
    "honors_delta_only": {
        "annual": {"effective": "Winter 2026", "ECON 497": {"terms": 1}},
        "next": {"effective": "Winter 2027", "ECON 497": {"credits": 1}, "ECON 495": {"required": True}},
    },
    "sample_key": {"source": "paths", "3E": {"level": 300}, "4E": {"level": 400,
                   "enforced_prerequisite": "ECON 401"}, "3E*": {"level": 300, "advance_approval": True,
                   "transfer_abroad": True}, "annual_sequence": ["basic", "intermediate"],
                   "may_be_less_frequent": ["advanced"]},
}
# Keys point to source page and course-entry heading. Values are gross listing credits,
# before transfer, prior study, repeat and reduced-credit adjustments.
BY_PAGE = {
    682: ["ECON 101", "ECON 102", "ECON 251"], 684: ["ECON 401", "ECON 402"],
    685: ["ECON 451", "ECON 452"], 734: ["MATH 115", "MATH 116"],
    735: ["MATH 215", "MATH 217"], 805: ["STATS 250"],
}
CREDITS = {code: {"source": "annual", "page": page, "full_term": 4,
                  "half_term": 3 if code in ("ECON 101", "ECON 102") else None}
           for page, codes in BY_PAGE.items() for code in codes}
CREDITS.update({"ECON 453": None, "ECON 454": None})
