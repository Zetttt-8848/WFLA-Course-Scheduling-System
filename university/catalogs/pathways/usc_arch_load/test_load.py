"""Local checks for the USC Architecture teaching-window observations."""
from __future__ import annotations

import csv
import io
import json
import re
import unittest
from copy import deepcopy

from ...model import digest
from . import audit, index, pressure, report


class Case(unittest.TestCase):
    def test_course_branch_is_limited_to_the_expected_script(self):
        rows = [{"name": "Studio & field", "slug": "104-test", "units": 3}]
        raw = json.dumps(rows, separators=(",", ":"))
        payload = '{"data":{"courses":' + raw + '}}'
        state = payload.replace("&", "&a;").replace('"', "&q;")
        data = ('<script id="usc-arch-state" type="application/json">' + state + '</script>').encode()
        self.assertEqual(index.course_index(data), (rows, digest(raw.encode())))
        for value in (data.replace(b"usc-arch-state", b"other"), data.replace(b"courses", b"all-courses"),
                      data[:55], data + b"." * index.PREFIX):
            with self.assertRaises(ValueError):
                index.course_index(value)
        stream = index._ReusePrefix(b"ab", io.BytesIO(b"cde"))
        self.assertEqual([stream.read(i) for i in (1, 2, 4, 1)], [b"a", b"bc", b"de", b""])

    def test_studio_cannot_inherit_outside_assignment_hours(self):
        mixed = pressure.standard_reference(4, "Lecture/Lab")
        self.assertIsNone(mixed["lecture_outside_hours_per_week"])
        self.assertIsNone(mixed["approved_reduction"])
        self.assertEqual(mixed["four_unit_floor_with_rationale"], 150)
        self.assertEqual(mixed["unit_basis_minutes_per_term"], 3000)
        lecture = pressure.standard_reference(3, "Lecture")
        self.assertEqual(lecture["lecture_outside_hours_per_week"], 6)
        self.assertIsNone(lecture["actual_study_time"])
        self.assertIsNone(lecture["four_unit_floor_with_rationale"])
        for units, mode in [(0, "Lecture"), (True, "Lecture"), (5, "Lecture"), (4, "Independent")]:
            with self.assertRaises(ValueError):
                pressure.standard_reference(units, mode)

    def test_once_weekly_pattern_is_a_review_question_only(self):
        first = dict(days="M", start="10:00", end="12:50")
        at_two = dict(days="T", start="14:00", end="16:50")
        candidate = pressure.window([first])
        self.assertTrue(candidate["early_single_170"])
        self.assertIsNone(candidate["policy_application"])
        for times in [[at_two], [first, at_two], [dict(first, days="MW")], [dict(first, end="12:49")]]:
            self.assertFalse(pressure.window(times)["early_single_170"])
        self.assertEqual(pressure.window([dict(first, days="MR")])["elapsed_minutes"], 340)
        for times in [[], [dict(first, days="XX")], [dict(first, days="MM")],
                      [first, first], [dict(first, end="10:00")]]:
            with self.assertRaises(ValueError):
                pressure.window(times)

    def test_direct_reader_rejects_unlisted_links(self):
        for url in ["https://example.com", index.HOST + "104-unlisted", "http://arch.usc.edu/courses/104"]:
            with self.assertRaises(ValueError):
                index.check_example(url)

    def test_plans_retain_unresolved_credits(self):
        rows = pressure.degree_loads()
        self.assertEqual(len(rows), 26)
        self.assertEqual(sum(r["check"] == "unexplained" for r in rows), 2)
        self.assertEqual(sum(r["check"] == "within_range" for r in rows), 1)
        self.assertTrue(all(r["named_season"] is None and r["actual_workload"] is None for r in rows))
        for r in rows:
            self.assertEqual(r["printed_reference"], 3*r["printed"])

    def test_index_suffixes_empty_seasons_and_credit_conflict(self):
        snapshot = index.verify()
        stamp, rows = pressure.compare(snapshot)
        self.assertEqual(stamp, "2026-12-20T11:29:31.864Z")
        lookup = {r["printed"]:r for r in rows}
        self.assertEqual(len(rows), len(lookup))
        self.assertEqual({k:v["index_number"] for k,v in lookup.items() if not v["same_number"]},
                         {"102A":"102al", "102B":"102bl"})
        self.assertEqual([(r["printed"], r["plan_units"], r["index_units"]) for r in rows if not r["same_units"]],
                         [("521", 3, 4)])
        self.assertEqual(lookup["229"]["index_seasons"], [""])
        self.assertEqual(lookup["470A"]["index_seasons"], ["fall"])
        self.assertEqual(lookup["470B"]["index_seasons"], ["spring"])
        self.assertEqual(lookup["102A"]["teaching"]["section"], "11200")
        self.assertEqual(lookup["102A"]["index_sections"], [])
        self.assertIsNone(lookup["105AL"]["teaching"])
        self.assertEqual({k for k,r in lookup.items() if r["graduate_band"]}, {"521", "581", "588"})
        stats = pressure.summary(rows)
        self.assertEqual((stats["linked_lines"], stats["displayed"], stats["match_both_numbers"]), (21,8,7))
        self.assertEqual(stats["course_seasons_only"],9)
        self.assertEqual(stats["single_170_before_1400"],4)
        self.assertIsNone(stats["pass_95"])
        self.assertIsNone(stats["confirmed_violations"])

    def test_audit_detects_drift_in_windows_and_assumptions(self):
        _, rows = pressure.compare(index.verify())
        terms = pressure.degree_loads()
        audit.verify(rows, terms)
        for key, value in (("elapsed_minutes", 0), ("units", 1), ("lecture_outside_hours_per_week", 8),
                           ("early_single_170", True), ("actual_study_time", 0), ("policy_application", False)):
            altered = deepcopy(rows)
            altered[0]["teaching"][key] = value
            with self.assertRaises(ValueError):
                audit.verify(altered, terms)
        for key, value in (("index_sections", ["11200"]), ("approval", True), ("seats", 0), ("same_number", True)):
            altered = deepcopy(rows)
            altered[0][key] = value
            with self.assertRaises(ValueError):
                audit.verify(altered, terms)
        for key, value in (("named_season", "fall"), ("actual_workload", 0), ("printed_reference", 12)):
            altered = deepcopy(terms)
            altered[0][key] = value
            with self.assertRaises(ValueError):
                audit.verify(rows, altered)

    def test_no_extra_example_or_foreign_link(self):
        for key,value in (("example",True), ("slug","https://example.com"), ("plan_units",0),
                          ("index_seasons", ["autumn"]), ("printed", "102AL")):
            src = index.verify()
            src["courses"][0][key] = value
            with self.assertRaises(ValueError):
                index.validate(src)

    def test_exports_and_nulls(self):
        reports = report.files()
        for name, value in reports.items():
            self.assertEqual((index.ROOT / name).read_text(encoding="utf-8"),value)
        for name, expected in (("courses.csv",21), ("semesters.csv",26)):
            rows = list(csv.DictReader(io.StringIO(reports[name])))
            self.assertEqual(len(rows), expected)
            self.assertTrue(all(None not in r and None not in r.values() for r in rows))
        rows = list(csv.DictReader(io.StringIO(reports["courses.csv"])))
        self.assertEqual(sum(row["example_http_status"] == "200" for row in rows),8)
        self.assertTrue(all(not r[k] for r in rows for k in (
            "actual_instruction_minutes","actual_effort","effective_approval","seats","policy_application")))
        self.assertIsNone(json.loads(reports["summary.json"])["pass_95"])

    def test_public_walkthrough_preserves_each_time(self):
        readme = (index.ROOT / "README.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^()]+)\)",readme):
            if "://" in target:
                self.assertRegex(target, r"^https://(?:arch|classes|arr)\.usc\.edu/")
            else:
                self.assertTrue((index.ROOT / target).is_file(), target)
        lines = [line for line in readme.splitlines() if re.match(r"^\| \d+[A-Z]* \| \d{5} \|", line)]
        _, rows = pressure.compare(index.verify())
        matched = [r for r in rows if r["teaching"]]
        self.assertEqual(len(lines),len(matched))
        for text,row in zip(lines,matched,strict=True):
            course,section,window,duration,format_label = [x.strip() for x in text.split("|")[1:-1]]
            detail = row["teaching"]
            self.assertEqual((course,section),(row["printed"],detail["section"]))
            self.assertEqual(window.replace(" and ",", ").replace("–","-"),detail["time"])
            self.assertEqual(int(duration),detail["elapsed_minutes"])
            self.assertEqual(format_label.lower(),detail["component"].lower())
