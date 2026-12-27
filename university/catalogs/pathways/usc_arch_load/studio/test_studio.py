"""Verify the reversal, all source lines and the necessary condition independently."""
from __future__ import annotations

from copy import deepcopy
import csv
import io
from itertools import product
import json
import re
import unittest
from xml.etree import ElementTree

from ...reach15 import fall
from . import audit, bound, evidence, report, windows, legacy


class StudioCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data,cls.lines = windows.review()
        cls.observations = cls.data["common_order_observations"]
        cls.cases = bound.cases(cls.observations)
        cls.files = report.files()

    def test_shared_link_never_implies_two_sets_of_sections(self):
        rows = evidence.verify()
        self.assertEqual([len(p["lines"]) for p in rows], [40,34])
        for degree in evidence.DEGREES:
            third = [r for r in self.lines if r["degree"] == degree and (r["year"],r["semester"]) == (3,1)]
            mapped = {r["code"]:r["sections"] for r in third if r["code"]}
            self.assertEqual(mapped["ARCH 215"], ["11215"])
            self.assertEqual(mapped["ARCH 313"], ["11224"])
            self.assertEqual(sum(x["minimum"] for x in third if x["code"] in ("ARCH 215","ARCH 313","ARCH 314")),9)
            self.assertEqual(sum(x["minimum"] for x in third),15 if degree == "BArch" else 14)
            self.assertEqual(set(mapped["ARCH 314"]), {"11225","11221","11222","11228","11231"})
        displayed = list(csv.DictReader(io.StringIO(self.files["fall_sections.csv"])))
        self.assertEqual(len(displayed), self.data["distinct_sections"])
        self.assertEqual(len({r["section"] for r in displayed}), len(displayed))
        self.assertEqual(sum(r["weekly_display"] == "TBA" and r["printed_course"]=="ARCH 314"
                             for r in displayed),4)
        self.assertTrue(all(not r[k] for r in displayed for k in ("room","travel_minutes","permission","available_seats")))
        missing = self.data["unresolved_components"]
        self.assertEqual(missing["general_rule"], {"Lecture":1,"Discussion":1})
        self.assertEqual(len(missing["pending_discussions"]),4)
        self.assertIsNone(missing["component_completion"])
        altered = deepcopy(self.data)
        altered["unresolved_components"]["general_rule"]["Discussion"] = 0
        with self.assertRaises(ValueError):
            audit.verify(altered,self.lines,self.cases)

    def test_every_position_and_unit_interval_is_retained(self):
        table = list(csv.DictReader(io.StringIO(self.files["sample_lines.csv"])))
        self.assertEqual(len(table),74)
        self.assertEqual(len({(r["degree"],r["sample_year"],r["semester_position"]) for r in table}),18)
        self.assertEqual(len({(r["degree"],r["sample_year"],r["semester_position"],r["line"]) for r in table}),74)
        self.assertEqual(sum(r["has_choice"]=="True" for r in table),2)
        for make_bad in ("omit","repeat","exchange","credit","identity"):
            altered = evidence.verify()
            selected = altered[0]["lines"]
            if make_bad == "omit":
                selected.pop()
            elif make_bad == "repeat":
                selected.append(selected[0])
            elif make_bad == "exchange":
                selected[0],selected[1] = selected[1],selected[0]
            elif make_bad == "credit":
                selected[1]["minimum"] += 1
            else:
                altered[0]["source"] = altered[1]["source"]
            with self.assertRaises(ValueError):
                evidence.check(altered)

    def test_local_relative_links_are_matched_without_traversal(self):
        rejected, = [r for r in self.lines if r.get("excluded_printed_number")]
        self.assertEqual(rejected["excluded_printed_number"],"105BL")
        self.assertIsNone(rejected["course"])
        self.assertEqual(rejected["status"],"excluded_course_target")
        course = dict(number="215",units=3,slug="215-example",name="First Topic")
        shown = "215 First: Topic (3 units)"
        for path in ("/courses/215-example","https://arch.usc.edu/courses/215-example"):
            item = evidence.linked(f'<a href="{path}">',shown,[course])
            self.assertTrue(item["title_match"])
            self.assertEqual(item["index_number"],"215")
        for other in ("https://example.edu/courses/215-example","https://arch.usc.edu.example.org/courses/215-example"):
            self.assertIsNone(evidence.linked(f'<a href="{other}">',shown,[course]))
        link = '<a href="/courses/215-example">'
        self.assertFalse(evidence.linked(link,"215 Different Topic (3 units)",[course])["title_match"])
        self.assertIsNone(evidence.linked(link,shown,[])["index_number"])
        with self.assertRaises(ValueError):
            evidence.linked(link,shown,[course,course])

    def test_policy_does_not_relax_course_matching(self):
        item = next(r for r in self.lines if r["code"] == "ARCH 215")
        _,lookup = fall.archive()
        rows = lookup["ARCH 215"]["rows"]
        course = item["course"]
        self.assertEqual(windows.classify(item, course, rows),"screen_weekly_order")
        for key, value in (("title_match",False),("index_number","215L"),("index_units",4)):
            self.assertNotEqual(windows.classify(item,dict(course, **{key:value}),rows),"screen_weekly_order")
        for variant in ([], rows+rows, [dict(rows[0], schedule="TBA")], [dict(rows[0],units="4.0")]):
            self.assertNotEqual(windows.classify(item, course, variant),"screen_weekly_order")
        self.assertEqual(windows.classify(item,dict(course,printed="515",index_number="515"),rows),
                         "graduate_permission_unknown")
        studio, = [r for r in self.lines if r["code"] == "ARCH 302AL"]
        self.assertFalse(studio["sections"])

    def test_both_days_reverse_the_order(self):
        self.assertEqual([(r["day"],r["first"],r["second"],r["gap"]) for r in self.observations],
                         [("Tue","ARCH 313","ARCH 215",10),("Thu","ARCH 215","ARCH 313",10)])
        for r in self.observations:
            self.assertEqual((r["first_start"],r["first_end"],r["next_start"],r["next_end"]),
                             ("09:30","10:50","11:00","12:20"))
        changed = deepcopy(self.observations)
        changed[0]["first"] = "ARCH 114"
        with self.assertRaises(ValueError):
            bound.cases(changed)

    def test_current_gap_at_the_boundary_and_one_minute_late(self):
        exact = bound.changeover((10,10),(10,10))
        self.assertTrue(exact["current_windows_sufficient"])
        self.assertEqual(exact["minimum_relative_shift_bound"],0)
        late = bound.changeover((10,10),(10,10),(1,0))
        self.assertTrue(late["rigid_order_impossible"])
        self.assertEqual(late["combined_deficit"],1)
        self.assertIsNone(late["minimum_relative_shift_bound"])
        offset = bound.changeover((10,10),(15,5))
        self.assertFalse(offset["current_windows_sufficient"])
        self.assertFalse(offset["rigid_order_impossible"])
        self.assertEqual(offset["minimum_relative_shift_bound"],5)
        self.assertEqual((offset["necessary_delta_min"], offset["necessary_delta_max"]),(5,5))
        for r in (exact,late,offset):
            self.assertTrue(all(r[k] is None for k in ("approved_move","recovery","pass_95","confirmed_transfer")))

    def test_exhaust_all_minute_pairs_and_disruptions(self):
        # All 21 choices per direction with 0, 1 or 5 minutes of overrun on each day.
        for a,b in product(range(21),repeat=2):
            for c,d in product((0,1,5),repeat=2):
                observed = bound.changeover((10,10),(a,b),(c,d))
                audit.enumerate_case((10,10),observed)
                self.assertEqual(observed["rigid_order_impossible"],a+b+c+d > 20)
        for gaps in [(0,0),(1,3),(12,2)]:
            for pair in product(range(15),repeat=2):
                audit.enumerate_case(gaps,bound.changeover(gaps,pair))

    def test_invalid_arguments_and_selected_cases_rejected(self):
        for pair in ((-1,0),(0,),("2",5),(True,0),(1.2,3),(0,1,2)):
            with self.assertRaises(ValueError):
                bound.changeover((10,10),pair)
        for variant in (self.cases[1:],self.cases+[self.cases[0]]):
            with self.assertRaises(ValueError):
                audit.verify(self.data,self.lines,variant)
        for key,value in (("tue_margin",0),("combined_deficit",50),("approved_move",True),("pass_95",False)):
            changed = deepcopy(self.cases)
            changed[0][key] = value
            with self.assertRaises(ValueError):
                audit.verify(self.data,self.lines,changed)

    def test_independent_reconstruction_rejects_source_drift(self):
        altered = deepcopy(self.data)
        altered["pairs"].pop()
        with self.assertRaises(ValueError):
            audit.verify(altered,self.lines,self.cases)
        for key, value in (("actual","spring"),("gap",9),("permission",False)):
            study = deepcopy(self.data)
            if key == "actual":
                study["sample_season"] = value
            elif key == "gap":
                study["common_order_observations"][0]["gap"] = value
            else:
                study["route_clearance"] = value
            with self.assertRaises(ValueError):
                audit.verify(study,self.lines,self.cases)
        changed = deepcopy(self.lines)
        index = next(i for i,r in enumerate(changed) if r["code"]=="ARCH 314")
        changed[index]["sections"].pop()
        with self.assertRaises(ValueError):
            audit.verify(self.data,changed,self.cases)

    def test_chart_and_csv_have_consistent_scales(self):
        sheet = ElementTree.fromstring(self.files["changeovers.svg"])
        widths = [int(e.attrib["width"]) for e in sheet.findall("{http://www.w3.org/2000/svg}rect")
                  if e.attrib.get("height") == "76"]
        self.assertEqual(sorted(widths),[40,40,320,320,320,320])
        self.assertNotIn("script",self.files["changeovers.svg"].lower())
        conditions = list(csv.DictReader(io.StringIO(self.files["conditions.csv"])))
        self.assertEqual(len(conditions),175)
        self.assertTrue(all(not r["pass_95"] and not r["approved_move"] for r in conditions))
        self.assertTrue(any(int(r["tue_margin"]) < 0 for r in conditions))
        with self.assertRaises(ValueError):
            report._csv(("schedule",), [("=BAD",)])

    def test_reports_and_local_links(self):
        for name,data in self.files.items():
            self.assertEqual((evidence.ROOT/name).read_text(encoding="utf-8"),data)
        self.assertIsNone(json.loads(self.files["review.json"])["pass_95"])
        text = (evidence.ROOT/"README.md").read_text(encoding="utf-8")
        self.assertIn("| Bachelor of Architecture | 9 | 6 | 15 | 15 |",text)
        self.assertIn("| Architectural Studies BS | 9 | 5 | 14 | 15 |",text)
        for target in re.findall(r"\]\(([^()]+)\)",text):
            if "://" not in target:
                self.assertTrue((evidence.ROOT/target).is_file(),target)

    def test_historical_comparison_never_changes_current_directions(self):
        for code, target in [("302AL","302A"), ("213ag","213A"), ("102B","102B"), ("470A","470A"),
                             ("215","215"), ("102BL","102B"), ("521X","521X")]:
            self.assertEqual(legacy.candidate(code),target)
        before = deepcopy(self.lines)
        rows = legacy.probe(self.lines)
        self.assertEqual(before,self.lines)
        self.assertEqual(len(rows),67)
        for degree, n, strict, alternate in [("BArch",25,6,13),("BSAS",21,6,10),("BSA+IT",21,8,9)]:
            chosen = [r for r in rows if r["degree"]==degree]
            self.assertEqual((len(chosen),sum(bool(r["exact_sections"]) for r in chosen),
                              sum(bool(r["hypothetical_sections"]) for r in chosen)),(n,strict,alternate))
        self.assertTrue(all(r["official_equivalence"] is r["permission"] is r["pass_95"] is None for r in rows))
        self.assertEqual(sum(r["exact_sections"]!=r["hypothetical_sections"] for r in rows),12)
        self.assertEqual(self.data["lines_matching_fall"],12)
