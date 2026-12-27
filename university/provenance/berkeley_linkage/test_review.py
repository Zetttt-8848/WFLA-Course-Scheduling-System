"""Independent checks on the historical grouped observation. No private inputs."""

from copy import deepcopy
from itertools import product
import json
from unittest import TestCase

from .project import linked_cap, project, tiers
from .report import markdown
from .review import HERE, build, load, progress_rows


def row(limit, enrolled, waitlisted):
    return dict(limit=limit, enrolled=enrolled, waitlisted=waitlisted)


class BerkeleyLinkageTest(TestCase):
    def test_cross_foot(self):
        r = build()
        self.assertEqual(r["lecture"], {"rows": 26, "open": 799, "limit": 5401, "enrolled": 4602,
                                         "waitlisted": 675})
        self.assertEqual(r["discussion"], {"rows": 157, "open": 536, "limit": 4410, "enrolled": 3874,
                                            "waitlisted": 531})
        self.assertEqual((r["undergraduate_catalog_rows"], r["panels"], r["equal_totals"]), (183, 19, 18))
        self.assertEqual((r["lecture_ceiling"], r["mixed_ceiling"], r["reduction"]), (20, 12, 8))
        self.assertEqual((r["lecture_min_remaining"], r["mixed_min_remaining"]), (655, 663))
        self.assertEqual(markdown(r), (HERE / "README.md").read_text("utf8"))

    def test_reconstruct_histogram(self):
        obs = load()
        for key, n, total in [("all_lecture", 26, 20), ("matched_lecture", 18, 12),
                              ("matched_lecture_and_discussion", 18, 4)]:
            counts = [n, *obs["at_least"][key], 0]
            hist = [a - b for a, b in zip(counts, counts[1:])]
            self.assertEqual(sum(hist), n)
            self.assertTrue(all(x >= 0 for x in hist))
            self.assertEqual(sum(i * k for i, k in enumerate(hist)), total)
            self.assertEqual(tiers([i for i, k in enumerate(hist) for _ in range(k)]), obs["at_least"][key])

    def test_direct_enumeration(self):
        checked = 0
        cases = list(product(range(3), repeat=3))
        for left, right, cap in product(cases, cases, range(6)):
            parent = row(cap, left[1] + right[1], left[2] + right[2])
            feasible = [a + b for a, b in product(range(left[2] + 1), range(right[2] + 1))
                        if (not a or left[1] + a <= left[0]) and (not b or right[1] + b <= right[0])
                        and (not a + b or parent["enrolled"] + a + b <= cap)]
            self.assertEqual(linked_cap(parent, [row(*left), row(*right)]), max(feasible))
            checked += 1
        self.assertEqual(checked, 4374)

    def test_unknown_components(self):
        for group in [None, [], [row(5, 2, 3)], [row(5, 1, 4)]]:
            self.assertIsNone(linked_cap(row(5, 1, 3), group))
        with self.assertRaises(ValueError):
            linked_cap(row(5, 1, 1), [row(3, 1, -1)])
        self.assertEqual(linked_cap(row(5, 1, 3), [row(1, 1, 3)]), 0)

    def test_scope_and_integrity(self):
        obs = load()
        for field, value in [("holdout_eligible", True), ("term", "2026-fall"),
                             ("effective_time", obs["end_utc"]), ("phase", "formal")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                build({**obs, field: value})
        for values in [[7], [3, 3, 5], [-1], [None], [False], []]:
            bad = deepcopy(obs)
            bad["at_least"]["matched_lecture_and_discussion"] = values
            with self.assertRaises(ValueError):
                build(bad)
        with self.assertRaises(ValueError):
            project(obs)

    def test_only_grouped_observations(self):
        text = json.dumps(load())
        for field in ("class_number", "instructor", "student_id", "course_name", "class_id",
                      "discussion_id", "body_sha256", "cookie", "email"):
            self.assertNotIn('"' + field + '"', text)
        ledger, = progress_rows()
        self.assertEqual(ledger["term"], "2027-spring")
        self.assertEqual(ledger["evidence_type"], "real_partial")
        self.assertIs(ledger["coverage"]["holdout_eligible"], False)
        self.assertEqual(ledger["coverage"]["phase"], "development_observation")
        self.assertTrue(all(ledger[k] is None for k in ("N", "K", "pass_95", "hard_violations")))
