from collections import Counter
from itertools import combinations
import unittest

from . import records, options


class PriceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = records.rules()
        cls.checks = records.checks()

    def test_scope(self):
        summary = records.verify()
        self.assertEqual((3, 9, 222, 117), tuple(summary[k] for k in
                     ("program_ids", "sources", "course_slots_excluding_capstones", "course_labels")))
        self.assertEqual({"evidence", "named_list"}, {metric for metric, _, _ in records.support()})
        self.assertEqual(3, len({r["program_id"] for r in records.courses()}))

    def test_cadence(self):
        items = list(records.courses())
        self.assertEqual({2026}, {i["explicit_fall"] for i in items if i["codes"] == ["PPD 404"] and i["explicit_fall"]})
        self.assertEqual({2027}, {i["explicit_fall"] for i in items if i["codes"] == ["PPD 344"] and i["explicit_fall"]})
        self.assertEqual(19, sum(i["cadence"] == "irregular" for i in items))
        self.assertEqual(3, len({r["topic"] for r in items if r["codes"] == ["PPD 499"]}))

    def test_law_and_data_options(self):
        first = self.docs["law"]["groups"]["required"][0]
        self.assertEqual(["PPD 357", "LAW 200w"], first["codes"])
        self.assertEqual([["PPD 203", "ECON 203"]], first["prerequisites_of_first"])
        self.assertEqual("first_only", first["season_scope"])
        self.assertEqual(480, self.checks["policy_tracks"]["law"][0]["track_choices"])
        self.assertEqual(12, self.docs["data"]["conditions"]["elective_units"])
        self.assertEqual([20, 8], self.docs["policy"]["conditions"]["overview_track_units"])
        for chosen in options.track_options(self.docs["data"], confirmed_units=False):
            self.assertEqual(len(chosen), len({code for code, row in chosen}))

    def test_gpa_and_internship(self):
        cap = self.docs["policy"]["conditions"]["capstone"]
        self.assertEqual(96, cap["min_units_to_start"])
        self.assertEqual(["PPD 497a", "PPD 497b"], cap["options"][1]["codes"])
        self.assertEqual(["fall", "spring"], cap["options"][1]["seasons"])
        self.assertEqual("price", self.docs["red"]["conditions"]["capstone"]["options"][1]["gpa"]["scope"])
        self.assertIsNone(self.docs["urban"]["conditions"]["internship_eligibility"]["applies_to_program_confirmed"])
        self.assertEqual(140, self.docs["policy"]["conditions"]["internship_eligibility"]["hours"])

    def test_independent_elective_totals(self):
        credits = [r["units"] for r in self.docs["red"]["groups"]["electives"]]
        self.assertEqual(39, len(credits))
        combo = Counter((n, sum(vals)) for n in (3, 4) for vals in combinations(credits, n) if sum(vals) in (11, 12))
        self.assertEqual({(v["n"], v["units"]): v["combinations"] for v in self.checks["red_elective_counts"]}, combo)
        self.assertEqual(15655, sum(combo.values()))
        self.assertEqual(1820, self.checks["old_urban_known_unit_counts"][0]["combinations"])

    def test_specialization_gap(self):
        self.assertEqual(16, self.docs["urban"]["conditions"]["specialization_units"])
        self.assertEqual([[12], [12]], [r["all_reviewed_slots_units"]
                                      for r in self.checks["urban_specialization_16_units"]])
        self.assertEqual({"PPD 345", "PPD 346", "PPD 245g", "PPD 427L"},
                         set(self.checks["urban_core_literal_differences"]["only_after"]))


if __name__ == "__main__":
    unittest.main()
