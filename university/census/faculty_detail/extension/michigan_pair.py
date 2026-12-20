"""Historical Michigan general chemistry lecture + laboratory registration evidence."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from ..common import check, digest
from .audit import progress, read

FILE = "michigan_pair.json"
URL = "https://deepblue.lib.umich.edu/bitstream/2027.42/96160/1/rslahti_1.pdf"
FORMATS = ("traditional", "extra_time", "integrated_studio")
META = {
    "school_id": "umich.edu", "lecture_terms": [f"Fall {i}" for i in range(2002, 2008)],
    "coursework_window": "Fall 2002 through Spring 2008",
    "population": "General chemistry lecture students in registrar data, pooled over six fall terms",
    "exclusions": "Withdrawals before the normal drop/add deadline",
    "nonconcurrent_includes": ["different terms", "lecture only"],
    "studio": "One integrated course with mandatory combined instruction, not two distinct choices",
    "fields_absent": ["course codes verified for the period", "per-term counts", "section pairs", "requests",
                      "current instructional capacity", "teacher schedule availability"],
    "source_type": "2012 University of Michigan dissertation, chapter 3, Table 3.2 and sections 3.4.1–3.4.2",
    "lecture_columns": ["total", "same_term", "not_same_term"],
    "meeting_units": "weekly component name, meetings, minutes each",
    "instructor_unit": "Number of instructors across the study within each format. Overlap unknown.",
    "transcription": "Web text read, studio concurrent cell position detached, reconstructed in controls.",
}
SOURCE = {"url": URL, "handle": "https://hdl.handle.net/2027.42/96160", "printed_pages": [93, 99],
          "observed_sha256": None, "accessed_utc": "2026-12-20"}
FACTS = {
    "lecture": {"traditional": [8624, 5390, 3234], "extra_time": [466, 232, 234],
                "integrated_studio": [348, None, 0], "all": [9438, 5970, 3468]},
    "instructors": {"traditional": 12, "extra_time": 1, "separate_lab": 1, "integrated_studio": 2},
    "weekly": {
        "traditional": [["lecture", 3, 50], ["discussion", 1, 50]],
        "extra_time": [["lecture", 4, 50], ["discussion", 1, 50]],
        "separate_lab": [["laboratory_discussion", 1, 180], ["lecture", 1, 50]],
        "integrated_studio": [["lecture", 3, 50], ["lab_discussion_block_total", None, 300]],
    },
    "studio": {"credits": 5, "historical_term_cap": 96},
    "rounded_percent_including_studio": {"same_term": 63, "different_terms": 22, "lecture_only": 15},
}


def reconcile(facts):
    rows = facts["lecture"]
    first, extra, studio = [rows[k] for k in FORMATS]
    for row in (first, extra, rows["all"]):
        check(len(row) == 3 and all(type(x) is int and x >= 0 for x in row) and
              row[0] == row[1] + row[2], "Lecture status totals")
    check(studio[1:] == [None, 0] and type(studio[0]) is int, "Separate integrated enrollment")
    total = rows["all"]
    joint = [x + y for x, y in zip(first, extra, strict=True)]
    check(total[0] == joint[0] + studio[0] and total[2] == joint[2], "Format totals")
    implied = total[1] - joint[1]
    check(implied == studio[0] - studio[2], "Integrated course")
    shares = facts["rounded_percent_including_studio"]
    check(sum(shares.values()) == 100 and round(total[1] * 100 / total[0]) == shares["same_term"], "Percent")
    # Published whole-percent narrative rounds exactly 62.5% upward.
    check((200 * first[1] + first[0]) // (2 * first[0]) == 63 and round(100 * extra[1] / extra[0]) == 50,
          "Format rounded checks")
    check(set(facts["weekly"]) == set(facts["instructors"]) == {*FORMATS, "separate_lab"}, "Formats")
    minutes = {}
    for key, blocks in facts["weekly"].items():
        check(len(blocks) == 2, key)
        minutes[key] = 0
        for kind, meetings, duration in blocks:
            if meetings is None:
                check(kind == "lab_discussion_block_total" and key == "integrated_studio", "Unspecified frequency")
                minutes[key] += duration
            else:
                check(type(meetings) is int and meetings > 0, key)
                minutes[key] += duration * meetings
    return {"two_separate_courses": {"lecture_denominator": joint[0], "same_term": joint[1],
                                     "not_same_term": joint[2], "share": round(joint[1] / joint[0], 8)},
            "implied_studio_same_term": implied, "scheduled_minutes_per_week": minutes,
            "discrete_course_pair_scheduled_minutes": {k: minutes[k] + minutes["separate_lab"] for k in FORMATS[:2]}}


def transcription():
    return {**META, "facts": FACTS, "controls": reconcile(FACTS),
            "sources": {"thesis": {**SOURCE, "selected_sha256": digest(FACTS)}}}


def validate(data):
    check(data == transcription() and data["controls"] == reconcile(data["facts"]), "Michigan historical table")
    return [{"term": "Fall 2002–07 pooled", **data["controls"]["two_separate_courses"],
             "excluded_integrated_studio": data["controls"]["implied_studio_same_term"],
             "web_read": True, "current_term_observation": False}]


def verify_text(text):
    """Compare the relevant printed pages after text extraction. Does not need complete dissertation."""
    txt = " ".join(text.replace(",", "").split())
    check("General Chemistry at University of Michigan" in txt and "Table 3.2" in txt and
          re.search(r"9438 students who enrolled.{0,80}fall terms between 2002 and 2007", txt), "Study scope")
    block = txt.split("Table 3.2: Summary of Student Characteristics", 1)[1].split("Gender", 1)[0]
    # Text extraction can detach the 348 in the studio column; compare it via the printed margins.
    digits = [int(v) for v in re.findall(r"\b\d+\b", block)]
    check(all(word in block for word in ("Traditional", "Extra time", "Studio", "Concurrent", "Nonconcurrent")),
          "Table labels")
    totals = [8624, 466, 348, 9438]
    statuses = [5390, 3234, 232, 234, 0, 5970, 3468]
    check(digits in (totals + statuses, [348] + totals + statuses,
                     totals + statuses[:4] + [348] + statuses[4:]), "Table 3.2 cells or column order")
    check("requires concurrent enrollment" in txt and "lecture only" in txt, "Mandatory versus separate")
    check(all(token in txt for token in ("12 unique instructors", "single instructor taught the laboratory",
                                        "two unique instructors", "96 students per term")), "Teaching details")
    return reconcile(FACTS)


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "michigan_chemistry_historical_concurrent_lecture_lab", FILE,
                        "pooled_historical_study_no_current_term_or_section_requests")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["check", "compare"])
    parser.add_argument("--text", type=Path, help="Local UTF-8 excerpt, Table 3.2 through section 3.4.2")
    opts = parser.parse_args()
    out = validate(read(FILE))
    if opts.mode == "compare":
        if not opts.text:
            parser.error("compare requires --text")
        verify_text(opts.text.read_text(encoding="utf8"))
    print(opts.mode, out)


if __name__ == "__main__":
    main()
