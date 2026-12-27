"""Check school scope, anonymized projections, disclosure limits and sensitivity cases."""

from copy import deepcopy
import json
from random import Random
from unittest import TestCase

from .aggregate import FIELDS, from_bytes, incidence, summarize
from .independent import check_graph, independent
from .report import markdown
from .review import HERE, NONE, build, compare, load, progress_rows


def fixture():
    return [["1", "1", "A", "0"], ["1", "2", "A", "0"],
            ["2", "1", "B", "0"], ["2", "2", "B", "0"], ["2", "3", "B", "0"],
            ["3", "1", "C", "1"], ["3", "2", "C", "1"], ["4", "2", "D", "0"]]


class ProjectionTests(TestCase):
    def test_distinguishes_projections(self):
        rows = fixture()
        summary = summarize([FIELDS, *rows], 1)
        x = summary["level0"]
        self.assertEqual((x["people"], x["classes"], x["registrations"]), (3, 3, 6))
        self.assertEqual((x["unique_peer_pairs"], x["peer_pair_occurrences"]), (3, 4))
        self.assertEqual((x["distinct_class_pairs"], x["class_pair_occurrences"]), (3, 4))
        self.assertEqual(x["people_with_pairs"], 2)
        self.assertEqual(x["below_weight"]["2"], {"any_pair": 1, "every_pair": 0})
        self.assertEqual(x["below_weight"]["5"], {"any_pair": 2, "every_pair": 2})
        self.assertEqual(summary["mixed"], {"classes": 2, "registrations_level0": 5,
                                            "registrations_other": 2})
        self.assertEqual(summary["all_levels"]["unique_peer_pairs"], 6)
        self.assertEqual(summary["all_levels"]["peer_pair_occurrences"], 9)
        check_graph(rows, summary)

    def test_order_and_chunk_invariance(self):
        rows = fixture()
        expected = summarize([FIELDS, *rows], 1)
        Random(42).shuffle(rows)
        for chunk in [1, 2, 3, 128]:
            self.assertEqual(summarize([FIELDS, *rows], chunk), expected)
        self.assertEqual(summarize([FIELDS, *reversed(rows)]), expected)
        with self.assertRaises(ValueError):
            summarize([FIELDS, *rows], 0)

    def test_100_boundary(self):
        rows = [[str(p), str(c), "F", "0"] for p in range(99) for c in range(2)]
        rows.extend([["99", "0", "F", "1"], ["99", "1", "F", "1"]])
        x = summarize([FIELDS, *rows], 17)
        self.assertEqual(x["level0_by_own_size"]["at_least_100"]["people"], 0)
        self.assertEqual(x["level0_by_combined_size"]["at_least_100"],
                         dict(people=99, at_least_two=99, registrations=198))
        check_graph(rows, x)

    def test_singletons(self):
        rows = [["1", "1", "A", "0"], ["2", "2", "B", "1"]]
        x = summarize([FIELDS, *rows])
        self.assertEqual(x["all_levels"]["unique_peer_pairs"], 0)
        self.assertEqual(x["level0"]["people_with_pairs"], 0)
        check_graph(rows, x)

    def test_invalid_input(self):
        for v in [fixture()[0], ["2", "7", "A", "1"], ["none", "2", "A", "0"],
                  ["3", "3", "Z", "2"], ["1", "1"], ["2", "3", "", "0"]]:
            with self.assertRaises(ValueError):
                summarize([FIELDS, *fixture(), v])
        for fn in (from_bytes, incidence):
            with self.assertRaises(ValueError):
                fn(b"untrusted")
        with self.assertRaises(ValueError):
            independent(b"untrusted", {})

    def test_published_counts(self):
        x = build()
        level = x["aggregate"]["level0"]
        self.assertEqual((level["people"], level["classes"], level["registrations"]), (14811, 4209, 83024))
        self.assertEqual((level["distinct_class_pairs"], level["class_pair_occurrences"]), (120573, 201409))
        self.assertEqual((level["unique_peer_pairs"], level["excess_peer_occurrences"]), (4582808, 539719))
        self.assertEqual(level["class_pair_weights"]["1"]["unique_class_pairs"], 94409)
        self.assertEqual(level["below_weight"]["2"], dict(any_pair=13567, every_pair=357))
        self.assertEqual(x["contrasts"]["original_all_level_peer_difference"], 2)
        self.assertEqual(x["contrasts"]["change_of_size_base"],
                         dict(classes=16, people=141, at_least_two=339, registrations=975))

    def test_tamper(self):
        refs, x = load()
        for field in ("registrations", "unique_peer_pairs", "class_pair_occurrences", "distinct_class_pairs"):
            altered = deepcopy(x)
            altered["level0"][field] += 1
            with self.assertRaises(ValueError):
                compare(refs, altered)
        tmp = summarize([FIELDS, *fixture()])
        tmp["level0"]["unique_peer_pairs"] += 1
        with self.assertRaises(ValueError):
            check_graph(fixture(), tmp)

    def test_output(self):
        x = build()
        self.assertFalse(x["holdout_eligible"])
        row, = progress_rows()
        for item in (x, row):
            self.assertEqual(item["evidence_type"], "real_partial")
            self.assertEqual(item["status"], "reference_only")
            for field in NONE:
                self.assertIsNone(item[field])
        self.assertEqual(markdown(x), (HERE / "README.md").read_text("utf8"))
        for key in FIELDS:
            self.assertNotIn(key, json.dumps(x))
