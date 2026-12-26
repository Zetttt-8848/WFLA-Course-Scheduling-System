from unittest import TestCase

from . import parse as p, proof, sequence as seq, records as r


class Grids(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = list(r.load_paths())

    def one(self, title):
        sample, = [h for h in self.paths if h["title"] == title]
        return sample

    def test_release(self):
        m = r.verify()
        self.assertEqual([m[f] for f in ("primary", "ids", "named_ids", "sample_ids", "ids_with_first_four")],
                         [194, 182, 173, 178, 124])
        self.assertEqual(m["terms"], 1792)
        self.assertEqual(next(r.progress_rows())["coverage"], m)
        self.assertEqual(len(self.paths), len({p["id"] for p in self.paths}))
        self.assertEqual(sum(not p["program_ids"] for p in self.paths), 1)

    def test_partial_and_combined(self):
        bs = self.one("Aerospace Engineering, BS")
        ms = self.one("Aerospace Engineering, BS-MS")
        self.assertEqual(len(bs["terms"]), 8)
        self.assertEqual((len(ms["terms"]), ms["terms"][-1]["year"], ms["hours"]), (10, 5, "153"))
        self.assertNotEqual(bs["program_ids"], ms["program_ids"])
        p = self.one("Liberal Studies, BLS")
        self.assertEqual([t["semester"] for t in p["terms"] if t["year"] == 6], [1, 2, None])
        self.assertEqual((len(p["terms"]), p["hours"], p["balance"]), (23, "120", "exact"))
        self.assertTrue(p["missing_term_labels"])
        self.assertEqual(len(self.one("Computer Science + Education, BS")["years_with_codes"]), 0)
        self.assertTrue(self.one("Actuarial Science, BSLAS")["repeated_label"])

    def test_ambiguity(self):
        rows = r.programs()
        bad, = [v for v in rows if v["degree"] == "BS + MFA"]
        self.assertEqual(bad["variants"], [])
        self.assertEqual(bad["excluded"][0]["method"], "inconsistent_MFA")
        special = [d for d in rows if d["url"] == proof.INDIVIDUAL]
        self.assertEqual(len(special), 2)
        self.assertTrue(all(not d["variants"][0]["samples"] for d in special))
        self.assertEqual({s.get("track") for s in self.paths if s["title"] == "Materials Science & Engineering, BS"},
                         {"Biomaterials Area", "All Other Areas"})

    def test_options(self):
        econ = self.one("Economics, BALAS")
        t, = r.term_options(1, 1, program_id=econ["program_ids"][0], exact_hours=True)
        self.assertEqual(t["hours"], "16")
        self.assertEqual(t["items"][1]["kind"], "or_marker")
        self.assertEqual(t["items"][1]["codes"], ["ECON 102", "ECON 103"])
        bad = self.one("Actuarial Science, BSLAS")
        self.assertFalse(list(r.term_options(3, 1, program_id=bad["program_ids"][0])))
        with self.assertRaises(ValueError):
            list(r.term_options(True, 1))

    def test_index_input(self):
        url = p.HOST + "example/example-bs/"
        lines = ["Example, BS" + p.INDEX_TITLE + " (" + url + ")", "metadata",
                 "CHLH 101 - leading snippet | 3 ...", "## Degree Requirements",
                 "MATH 221 | Example | 4", "## Sample Sequence", "### First Year", "#### First Semester",
                 "CS 400-level course | 3", "MATH 221 or MATH 220 | 4", "Semester Hours | 7",
                 "### Total Hours", "Total hours for all requirements: 7"]
        source = p.extract("\n".join(lines), url)
        s = seq.parse(source["fields"])
        self.assertEqual(s["rules"][0]["codes"], ["MATH 221"])
        self.assertEqual(len(s["rules"]), 1)
        self.assertNotIn("Example", str(source["fields"]))
        term = s["plans"][0]["terms"][0]
        self.assertEqual(term["items"][0]["codes"], [])
        self.assertEqual(term["balance"], "exact")
        with self.assertRaises(ValueError):
            p.extract("\n".join(lines).replace(p.EDITION, "2025-2026"), url)

    def test_loads(self):
        self.assertEqual(p.quantity("3 or 5"), "3|5")
        self.assertEqual(p.quantity("3–4"), "3-4")
        self.assertEqual(seq.reconcile([{"hours": "1"}, {"hours": "3-4"}], "4"), "ranges_overlap")
        self.assertEqual(seq.reconcile([{"hours": None}], "0"), "unknown")
        self.assertEqual(seq.reconcile([{"hours": "4"}], "0"), "disjoint")
        self.assertEqual(seq.reconcile([{"hours": "0"}], "0"), "exact")
        self.assertEqual(p.labels("ECON 300-400 level")[0], [])

    def test_no_merging_distinct_tables(self):
        f = [[1, "sample"], [2, "year", 1], [3, "semester", 1],
             [4, "row", ["MATH 220"], "one", "4", []], [5, "total", "4"]]
        g = [[1, "sample"], [2, "year", 4], [3, "semester", 2],
             [4, "row", ["ECON 303"], "one", "3", []], [5, "total", "3"]]
        u = next(iter(proof.directories()))
        sources = [{"title": "test", "url": u, "fields": hit} for hit in (f, g)]
        single, = proof.chosen(sources)
        self.assertEqual(single["fields"], f)
        self.assertEqual(seq.parse(single["fields"])["plans"][0]["years_with_codes"], [1])
