"""A reviewed subset of high-impact conditions from footnotes and multi-row menus.

Each y is a one-based PDF page's vertical baseline in points, rounded to nearest integer.
The annotations are bound to all 35 public PDFs as a single snapshot.
"""
from __future__ import annotations

from copy import deepcopy
from itertools import combinations

from ...model import digest, packed
from ...verify import require

SEAL = "86850726d476a9f7a78fe8981f23e2e2d06dd5836b1bdd39d424b7a23896ed19"


def _codes(subject, values):
    return [subject+" "+v for v in values.split()]


MUSICIANSHIP = {
    "composition": ["MUCO 101", "MUCO 130ab"], "piano": ["MPKS 150ab", "MPPM 250"],
    "guitar": ["MPGU 120abc", "MPGU 121"], "drums": ["MPPM 240", "MPPM 340"],
    "voice": ["MPVA 141", "MPVA 241", "MPPM 370"], "songwriting": _codes("MUSC", "255 355 455")}
TECH = _codes("MTEC", "245 246 275 378 440 443 444 445 446ab 474ab 477 478 479")
TECH_PRIOR = {"MTEC 275": ["MTEC 175", "MTEC 176"], "MTEC 477": ["MTEC 275"],
              "MTEC 478": ["MTEC 446a"], "MTEC 479": ["MTEC 275"]}


def fingerprint(data):
    return digest(packed({k: v["source_sha256"] for k, v in data["documents"].items()}).encode())


def reviewed(data):
    require(fingerprint(data) == SEAL, "recheck printed notes before publishing new files")

    def ref(start, y):
        name, = [k for k in data["documents"] if k.startswith(start)]
        return {"file": name, "page": 1, "y": y}

    music = "BS-Music-Industry-Req"
    pop = "BM-Pop-Music-Req"
    return {
        "music_industry": [
            {**ref("BS-MUIN-4", 602), "kind": "reverse_in_year_one",
             "year": 1, "ordered_seasons": ["fall", "spring"], "items": ["MTEC 176", "musicianship"]},
            {**ref(music, 504), "kind": "musicianship_menu", "units": 6, "groups": MUSICIANSHIP},
            {**ref(music, 161), "kind": "choose_one", "codes": ["ECON 203g", "ECON 205g"], "units": 4},
            {**ref(music, 395), "kind": "industry_menu", "units": 12,
             "codes": _codes("MUIN", "280 430 443 444 450 460 461 462 463 464 465 467 475 490 496"),
             "prerequisites": {"MUIN 443": ["MUIN 360"], "MUIN 444": ["MUIN 360"],
                               "MUIN 475": ["MUIN 425"]}, "maximum": {"MUIN 450": 8}},
            {**ref(music, 438), "kind": "technology_menu", "units": 8, "codes": TECH,
             "default_units": 2, "overrides": {"MTEC 275": 4}, "prerequisites": TECH_PRIOR},
            {**ref(music, 568), "kind": "musicology_menu", "units": 4,
             "codes": ["MPPM 350", "MUHL 250", "MUHL 350", "MUHL 351", "MUJZ 350"]
                      + _codes("MUSC", "102 115 200 210 250 320 371 372 373 374 460")},
            {**ref(music, 700), "kind": "marketing_routes", "minimum_units": 4,
             "any_of": [["MUIN 410", "MUIN 420"], ["BUAD 307"]]},
            {**ref(music, 716), "kind": "musicology_GE_A_choices",
             "codes": _codes("MUSC", "102gp 115gp 200mgw 210g 250mgw 320mgw 371g 372g 373g 374g")}],
        "composition": [
            {**ref("BM-MUCO-Req", 200), "kind": "choose_one", "codes": ["MPKS 250a", "MPKS 250b", "MPKS 301"],
             "units": 2, "prerequisites": {"MPKS 250b": ["MPKS 250a"]}, "test_out": {"MPKS 301": "MPKS 250ab"}},
            {**ref("BM-MUCO-Req", 493), "kind": "choose_one", "codes": ["MTEC 474a", "MTEC 474b", "MTEC 301"],
             "units": 2}],
        "vocal_arts": [{**ref("BM-MPVA-Req", 682), "kind": "ensemble_limits", "transfer_allowed": False,
                        "codes": _codes("MUEN", "310 311 312"), "subject_from_row_y": 349}],
        "popular_music": [
            {**ref(pop, 733), "kind": "substitute_proficiency", "applies": ["drums", "keyboard"],
             "one_from": ["guitar", "voice"]},
            {**ref(pop, 756), "kind": "history_by_semester", "terms": [[2, "fall", "MUHL 250g"],
             [3, "fall", "MPPM 350g"], [3, "spring", "history_choice"]],
             "history_choice": ["MUHL 350", "MUHL 351", "MUJZ 350"]
                               + _codes("MUSC", "102 115 200 210 250 320 371 372 373 374 460 465")},
            {**ref(pop, 790), "kind": "songwriting_sequence", "ordered": _codes("MUSC", "255 355 455"),
             "semesters": 3, "units": 6, "note_elective_change": [21, 17]},
            {**ref("BM-Pop-Music-SONG", 658), "kind": "placement_songwriter_guitarists",
             "codes": ["MPGU 145", "MPPM 153"]}],
        "production": [
            {**ref("BM-Production-4", 660), "kind": "substitute_keyboardists",
             "choices": ["drums", "guitar", "voice", "other_preapproved"]},
            {**ref("BM-Production-4", 681), "kind": "electives", "subjects": ["MTEC", "MUIN"],
             "numbers": [200, 499], "units": 8},
            {**ref("BM-Production-Req", 624), "kind": "history_choice", "units": 4,
             "codes": ["MUHL 351"]+_codes("MUSC", "102 115 200 210 250 320 371 372 373 374 460 465")}],
        "winds": [{**ref("BM-Wind-Percussion-Req", 443), "kind": "choose_one",
                   "codes": ["MUCD 340", "MUCD 443"], "units": 2}],
        "jazz_guitar": [{**ref("BM-Jazz-Guitar-Req", 385), "kind": "guitar_menu",
                         "codes": _codes("MPGU", "420 460 462"), "units": 4}],
        "jazz_technology": [
            {**ref(k, y), "kind": "technology_menu", "units": 4,
             "codes": _codes("MTEC", "245 246 446a 446b 443 444 445 474a"), "other_needs_approval": True}
            for k, y in (("BM-Jazz-4", 714), ("BM-Jazz-Guitar-4", 676), ("BM-Jazz-Voice-4", 702))]
    }


