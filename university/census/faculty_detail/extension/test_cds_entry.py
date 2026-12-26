from unittest import TestCase

from ..common import digest
from . import cds_entry as c


class TestEntry(TestCase):
    def test_archive(self):
        stats = c.validate(c.read(c.FILE))
        self.assertEqual(len(stats), 31)
        self.assertEqual(len(list(c.progress_rows())), 31)
        self.assertEqual(sum(not r["unreported_detail_cells"] for r in stats.values()), 21)
        self.assertEqual(sum(r["unreported_detail_cells"] for r in stats.values()), 29)
        self.assertEqual(stats["cmu.edu"]["first_time_first_year"], 1925)
        self.assertEqual(stats["rice.edu"]["degree_seeking"], 4793)
        self.assertEqual(stats["usc.edu"]["year_qualification"], "2024-25_header_2025_question")
        self.assertIsNone(stats["upenn.edu"]["other_for_credit"])
        self.assertEqual(stats["ucla.edu"]["other_for_credit"], 0)
        self.assertIsNone(stats["ucsd.edu"]["other_for_credit"])
        self.assertEqual(stats["georgetown.edu"]["degree_seeking"], 7618)

    def test_berkeley(self):
        s = c.summary("berkeley.edu")
        self.assertEqual([n for _, _, n in c.rows("berkeley.edu")],
                         [6654, 246, 24757, 254, 33, 8, 1422, 139])
        self.assertEqual([s["undergraduates"], s["degree_seeking"], s["other_for_credit"]], [33513, 33120, 393])
        self.assertEqual([s["uc_minus_all"], s["uc_minus_degree"]], [-391, 2])
        self.assertIsNone(s["registered_units"])
        with self.assertRaises(ValueError):
            c.rows("missing.edu")

    def test_mutations(self):
        for k, i, n in [("ucsd.edu", 4, 0), ("berkeley.edu", 1, 248), ("yale.edu", 3, 0)]:
            d = c.read(c.FILE)
            d["facts"][k]["full_time"][i] = n
            d["sources"][k]["selected_sha256"] = digest(d["facts"][k])
            with self.assertRaises(ValueError):
                c.validate(d)
