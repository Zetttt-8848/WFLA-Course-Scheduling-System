"""Selected Marshall advising rules. Course options are structural, not a degree or admissions audit."""
from __future__ import annotations

from itertools import product

from ...verify import require
from .source import BASE, REVIEW

HOME = BASE + "/undergraduate-business-emphases"
ADVISORY = {"source": HOME, "lines": [280, 291], "introduced": "fall_2021", "optional_within": "BUAD",
            "declaration": {"standing": "sophomore", "min_completed_college_units": 32,
                            "includes": ["transfer", "AP", "IB", "A-level"], "min_resident_semesters": 1,
                            "gateway_final_grade_posted_on_STARS": True, "max_emphases": 1,
                            "before_degree_conferral": True, "application_window_required": True,
                            "reported_closed": "fall_2026", "announced_reopening": "2027-01-07"}}
POLICY = {"url": BASE, "lines": [120, 147], "sample_not_mandatory": True, "mix_catalogs": False,
          "later_catalog_requires_enrolled_term_in_effect": True, "follow_new_catalog_in_full": True}
JOINT = BASE + "/joint-programs"
ACFN = {"url": BASE + "/leventhal-programs/accounting-and-finance", "lines": [134, 166],
        "scope": "admission_and_recommended_coursework",
        "gateway_all_of_any": [["BUAD 280", "BUAD 305"], ["BUAD 306", "BUAD 308"]],
        "accounting_core": {"ACCT 370": 4, "ACCT 416": 4}, "accounting_select_units": 4,
        "accounting_options": {"ACCT 371": [4], "ACCT 405": [4], "ACCT 451": [4], "ACCT 456": [4],
                               "ACCT 470": [4], "ACCT 493": [2], "ACCT 494": [2], "ACCT 499": [1, 2, 3, 4]},
        "finance_core": {"FBE 421": 4}, "finance_select_units": 4,
        "finance_options": {"FBE 423": [4], "FBE 431": [4], "FBE 432": [4], "FBE 460": [4]},
        "additional": {"count_units": 4, "prefix": "FBE", "number": [300, 499],
                       "eligible_for_major_credit": True, "do_not_reuse_prior_courses": True},
        "degree_page": {"url": JOINT, "lines": [142, 145], "min_units": 128, "min_gpa_all_usc": 2.0,
                        "min_gpa_upper_major": 2.0}}
BCA = {"url": JOINT + "/business-cinematic-arts-bca", "lines": [126, 128], "year": 2, "term": 2,
       "internship": "CTPR 410"}
BUIN = {"name": "Business of Innovation (BS)", "url": "https://www.marshall.usc.edu/bs-business-of-innovation-buin",
        "lines": [67, 126], "business": 44, "integrative": 8, "academy": 44,
        "within_academy": {"design": 8, "technology": 12, "design_strategy": 16, "academy_electives": 8},
        "ge_additional": True, "application_year": None}
# slug, directory label, public page locator, one completed gateway, upper-division prefix, quantity
TABLE = (
    ("business-analytics", "Business Analytics", [129, 133], ["BUAD 311", "BUAD 313"], "DSO", 12),
    ("communication", "Communication", [128, 133], ["BUAD 302"], "BUCO", 12),
    ("entrepreneurship-and-innovation", "Entrepreneurship and Innovation", [129, 139],
     ["BAEP 450", "BAEP 451"], "BAEP", 8),
    ("finance", "Finance", [129, 133], ["BUAD 306", "BUAD 308"], "FBE", 12),
    ("leadership-and-innovation", "Leadership and Innovation", [129, 134], ["BUAD 304"], "MOR", 12),
    ("marketing", "Marketing", [131, 136], ["BUAD 307"], "MKT", 12),
    ("real-estate-finance", "Real Estate Finance", [130, 170], ["FBE 391"], None, 12),
    ("risk-management", "Risk Management", [132, 167], ["RISK 380"], None, 12),
)
REAL = {"type": "real_estate", "required": {"FBE 391": 4}, "total_min": 16, "not_applicable": ["FBE 400x"],
        "first_units": [8, 12], "second_units": [0, 4],
        "first": {"FBE 427": [4], "FBE 465": [2], "FBE 466": [4], "FBE 467": [4], "FBE 468": [4],
                  "FBE 470": [4], "FBE 489": [4], "FBE 491": [2]},
        "second": {"BAEP 423": [4], "DSO 455": [4], "FBE 421": [4], "FBE 423": [4], "FBE 435": [4],
                   "FBE 437": [4], "FBE 441": [4], "FBE 459": [4], "MOR 469": [4]},
        "prerequisite_marker": [f"FBE {n}" for n in (427, 465, 466, 467, 468, 470, 489, 491, 421, 423, 435, 437, 441, 459)]}
