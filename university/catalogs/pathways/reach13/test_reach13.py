from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from ...model import read_json
from . import coverage as c, editions, inventory


class ReachThirteen(TestCase):
    def test_population_is_inherited_and_unrelated_school_rows_are_unchanged(self):
        previous = read_json(c.baseline.SNAPSHOT)
        now = c.verify()
        self.assertEqual([now["summary"][m]["program_ids"] for m in c.METRICS], [4217, 3017, 1409, 1062, 607])
        self.assertEqual(now["directory"]["primary"], previous["directory"]["primary"])
        self.assertEqual(now["directory"]["no_link_in_scope"], 115)
        self.assertEqual(now["directory"]["evidence_without_sample"], 2808)
        changed = {a["school_id"]: a for a, b in zip(now["schools"], previous["schools"], strict=True) if a != b}
        self.assertEqual(set(changed), {"cmu.edu", "vanderbilt.edu"})
        for key, expected in (("cmu.edu", [70, 66, 22, 20, 4]), ("vanderbilt.edu", [69, 66, 15, 15, 10])):
            self.assertEqual([changed[key]["counts"][m] for m in c.METRICS], expected)
        entries = list(c.progress_rows())
        self.assertEqual(len(entries), len(previous["schools"]))
        self.assertTrue(all(row["status"] == "reference_only" and row["run_id"] == c.VERSION and
                            row["artifact_path"].endswith("reach13/coverage.json") for row in entries))

    def test_independent_reconstruction_checks_all_unique_url_metric_program_triples(self):
        rows = editions.reconstruct()
        self.assertEqual(Counter(row["scope"] for row in rows.values()),
                         {"current": 17, "historical_only": 9, "future_only": 1})
        self.assertEqual(sum(len(row["references"]) for row in rows.values()), 32)
        actual = editions.claims(rows)
        self.assertEqual(len(actual), 90)
        self.assertEqual(actual, {x for module in c.NEW for x in module.support()})
        with patch.object(editions.nashville, "support", return_value=[]):
            with self.assertRaisesRegex(ValueError, "independently reconstructed"):
                c.build()

    def test_dual_edition_language_is_one_id_with_two_separate_references(self):
        both, = c.query("cmu.edu", title="Chinese")
        older, = c.query("cmu.edu", title="Chinese", period="historical")
        current, = c.query("cmu.edu", title="Chinese", period="current")
        self.assertEqual(older["program_id"], current["program_id"])
        self.assertEqual(len(both["sources"]), 2)
        self.assertEqual(older["edition_sources"][0]["basis"], "historical_major")
        self.assertEqual(current["edition_sources"][0]["basis"], "ba_concentration")
        self.assertFalse(list(c.query("cmu.edu", title="French", period="current")))
        self.assertEqual(len(list(c.query("cmu.edu", period="historical"))), 6)
        self.assertEqual(len(list(c.query("cmu.edu", added_only=True))), 12)

    def test_future_context_and_old_peabody_menu_do_not_acquire_current_plans(self):
        ai, = c.query("vanderbilt.edu", period="future")
        self.assertEqual(ai["name"], "AI Design and Practice")
        self.assertEqual(ai["scope"], "future_only")
        self.assertFalse(list(c.query("vanderbilt.edu", period="future", metric=c.NAMED)))
        self.assertFalse(list(c.query("vanderbilt.edu", period="historical", metric=c.SAMPLE)))
        self.assertEqual(len(list(c.query("vanderbilt.edu", period="historical", metric=c.NAMED))), 8)
        music, = c.query("vanderbilt.edu", metric=c.FOUR, period="current")
        self.assertIn("Blair-to-Peabody", music["name"])

    def test_ambiguous_name_and_missing_codes_stay_open(self):
        excluded, = c.query("cmu.edu", title="Social and Political History")
        self.assertEqual(excluded["scope"], "excluded")
        self.assertEqual(excluded["sources"], [])
        self.assertIn("insufficient", excluded["exclusion"])
        stats, = c.query("cmu.edu", title="Statistics", metric=c.FOUR, added_only=True)
        self.assertEqual(stats["sources"], [])
        self.assertEqual(stats["edition_sources"], [])
        self.assertEqual(stats["scope"], "current")
        self.assertTrue(all(r["sources"] is None and r["edition_sources"] is None
                            for r in c.query("bu.edu", metric=c.YEAR)))
        with self.assertRaises(ValueError):
            list(c.query("cmu.edu", period="guess"))

    def test_context_modules_remain_separate(self):
        data = inventory.inspect()
        self.assertFalse(set(data["context_only"]) & set(data["program_modules"]))
        self.assertEqual(len(data["context_only"]), 7)
        self.assertEqual(len(data["context_only"]["uva_register"]), 2)
        self.assertEqual(set(inventory.EARLY) | {x.__package__.split(".")[-1] for x in c.SOURCES},
                         set(data["program_modules"]))
