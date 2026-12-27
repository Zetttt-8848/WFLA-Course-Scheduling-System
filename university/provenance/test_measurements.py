"""Check units, study windows and nonidentification examples independently."""

import itertools
import json
import unittest

from .measurements import DATA, audit, markdown, union_bounds


class TestMeasurementLimits(unittest.TestCase):
    def test_published_partition_and_observation_windows(self):
        r = audit()
        net = r["historical_counts"]["michigan_network"]
        self.assertEqual((net["cohort_nodes"], net["other_nodes"], net["all_nodes"]), (6738, 62208, 68946))
        self.assertEqual(net["course_nodes"], 6152)
        self.assertEqual(r["michigan_enrollment_total_across_selected_course_rows"], 91471)
        self.assertEqual(r["michigan_largest_selected_course_row"], 20231)
        self.assertEqual(r["historical_counts"]["berkeley_example"]["reported_courses"], 14)
        self.assertEqual((r["institutions"], r["reviewed_sources"]), (13, 28))
        self.assertTrue(all(r[k] is None for k in ("N", "K", "pass_95")))
        self.assertEqual(markdown(json.loads(DATA.read_text("utf8"))),
                         DATA.with_name("MEASUREMENTS.md").read_text("utf8"))

    def test_reject_compressed_periods_and_unverified_sources(self):
        for key, field, value in [
            ("michigan_table", "period", "2011-fall/2016-fall"),
            ("michigan_network", "all_nodes", 68945),
            ("berkeley_example", "url", "https://example.org/"),
            ("berkeley_example", "unit", ""),
        ]:
            d = json.loads(DATA.read_text("utf8"))
            d["historical"][key][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit(d)

    def test_queue_bounds_by_full_enumeration(self):
        for a, b, c in itertools.product(range(3), repeat=3):
            universe = range(a + b + c)
            choices = (list(itertools.combinations(universe, size)) for size in (a, b, c))
            counts = {len(set(x + y + z)) for x, y, z in itertools.product(*choices)}
            self.assertEqual(union_bounds((a, b, c)), (min(counts), max(counts)))
        self.assertEqual(audit()["logic_check"]["queue_identity_allocations_by_people_affected"], {"1": 2, "2": 7})

    def test_unknown_count_does_not_become_zero(self):
        for invalid in ([], [None], [False], [0.5], [10, -1]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                union_bounds(invalid)


if __name__ == "__main__":
    unittest.main()
