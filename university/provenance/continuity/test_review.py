"""Check campus separation, scope, source integrity and conditional interval arithmetic."""

from unittest import TestCase

from .report import markdown
from .review import HERE, NONE, build, check, contrasts, load, progress_rows, rounded_count, rounded_total


class ContinuityTests(TestCase):
    def test_cohort(self):
        x = build()
        self.assertEqual((x["previous_campuses"], x["additional_campuses"], x["reviewed_campuses"]),
                         (16, 25, 41))
        self.assertEqual((len(x["cases"]), x["distinct_sources"], x["measurements"]), (28, 34, 90))
        self.assertEqual(x["kinds"]["scope"], 2)
        self.assertFalse(x["holdout_eligible"])
        self.assertEqual(len({r["school_id"] for r in x["cases"]}), 25)
        text = markdown(x)
        self.assertEqual(text, (HERE / "README.md").read_text("utf8"))
        for item in x["cases"]:
            for ref in item["sources"]:
                self.assertIn(ref["url"], text)

    def test_metrics_excluded(self):
        rows = list(progress_rows())
        self.assertEqual(len({(r["school_id"], r["term"], r["scenario_id"]) for r in rows}), 28)
        for row in rows:
            self.assertEqual((row["status"], row["evidence_type"]), ("reference_only", "real_partial"))
            for k in NONE:
                self.assertIsNone(row[k])
            self.assertNotIn("comparisons", row["coverage"])

    def test_scope(self):
        rows = load()["cases"]
        x = contrasts(rows)
        self.assertEqual(x["northwestern_scheduled_closure_hours"], 40)
        self.assertEqual(x["emory_notice_to_planned_restart_days"], 12)
        self.assertEqual(x["washu_checked_mode_totals"]["2020-fall"], {"separate_modes": 3, "courses": 254})
        self.assertEqual(x["washu_checked_mode_totals"]["2021-spring"], {"separate_modes": 5, "courses": 271})
        rows["washu_fall"]["metrics"][1]["value"] += 1
        with self.assertRaises(ValueError):
            contrasts(rows)
        rows = load()["cases"]
        rows["dartmouth"]["metrics"][0]["unit"] = "students"
        with self.assertRaises(ValueError):
            contrasts(rows)

    def test_conditional_dartmouth(self):
        expected = [n for n in range(884, 1800) if (200 * 884 + n) // (2 * n) == 94]
        self.assertEqual(expected, list(range(936, 946)))
        self.assertEqual(rounded_total(884, 94), (min(expected), max(expected)))
        self.assertEqual(contrasts(load()["cases"])["conditional_dartmouth"]["outside_offered_group"], [52, 61])
        with self.assertRaises(ValueError):
            rounded_total(True, 94)
        with self.assertRaises(ValueError):
            rounded_total(1, 94)

    def test_survey_intersections(self):
        x = contrasts(load()["cases"])["conditional_bu"]
        self.assertEqual(x["both"], [2395, 2784])
        count = 5204
        for p, key in ((94, "synchronous"), (53, "opportunity")):
            options = [n for n in range(count + 1) if (200 * n + count) // (2 * count) == p]
            self.assertEqual(tuple(x[key]), (min(options), max(options)))
            self.assertEqual(rounded_count(count, p), tuple(x[key]))
        self.assertEqual(rounded_count(200, 0), (0, 0))
        self.assertEqual(rounded_count(200, 100), (199, 200))
        with self.assertRaises(ValueError):
            rounded_count(1, 53)

    def test_drift(self):
        d = load()
        d["cases"]["princeton"]["metrics"][1]["value"] = 25
        with self.assertRaisesRegex(ValueError, "Evidence changed"):
            check(d)
        d = load()
        d["cases"]["mit"]["sources"][0]["url"] = "https://mit.edu.example.com/"
        with self.assertRaisesRegex(ValueError, "publisher"):
            check(d)
        d = load()
        d["cases"]["yale"]["metrics"][0]["source"] = 2
        with self.assertRaisesRegex(ValueError, "Missing source"):
            check(d)