def music_industry_variants(plan):
    """Two sequences, not four independent choices. Leave the musicianship selection open."""
    require(plan["file"].startswith("BS-MUIN-4-year-plan"), "wrong program")
    for course_in in ("fall", "spring"):
        result = deepcopy(plan)
        used = []
        for term in result["terms"]:
            for item in term["items"]:
                if item["kind"] == "paired_choice":
                    require(term["year"] == 1 and item["codes"] == ["MTEC 176"], "unexpected pair")
                    used.append(term["season"])
                    if term["season"] == course_in:
                        item.update(kind="course", category=None)
                    else:
                        item.update(kind="category", codes=[])
        require(used == ["fall", "spring"], "incomplete pair")
        result["mtec_176_in"] = course_in
        yield result


def technology_examples(*, prior=None):
    """Illustrative 8-unit combinations, excluding compound ab labels and unlisted options.

    Each literal non-ab code at most once. Only the prerequisites printed in this menu are considered.
    With prior=None return the required evidence alongside each example. An empty set is different.
    """
    plain = [x for x in TECH if not x.endswith("ab")]
    for size in (3, 4):
        for codes in combinations(plain, size):
            if sum(4 if x == "MTEC 275" else 2 for x in codes) != 8:
                continue
            needed = {x for code in codes for x in TECH_PRIOR.get(code, [])}
            if prior is None or needed <= set(prior):
                yield {"codes": list(codes), "printed_prerequisites": sorted(needed)}
