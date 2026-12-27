"""Check source separation and bounds against direct integer enumeration."""

from collections import defaultdict
from itertools import product
from unittest import TestCase

from .bounds import HERE, MODES, build, common_group_rates, conditional, counts, identify, load, progress_rows
from .report import markdown


def rounding_ok(count, p, n, mode):
    delta = 100 * count - p * n
    if mode == "nearest":
        return 2 * abs(delta) <= n
    if mode == "truncate":
        return 0 <= delta < n
    return delta == 0


class PilotTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = build()
        cls.rates = (54, 20, 67)

    def test_separate_measurements(self):
        notes = load()["observations"]
        self.assertEqual(len(notes), 10)
        self.assertEqual({k for k, v in notes.items() if v["unit"] == "people"},
                         {"tools", "first_year", "second_year"})
        self.assertEqual((notes["first_year"]["value"], notes["second_year"]["value"]), (971, 681))
        self.assertEqual(self.result["other_or_unspecified_year"], 532)
        self.assertEqual(len({notes[k]["base"] for k in ("placed", "first_two", "at_add", "survey", "one")}), 5)
        for key in ("schedule_population_observed", "waitlisted_people_observed",
                    "N", "K", "hard_violations", "pass_95"):
            self.assertIsNone(self.result[key])
        item, = progress_rows()
        self.assertEqual((item["term"], item["status"]), ("2014-fall", "reference_only"))
        self.assertTrue(all(item[k] is None for k in ("N", "K", "hard_violations", "pass_95")))
        self.assertEqual(markdown(self.result), (HERE / "README.md").read_text("utf8"))

    def test_integer_bands_against_all_counts(self):
        for n, p, mode in product((2, 5, 46, 98, 99, 100, 199, 200, 201, 2184),
                                  (0, 1, 20, 54, 67, 99, 100), MODES):
            brute = [i for i in range(n + 1) if rounding_ok(i, p, n, mode)]
            lo, hi = counts(p, n, mode)
            self.assertEqual(brute, list(range(lo, hi + 1)))

    def test_all_six_cell_assignments(self):
        # Three membership counts crossed with two offer statuses. Directly
        # enumerate every six-cell table with a total of one to eight people.
        for n in range(1, 9):
            samples = defaultdict(list)
            for one in range(n + 1):
                for two in range(n - one + 1):
                    other = n - one - two
                    for x, y, z in product(range(one + 1), range(two + 1), range(other + 1)):
                        c = x + y + z
                        rates = tuple((200 * count + n) // (2 * n) for count in (one, two, c))
                        samples[rates].append((other, y + z, n - c, one + 2 * two + 3 * other))
            for rates, rows in samples.items():
                trial = conditional(n, rates, "nearest")
                self.assertIsNotNone(trial)
                for name, scores in zip(("three_or_more", "multiple_with_offer", "no_offer", "memberships_min"),
                                        zip(*rows, strict=True), strict=True):
                    self.assertEqual(trial[name][0], min(scores))
                    if name != "memberships_min":
                        self.assertEqual(trial[name][1], max(scores))

    def test_nearest_smallest_witness(self):
        for n in range(1, 46):
            self.assertTrue(any(not any(rounding_ok(i, p, n, "nearest") for i in range(n + 1))
                                for p in self.rates))
        witness = (25, 9, 31)
        self.assertTrue(all(rounding_ok(i, p, 46, "nearest") for i, p in zip(witness, self.rates)))
        r = conditional(46, self.rates, "nearest")
        self.assertEqual(r["multiple_with_offer"], (6, 21))
        self.assertEqual(r["memberships_min"], (79, None))

    def test_counts_and_unboundedness(self):
        cap = self.result["if_all_waitlisted_used_pilot"]
        self.assertEqual([cap[k]["compatible_denominators"] for k in MODES], [21, 2110, 2114])
        self.assertEqual(cap["nearest"]["ranges"]["multiple_with_offer"], [6, 1015])
        self.assertEqual(cap["nearest"]["ranges"]["no_offer"], [15, 731])
        for mode in MODES:
            self.assertIsNone(self.result["waiting_without_cap"][mode][1])
            self.assertIsNotNone(conditional(10 ** 11, self.rates, mode))
        self.assertIsNone(conditional(2184, self.rates, "exact"))

    def test_endpoints_from_independent_half_point_cells(self):
        env = self.result["nearest_envelope"]
        self.assertEqual(env["multiple_with_offer"], [1200, 4650])
        self.assertEqual(env["min_memberships_per_10000"], 17050)
        self.assertEqual(env["three_or_more"], [2500, 2700])
        # Enumerate all 200-person edge cases using the rounding inequalities.
        options = [[i for i in range(201) if rounding_ok(i, p, 200, "nearest")] for p in self.rates]
        overlaps, memberships = [], []
        for one, two, offers in product(*options):
            memberships.append(50 * (one + 2 * two + 3 * (200 - one - two)))
            overlaps.extend(50 * z for z in range(offers + 1) if offers - z <= one and z <= 200 - one)
        self.assertEqual([min(overlaps), max(overlaps)], env["multiple_with_offer"])
        self.assertEqual(min(memberships), env["min_memberships_per_10000"])

    def test_malformed(self):
        for value in (True, "54", 101, -1):
            with self.assertRaises(ValueError):
                counts(value, 50, "exact")
        self.assertIsNone(conditional(100, (80, 40, 60), "exact"))
        with self.assertRaises(ValueError):
            common_group_rates((80, 40, 60), half_point_band=True)
        with self.assertRaises(ValueError):
            identify(self.rates, 45, "nearest")
        with self.assertRaises(ValueError):
            counts(50, 1, "assumed")

    def test_unrelated_html_rejected(self):
        from .extract import verify
        with self.assertRaises(ValueError):
            verify({"news": b"<p>54 percent and 20 percent</p>", "faculty": b"<p>2184</p>"})
