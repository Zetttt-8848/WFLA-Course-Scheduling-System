import unittest
from . import records as r


class Michigan(unittest.TestCase):
    def test_profiles(self):
        report = r.verify()
        self.assertEqual(report, next(r.progress_rows())["coverage"])
        self.assertEqual((report["term_cells"], report["terms_abroad"], report["empty_cells"]), (48, 3, 2))
        self.assertEqual(sum(report["elective_markers"].values()), 30)

    def test_joint_term(self):
        bundles = list(r.term_options(1, available_codes={"MATH 115", "MATH 116", "ECON 101"}))
        self.assertEqual(len(bundles), 6)
        self.assertEqual(bundles[2]["available"], ["MATH 116", "ECON 101"])
        self.assertEqual(bundles[2]["credits"]["ECON 101"]["half_term"], 3)
        self.assertFalse(bundles[-1]["items"])
        subset = list(r.term_options(2, "winter", available_codes={"ECON 402"}))[2]
        self.assertEqual(subset["unknown_credit_codes"], ["ECON 453"])
        self.assertEqual(subset["not_observed"], ["ECON 453"])

    def test_repeat_and_transfer(self):
        exchange = list(r.term_options(3))[4]
        self.assertEqual(exchange["items"], [{"elective": "3E*"}])
        self.assertTrue(exchange["abroad"])
        self.assertIsNone(exchange["available"])
        self.assertEqual(list(r.term_options(4))[3]["items"], [{"elective": "4E"}] * 2)

    def test_guard(self):
        for args in [(True, "fall"), (1, "spring"), (5, "winter")]:
            with self.assertRaises(ValueError):
                list(r.term_options(*args))
        with self.assertRaises(ValueError):
            list(r.term_options(1, available_codes="ECON 101"))
