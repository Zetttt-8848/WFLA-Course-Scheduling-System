"""Keep the 2024 major handouts separate from the 2026–27 concentration table."""
from __future__ import annotations

from datetime import datetime
import re

from ...model import digest
from ...verify import require
from .source import PDFS, INDEX_ONLY

TITLES = {"chi": "Chinese Studies", "fra": "French and Francophone Studies", "ger": "German Studies",
          "his": "Hispanic Studies", "jpn": "Japanese Studies", "rus": "Russian Studies"}
# Only these exact names recur in the current BA's concentration table.
CONTINUING = {k: v for k, v in TITLES.items() if k != "fra"}
PREREQ = {"chi": [2, 1], "fra": [2, 0], "ger": [2, 0], "his": [2, 2], "jpn": [2, 0]}
GROUP = re.compile(r"^(\d)\..*?(?:(\d+) courses?, )?(\d+(?:-\d+)?) units\)")
NUM = re.compile(r"\b(?:82|79)-[\dX]{3}\b")


def interval(s):
    parts = list(map(int, s.split("-")))
    return [parts[0], parts[-1]]


def catalog_matrix(doc):
    entries = []
    table, = doc.xpath('//div[@id="textcontainer"]//table[contains(@class,"sc_3coltable")]')
    rows = table.xpath(".//tbody/tr[td]")
    for n, row in enumerate(rows, 1):
        title, lang, condition = [" ".join(t.text_content().split()) for t in row.xpath("./td")]
        if title:
            name = title.rstrip("*")
            number, = re.findall(r"\b(four|six|seven|eight)\b", lang.lower())
            units = {"four": 4, "six": 6, "seven": 7, "eight": 8}[number]
            entries.append({"track": name, "rows": [], "target_language_courses_min": units, "codes": []})
        rec = entries[-1]
        rec["rows"].append(n)
        rec["codes"] += NUM.findall(condition)
        if "two 300-level" in condition:
            rec["min_at_300_plus"] = 2
        if "one 400-level" in condition:
            rec["min_at_400_plus"] = 1
        if "two 400-level" in condition:
            rec["min_at_400"] = 2
        if rec["track"] == "Korean Studies":
            rec.update({"complete_intermediate_II_or_equivalent": True, "advanced_300": 1, "content_400": 1})
        elif rec["track"] == "Russian Studies":
            rec.update({"prior_study_min_200_plus": 2, "lcal_equivalent_allowed_for": "79-269"})
        elif rec["track"] == "Comparative Studies":
            rec.update({"language_split_options": [[3, 5], [4, 4]], "min_300_plus_in_same_concentration": 2})
    require(len(entries) == 10 and {x["track"] for x in entries} >= set(CONTINUING.values()), "language matrix")
    return entries


def main_rules():
    return {"edition": "2026-27", "degree": "BA Languages and Cultures", "units": [108, 120],
            "core": ["82-282", "82-283", "82-580"], "core_units": 27,
            "other_lcal": {"courses": 1, "units": 9}, "concentration": {"courses": 8, "minimum": 72},
            "other_programs_double_count_max": 3, "experiential_learning": True, "exit_interview": True,
            "scope": "concentrations_only"}


