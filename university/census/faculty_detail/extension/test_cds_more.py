from unittest import TestCase

from ..common import digest
from . import cds_more as m


class TestMore(TestCase):
    def test_terms(self):
        all_data = m.inventory()
        self.assertEqual(len(all_data), 41)
        self.assertEqual(len(list(m.progress_rows())), 10)
        self.assertEqual(all_data["bc.edu"]["minus_same_fall_ipeds"], -660)
        self.assertEqual(all_data["virginia.edu"]["minus_same_fall_ipeds"], 16)
        self.assertEqual(all_data["uci.edu"]["uc_minus_degree"], 0)
        self.assertTrue(all_data["uchicago.edu"]["header_conflict"])
        self.assertEqual(all_data["brown.edu"]["other_for_credit"], 755)
        with self.assertRaises(ValueError):
            m.rows("bc.edu", 2025)

    def test_unavailable(self):
        self.assertTrue(all(n is None for _, _, n in m.rows("nyu.edu", 2025)))
        self.assertEqual([n for _, _, n in m.rows("jhu.edu", 2025)],
                         [1389, 3, 4229, 58, None, None, 30, 645])
        self.assertEqual([n for _, _, n in m.rows("mit.edu", 2025)],
                         [1152, 3, 3370, None, None, None, 36, None])
        self.assertEqual([n for _, _, n in m.rows("unc.edu", 2025)],
                         [5084, 147, 15565, 220, 7, 37, 498, 449])

    def test_reject_tampering(self):
        for k, i, n in [("mit.edu", 4, 0), ("jhu.edu", 0, 0), ("virginia.edu", 3, 17122)]:
            d = m.read(m.FILE)
            d["facts"][k]["full_time"][i] = n
            d["sources"][k]["selected_sha256"] = digest(d["facts"][k])
            with self.assertRaises(ValueError):
                m.validate(d)
