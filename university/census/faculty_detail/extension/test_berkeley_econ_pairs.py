import itertools
import unittest

from . import berkeley_econ_pairs as m


class PairBounds(unittest.TestCase):
    def test_shared(self):
        d = m.read(m.FILE)
        result, = m.validate(d)
        self.assertEqual(m.digest(d), m.digest(m.collect()))
        self.assertEqual([result[k] for k in ("posted_and_enrolled_untimed", "posted_and_enrolled_gap_0",
                                             "posted_and_enrolled_gap_10", "posted_and_enrolled_gap_15",
                                             "fixed_discussion_counts_gap_15", "posted_only_untimed")],
                         [606, 606, 606, 479, 464, 629])
        self.assertEqual(result["certificate_count"], 108)
        self.assertEqual(list(m.progress_rows())[0]["evidence_type"], "public_simulation")

    def test_demand(self):
        requests = {("ECON 101A", "ECON 140"): 42, ("ECON 100A", "ECON 140"): 80}
        self.assertEqual(m.conditional_upper(requests, gap=0)["pair_deficit_lower"], 42)
        self.assertEqual(m.conditional_upper(requests, gap=None)["pair_deficit_lower"], 0)
        with self.assertRaises(ValueError):
            m.conditional_upper(requests, gap=True)
        with self.assertRaises(ValueError):
            m.conditional_upper({("ECON 141", "ECON 140"): 1}, gap=0)

    def test_every_small_bipartite_graph(self):
        links = list(itertools.product("ab", "cd"))
        for bits in itertools.product((False, True), repeat=4):
            active = [pair for pair, included in zip(links, bits) if included]
            for caps in itertools.product((1, 2), repeat=4):
                limits = dict(zip("abcd", caps))
                edges = {("S", "a"): caps[0], ("S", "b"): caps[1], ("c", "T"): caps[2], ("d", "T"): caps[3]}
                edges.update({pair: 10 for pair in active})
                witness, cut = m._flow(edges, active)
                brute = 0
                for units in itertools.product(range(3), repeat=len(active)):
                    if all(sum(q for q, pair in zip(units, active) if i in pair) <= n for i, n in limits.items()):
                        brute = max(brute, sum(units))
                self.assertEqual(sum(p[2] for p in witness), brute)
                self.assertEqual(sum(q for (i, j), q in edges.items() if i in cut and j not in cut), brute)

    def test_clock_and_building(self):
        rows = m._data()
        self.assertTrue(m._compatible(rows, ["21898", "21852"], 15))
        self.assertFalse(m._compatible(rows, ["21868", "21852"], 0))
        self.assertTrue(m._compatible(rows, ["21868", "21852"], None))
        for k in ("_compatible", "_pair_valid"):
            pred = getattr(m, k)
            self.assertTrue(pred(rows, ["21898", "21860"], 10))
            rows["21860"]["meetings"][0]["room"] = "Hypothetical 123"
            self.assertFalse(pred(rows, ["21898", "21860"], 15))

    def test_bad_witness(self):
        d = m.read(m.FILE)
        d["cases"][0]["flows"][0][2] += 1
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        d["cases"][0]["source_side"].append(m.SINK)
        with self.assertRaises(ValueError):
            m.validate(d)