def pathway(key):
    """Manual choices checked against the required-course section and its clarifications."""
    if key == "rus":
        return {"no_language_prerequisite": True, "default_language_sequence": ["82-191", "82-192", "82-291", "82-292"],
                "intensive_elementary": "82-194", "semesters_if_intensive_or_placed_higher": 3,
                "lcal": "82-282", "allow_other_options_by_advising": True,
                "foundations": ["82-294", "82-295", "79-269"], "history_alternative_by_advising": True,
                "elective_outside_max": 1, "year_4_one_of": ["82-590", "82-580"]}
    first, second = PREREQ[key]
    return {"placement_or_equivalent_100_200_courses": [first, second],
            "double_count_other_programs_max": 4, "double_count_gen_ed": "unlimited",
            "seminar": "82-580", "exceptional_substitute_after_consultation": ["other_lcal_9", "milestone"],
            **{
                "chi": {"core_one": ["82-239", "82-282", "82-283"],
                        "foundation_one": ["82-232", "82-235"], "foundation_all": ["82-331", "82-332", "82-333"],
                        "allow_332_before_331": True, "other_chinese_content_300_500": 2,
                        "of_these_min_400_plus": 1, "elective_chinese_300_500_min": 1,
                        "elective_english_max": 2, "elective_outside_max": 1},
                "fra": {"core_both": ["82-282", "82-283"], "one_core_waiver_with_approval_and_french": True,
                        "foundation_pairs": [["82-201", "82-203"], ["82-202", "82-204"]],
                        "foundation_repeatable_topics": ["82-303", "82-304"],
                        "approval_or_topics_review": True, "foundation_rows_short_of_stated_count": True},
                "ger": {"core_one_wildcard": "82-28X", "core_examples": ["82-282", "82-283"],
                        "foundation_all": ["82-221", "82-222", "82-320", "82-323", "82-425", "82-426"],
                        "season_without_year": {"82-425": "fall", "82-426": "spring"}},
                "his": {"core_one": ["82-280", "82-282", "82-283", "82-482"],
                        "foundation_all": ["82-342", "82-343", "82-344", "82-345"],
                        "ap_both_spanish_scores_5_can_replace": 1, "elective_spanish_400_plus": 5,
                        "elective_outside_max_after_consultation": 1},
                "jpn": {"core_one": ["82-282", "82-283", "82-482"],
                        "foundation_all": ["82-271", "82-272", "82-273", "82-371", "82-372"],
                        "elective_japanese": 3, "elective_english": 1},
            }[key]}


def pdf_projection(raw, key):
    import pymupdf
    payload = (raw/(key+".pdf")).read_bytes()
    with pymupdf.open(stream=payload, filetype="pdf") as doc:
        lines = [(p.number+1, i, " ".join(t.split())) for p in doc
                 for i, t in enumerate(p.get_text().splitlines(), 1) if t.strip()]
    require(any(TITLES[key].replace(" and ", " & ")+" Major Requirements" == s for _, _, s in lines),
            "historical program title")
    as_of = datetime.strptime(lines[0][2], "As of %m/%d/%y").date().isoformat()
    units, = [interval(s.removeprefix("Required Units: ")) for p, i, s in lines if s.startswith("Required Units: ")]
    groups, references, checkpoints = [], [], []
    for p, i, line in lines:
        if (m := GROUP.match(line)):
            groups.append({"page": p, "line": i, "index": int(m[1]), "courses": int(m[2]) if m[2] else None,
                           "units": interval(m[3])})
        if codes := NUM.findall(line):
            references.append({"page": p, "line": i, "labels": codes})
        if re.match(r"^\d\. (Experiential Learning|Exit Interview)$", line):
            checkpoints.append([p, i])
    require(len(groups) == (5 if key == "rus" else 3) and len(checkpoints) == 2, "program sections")
    require([sum(g["units"][j] for g in groups) for j in (0, 1)] == units, "program unit reconciliation")
    return {"key": key, "program": TITLES[key], "as_of": as_of, "url": PDFS[key],
            "sha256": digest(payload), "units": units, "groups": groups, "references": references,
            "rules": pathway(key), "experiential_and_exit_locations": checkpoints,
            "oral_evaluation_target": "end_of_first_senior_semester", "may_take_by_end_junior": True,
            "retake_allowed": True}


def archived_ams():
    """Indexed PDF only; insufficient direct access for a fresh file-level audit."""
    return {"url": INDEX_ONLY, "as_of": "2024-07-19", "program": "Applied Multilingual Studies",
            "source": "indexed_pdf_text_live_404", "pages": [1, 2, 3], "included_in_totals": False,
            "units": [108, 114], "prerequisite": None, "core": {"courses": 4, "units": [36, 42],
            "named": ["82-283", "82-580"], "language_slots": 2}, "foundations": {"courses": 3, "units": 27},
            "theory_and_analytics": {"courses": 5, "units": 45,
              "approval_options": ["4_and_thesis", "3_and_senior_honors_thesis"]},
            "double_count_other_programs_max": 4, "sample_page": 3,
            "limitation": "no_live_pdf_or_source_geometry"}
