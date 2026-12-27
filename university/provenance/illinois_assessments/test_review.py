"""Independent decimal checks, transcription guards and denominator counterexamples."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from unittest import TestCase

from ..relocations.review import NONE
from .fetch import metric_rows, verify
from .report import markdown
from .review import DESIGNS, HERE, METRICS, build, example_histogram, interval, load, progress_rows, scale_check


class IllinoisBookingTests(TestCase):
    def test_status(self):
        x = build()
        p, = progress_rows()
        for row in (x, x["evidence"], p):
            self.assertEqual(row["status"], "reference_only")
            self.assertEqual({k: row[k] for k in NONE}, NONE)
        self.assertFalse(x["holdout_eligible"])
        self.assertFalse(x["evidence"]["holdout_eligible"])
        self.assertEqual(x["histogram_type"], "synthetic_arithmetic_only")
        self.assertEqual(p["coverage"]["courses_asee2016"], 8)
        self.assertEqual(p["coverage"]["exams_taken_gt"], 20000)
        self.assertNotIn("illustrative_histograms", x["evidence"])

    def test_scale_endpoints(self):
        z = scale_check(load())
        self.assertEqual(z, {"pairs": 6, "lower": "13051/291", "upper": "3827/85",
                             "first_integer": 45, "last_integer": 45})
        self.assertEqual(interval("5.300"), (Fraction(10599, 2000), Fraction(10601, 2000)))
        self.assertNotEqual(interval("5.30"), interval("5.300"))
        for invalid in (True, 5.3, "-5.300", "0.00", "3e2"):
            with self.assertRaises(ValueError):
                interval(invalid)

    def test_matched_percentages(self):
        x = load()
        for i, name in ((0, "uniform"), (3, "full")):
            for metric in METRICS:
                e = Decimal(x["fit_asee2017"]["slot"][metric][i])
                got = (e * 100 / 45).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                self.assertEqual(str(got), x["capacity_lats2016"]["pct_per_slot"][name][metric])
        x["capacity_lats2016"]["normalizer"] = 49
        with self.assertRaises(ValueError):
            scale_check(x)
        x = load()
        x["fit_asee2017"]["slot"]["rmse"][-1] = "5.999"
        with self.assertRaises(ValueError):
            scale_check(x)

    def test_split_distinct(self):
        comparison = build()["evidence"]["comparisons"]
        full, split = (comparison[k] for k in DESIGNS)
        self.assertEqual(full["day"]["worse_than_uniform"],
                         {"median_ae": ["days_remaining_only", "hour_of_week_only"]})
        self.assertEqual(full["slot"]["worse_than_uniform"], {})
        self.assertEqual(Fraction(split["slot"]["relative_reduction"]["mae"]), Fraction(2254 - 1768, 2254))
        self.assertEqual(Fraction(full["slot"]["relative_reduction"]["mae"]), Fraction(6526 - 3237, 6526))
        for design in (full, split):
            for unit in ("slot", "day"):
                for rate in design[unit]["relative_reduction"].values():
                    self.assertTrue(0 < Fraction(rate) < 1)

    def test_histogram_counterexamples(self):
        examples = build()["illustrative_histograms"]
        for z in examples:
            counts = z["counts_by_changes"]
            self.assertEqual(sum((int(k) + 1) * v for k, v in counts.items()), 5000)
            self.assertEqual(sum(counts.values()), 2900)
            self.assertEqual(50 * z["cancellations"], 21 * z["bookings"])
            self.assertEqual(50 * z["no_changes"], 29 * z["chains"])
        self.assertEqual([z["multiple_changes"] for z in examples], [882, 441])
        for hist in ({}, {1: -1}, {True: 78}, {-2: 5}, {1: 0}, {2: True}):
            with self.assertRaises(ValueError):
                example_histogram(hist)

    def test_offline_parser(self):
        for split in (True, False):
            line = "0.123 (stddev 0.4) 0.12 (stddev 0.012)" if split else "0.123 0.4 0.12 0.012"
            rows = " ".join(m + " " + line for m in ("RMSE", "MAE", "Median AE") * 2)
            parsed = metric_rows(rows, split)
            self.assertEqual(parsed["day"]["median_ae"], ["0.123", "0.4", "0.12", "0.012"])
            with self.assertRaises(ValueError):
                metric_rows(rows.replace("MAE", "MSE", 1), split)
            with self.assertRaises(ValueError):
                metric_rows(rows, not split)
        with self.assertRaises(ValueError):
            verify(b"%PDF-fake", "lats2016", load())

    def test_report(self):
        x = build()
        report = markdown(x)
        self.assertEqual(report, (HERE / "README.md").read_text("utf8"))
        self.assertIn("21.56%", report)
        self.assertIn("50.40%", report)
        for paper in x["evidence"]["details"]["documents"].values():
            self.assertIn(paper["url"], report)