RISK = {"type": "risk", "required": {"RISK 380": 4}, "total_min": 16, "first_units": [4, 12],
        "second_units": None, "first": {f"RISK {n}": [4] for n in (385, 386, 387, 388)},
        "second": {"DSO 427": [4], "DSO 455": [4], "FBE 437": [4], "FBE 443": [4], "FBE 458": [4], "FBE 459": [4],
                   "RISK 498": [1, 2, 3, 4], "RISK 499": [2, 3, 4]},
        "former_label_only": {"RISK 380": "ACCT 380", "RISK 385": "ACCT 385x", "RISK 387": "ACCT 387x",
                              "RISK 388": "ACCT 388x"}}


def emphases():
    for slug, tag, lines, options, prefix, units in TABLE:
        rule = {"slug": slug, "name": f"Business Administration ({tag}) (BS)", "gateway_any": options,
                "url": BASE + "/business-emphases/" + slug, "lines": lines,
                "current_undergraduate_at": ["Marshall"], "upper_prefix": prefix,
                "number": [300, 499] if prefix else None, "min_additional_units": units,
                "specific_menu": None, "declared_at_most_one": True}
        if slug == "entrepreneurship-and-innovation":
            rule.update(duplicate_credit=options, excluded_from_electives=options, gateway_each_units=4)
        elif slug == "real-estate-finance":
            rule.update(specific_menu=REAL, current_undergraduate_at=["Marshall", "Leventhal"])
        elif slug == "risk-management":
            rule.update(specific_menu=RISK)
        yield rule


def exact_pool(pool, amount):
    """Each printed code at most once. A variable-unit entry contributes one of its printed amounts."""
    require(type(amount) is int and 0 <= amount <= 30, "quantity outside reviewed use")
    labels = list(pool)
    require(len(labels) <= 20 and all(q > 0 for domain in pool.values() for q in domain), "review options")

    def choose(n, left, picked):
        if not left:
            yield dict(picked)
        elif n < len(labels):
            label = labels[n]
            yield from choose(n+1, left, picked)
            for qty in pool[label]:
                if qty <= left:
                    yield from choose(n+1, left-qty, [*picked, (label, qty)])

    yield from choose(0, amount, [])


def emphasis_examples(slug):
    """Only exactly 12 elective units at the stated minimum. No extra-credit combinations."""
    rule, = [r for r in emphases() if r["slug"] == slug]
    menu = rule["specific_menu"]
    require(menu is not None, "open prefix has no finite list here")
    low, high = menu["first_units"]
    for first_amount in range(low, high+1):
        other = rule["min_additional_units"]-first_amount
        if menu["second_units"] and not (menu["second_units"][0] <= other <= menu["second_units"][1]):
            continue
        for a, b in product(exact_pool(menu["first"], first_amount), exact_pool(menu["second"], other)):
            require(not (a.keys() & b.keys()), "overlapping pools")
            yield {"gateway": menu["required"], "first": a, "second": b}


def acfn_examples():
    """Structural calculations only. Leave the remaining four upper-division units open."""
    for gate, acct, finance in product(product(*ACFN["gateway_all_of_any"]),
                                       exact_pool(ACFN["accounting_options"], ACFN["accounting_select_units"]),
                                       exact_pool(ACFN["finance_options"], ACFN["finance_select_units"])):
        yield {"gateway": list(gate), "accounting": {**ACFN["accounting_core"], **acct},
               "finance": {**ACFN["finance_core"], **finance}, "open": ACFN["additional"]}


def public_rules():
    return {"reviewed": REVIEW, "method": "manual_public_index_review", "source_bytes_sha256": None,
            "index_conditions": POLICY, "declaration": ADVISORY, "emphases": list(emphases()),
            "accounting_finance": ACFN, "cinematic_arts": BCA, "business_innovation": BUIN}
