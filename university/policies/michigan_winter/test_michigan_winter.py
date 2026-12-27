"""Independent checks for partial course and exam observations."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import re
from urllib.parse import urlsplit

from .. import michigan
from . import audit, calendar, progress, registration, report, screen


class MichiganWinterTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(calendar.sections())
        cls.by_id = {r["class_id"]:r for r in cls.rows}
        cls.review = screen.analyze(cls.rows)
        cls.exams = {r["class_id"]:r for r in cls.review[1]}

    def test_no_fall_ids_or_dates(self):
        prior = next(michigan.sections())
        with self.assertRaises(ValueError):
            calendar.exam(prior,calendar.exam_tables())
        with self.assertRaises(ValueError):
            screen.pair(prior,self.rows[0],self.exams)
        with self.assertRaises(ValueError):
            registration.conditions(prior)
        review = calendar.compare(self.rows)
        self.assertEqual((review["fall_sections"],review["winter_sections"],review["shared_course_numbers"]),
                         (75,56,20))
        self.assertEqual(review["shared_term_scoped_ids"],0)
        self.assertIsNone(review["actual_cancellations"])

    def test_normalized_facts_are_pinned(self):
        with TemporaryDirectory() as folder:
            temp = Path(folder)
            table = calendar.read("winter.csv")
            target = temp / "winter.csv"
            target.write_bytes(table.replace("\n","\r\n").encode())
            self.assertEqual(calendar.read("winter.csv",temp),table)
            target.write_bytes(table.replace("MC","M").encode())
            with self.assertRaisesRegex(ValueError,"Changed"):
                calendar.read("winter.csv",temp)

    def test_repeated_chemistry_section(self):
        self.assertEqual(list(screen.intervals(self.by_id["10983"])),
                         [("M",660,720),("W",660,720),("F",600,720)])
        self.assertEqual(sum(len(r["intervals"]) for r in self.rows),57)
        self.assertEqual([r["class_id"] for r in self.rows if r["mode_code"] == "MC"],["15281","11406"])
        self.assertTrue(all(row["section_max"] is row["linked_class_id"] is row["instructor_id"] is None
                            for row in self.rows))

    def test_registration_conditions_are_not_authorization(self):
        unknown = registration.group_conditions()
        self.assertEqual(set(unknown.values()),{None})
        cohort = registration.group_conditions(csp=True,year=1,transfer=True,undergraduate=True,earned=55)
        self.assertFalse(cohort["UCSP Y1 OR UCSP Y2"])
        self.assertTrue(cohort["CSP JR OR SR"])
        self.assertIsNone(cohort["UBRG Y1"])
        self.assertFalse(registration.group_conditions(csp=True,earned=54.5)["CSP JR OR SR"])
        with self.assertRaises(ValueError):
            registration.group_conditions(year=True)
        gates = [registration.conditions(r) for r in self.rows]
        self.assertEqual(sum(r["override_only"] for r in gates),1)
        self.assertEqual(sum(r["required_companion"] == "BIOLOGY 305" for r in gates),2)
        self.assertEqual(sum(r["separate_math_queue_rules"] for r in gates),14)
        self.assertTrue(all(r["verified_eligibility"] is r["group_assignment"] is None for r in gates))

    def test_lecture_links_are_candidates(self):
        links = list(calendar.links(self.rows))
        self.assertEqual(len(links),6)
        self.assertEqual(sum(len(x["same_course_discussions"]) for x in links),10)
        self.assertTrue(all(r["verified_links"] is r["eligible_seats"] is None for r in links))

    def test_exam_precedence_and_unresolved_anchors(self):
        self.assertEqual(self.exams["19347"]["basis"],"regular")
        self.assertEqual(self.exams["19347"]["date"],"2027-05-05")
        self.assertEqual(self.exams["19348"]["basis"],"no_exam_anchor")
        self.assertEqual(self.exams["24790"]["basis"],"special_department_label")
        self.assertEqual(self.exams["10983"]["date"],"2027-05-03")
        self.assertEqual(self.exams["19544"]["conflict_period"],"2027-04-30 13:30 15:30")
        self.assertIsNone(self.exams["19544"]["permission"])
        self.assertEqual(self.exams["36993"]["basis"],"individual_arrangement")

    def test_exhaustive_pairs_and_boundary(self):
        totals,exams,examples,pairs = self.review
        audit.verify(*self.review)
        self.assertEqual((len(pairs),len(examples)),(1540,30))
        self.assertEqual(totals["different_course_zero_gap_no_weekly_overlap"],146)
        self.assertEqual(Counter(x["course_a"] for x in examples)["EECS 280"],16)
        case = screen.pair(self.by_id["19544"],self.by_id["11391"],self.exams)
        self.assertEqual((case["overlap_minutes"],case["category"]),(0,"exam_candidate_only"))
        changed = deepcopy(pairs)
        changed[0]["overlap_minutes"] += 1
        with self.assertRaisesRegex(ValueError,"Weekly"):
            audit.verify(totals,exams,examples,changed)
        with self.assertRaisesRegex(ValueError,"Exhaustive"):
            audit.verify(totals,exams,examples[:-1],pairs)

    def test_report_replay_and_no_promotion(self):
        summary = report.verify()
        entry, = progress.progress_rows()
        for k in ("K","N","pass_95","hard_violations"):
            self.assertIsNone(entry[k])
            self.assertIsNone(summary[k])
        self.assertEqual(entry["status"],"reference_only")
        with self.assertRaisesRegex(ValueError,"whole-campus"):
            audit.verify(dict(summary,K=30),*self.review[1:])
        with self.assertRaisesRegex(ValueError,"formula"):
            report._csv([dict(field="=bad")])

    def test_public_references(self):
        readme = (calendar.ROOT / "README.md").read_text("utf-8")
        refs = re.findall(r"\]\(([^()]+)\)",readme)
        for u in calendar.source()["sources"].values():
            self.assertIn(u,refs)
        for ref in refs:
            if "://" in ref:
                uri = urlsplit(ref)
                self.assertEqual(uri.scheme,"https")
                self.assertIn(uri.netloc,{"lsa.umich.edu","ro.umich.edu"})
            else:
                self.assertTrue((calendar.ROOT / ref).is_file(),ref)
        self.assertIn("1,451 different-course pairs",readme)
        self.assertIn("11:00–12:00",readme)
