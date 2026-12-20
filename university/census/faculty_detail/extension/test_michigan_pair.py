from copy import deepcopy
import unittest

from . import michigan_pair as pair


class TestMichiganPair(unittest.TestCase):
    def test_two_distinct_courses(self):
        doc = pair.read(pair.FILE)
        row, = pair.validate(doc)
        self.assertEqual((row["lecture_denominator"], row["same_term"], row["not_same_term"]), (9090, 5622, 3468))
        self.assertEqual(row["share"], 0.61848185)
        self.assertIsNone(doc["facts"]["lecture"]["integrated_studio"][1])
        self.assertEqual(row["excluded_integrated_studio"], 348)
        self.assertFalse(row["current_term_observation"])
        self.assertEqual(doc["controls"]["discrete_course_pair_scheduled_minutes"],
                         {"traditional": 430, "extra_time": 480})
        self.assertEqual(next(pair.progress_rows())["status"], "reference_only")

    def test_lectures_and_lab_not_interchangeable(self):
        for key, i in (("traditional", 1), ("extra_time", 2), ("all", 1), ("integrated_studio", 0)):
            facts = deepcopy(pair.FACTS)
            facts["lecture"][key][i] += 1
            with self.assertRaises(ValueError):
                pair.reconcile(facts)

    def test_require_report_scope(self):
        with self.assertRaises(ValueError):
            pair.verify_text("General Chemistry at University of Michigan 9438 5970 3468")
