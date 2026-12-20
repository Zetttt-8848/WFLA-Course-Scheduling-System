import unittest

from . import evidence_index as prev, evidence_union as union, usc_levels


class EvidenceUnionTests(unittest.TestCase):
    def setUp(self):
        self.data = union.load()
        self.schools = {s["school_id"]: s for s in self.data["schools"]}

    def item(self, dataset):
        rows = union.select(self.data, dataset=dataset)
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_rebuild_and_frozen_base(self):
        self.assertEqual(self.data, union.build())
        old = prev.load()
        groups = {r["dataset"]: r for r in prev.select(old)}
        self.assertEqual(len(groups), 62)
        self.assertEqual(len(union.select(self.data)), 92)
        for row in prev.select(self.data):
            if row["dataset"] in groups:
                expected = groups.pop(row["dataset"])
                self.assertEqual({k: row[k] for k in expected}, expected)
        self.assertFalse(groups)
        self.assertEqual(self.data["simulations"], old["simulations"])
        with self.assertRaises(ValueError):
            union.load("../missing")
        with self.assertRaises(ValueError):
            union.build("unknown")

    def test_summary(self):
        report = union.summary(self.data)
        self.assertEqual(report["coverage_roles"],
                         dict(anchor=41, earlier=4, supplement=5, example=41, context=1))
        self.assertEqual(report["schools_beyond_examples"], 41)
        self.assertEqual(report["anchors_with_time"], 40)
        self.assertEqual(report["anchors_with_ug_time"], 31)
        self.assertEqual(report["schools_with_overlapping_keys"], 6)
        self.assertEqual(sum(r["sample_intervals"] for r in self.schools.values()), 104)
        self.assertEqual(len(list(union.progress_rows())), 41)
        for school in self.schools.values():
            anchor, = union.select(self.data, school=school["school_id"], role="anchor")
            self.assertEqual(anchor["dataset"], school["anchor_dataset"])
            self.assertEqual(anchor["id_count"], school["anchor_ids"])
            self.assertIsNone(school["actual_seat_availability"])
            self.assertIsNone(school["official_all_ug_section_count"])
            self.assertTrue(all(r["add_to_anchor"] is False for r in school["datasets"]))
            if school["anchor_ids"] is not None:
                self.assertLessEqual(school["anchor_ids"], school["historical_ids"])
                self.assertLessEqual(school["historical_ids_with_clock"], school["historical_ids"])
            else:
                self.assertIsNone(school["historical_ids"])

    def test_identifier_intersections(self):
        for slug, n in (("legacy-cornell", 509), ("legacy-illinois", 808), ("legacy-nyu", 88),
                        ("rice-cmor", 40), ("rice-econ", 47), ("rice-comp", 81),
                        ("usc-four-courses", 36)):
            row = self.item(slug)
            self.assertEqual((row["common_with_anchor"], row["outside_anchor"]), (n, 0))
        earlier = self.item("michigan-apr")
        self.assertEqual((earlier["common_with_anchor"], earlier["outside_anchor"]), (74, 1))
        self.assertEqual(self.schools["umich.edu"]["historical_ids"], 76)
        self.assertEqual(self.schools["umich.edu"]["anchor_ids"], 75)
        self.assertEqual(self.item("northwestern-six")["id_count"], 3808)
        self.assertIsNone(self.item("dept-stat")["common_with_anchor"])
        self.assertEqual(self.item("berkeley-eecs")["ids_with_clock"], 724)
        self.assertEqual(self.item("berkeley-eecs")["timed"], 732)
        self.assertEqual(self.item("yale-college")["ids_with_clock"], 704)
        self.assertEqual(self.item("utexas-teaching")["id_count"], 4)
        self.assertEqual(self.item("utexas-teaching")["timed"], 8)

    def test_cross_package_facts_and_non_join(self):
        self.assertEqual((self.item("wharton-ug")["dated"], self.item("wharton-ug")["timed"]), (49, 49))
        self.assertEqual((self.item("chicago-cs")["ug_timed"], self.item("duke-cs")["ug_timed"]), (31, 30))
        self.assertEqual(self.item("vanderbilt-visits")["timed"], 0)
        self.assertEqual(self.item("bu-cs")["dated"], 5)
        self.assertEqual(self.item("harvard-teaching")["dated"], 22)
        self.assertEqual(len(union.select(self.data, release="P29")), 7)
        self.assertFalse(union.select(self.data, school="ucsd.edu", required=["timed", "class_limit"]))
        self.assertEqual([r["dataset"] for r in union.select(self.data, required=["joint_clock_room_limit"])],
                         ["berkeley-eecs"])
        self.assertFalse(union.select(self.data, role="context", required=["timed"]))
        with self.assertRaises(ValueError):
            union.select(self.data, role="aggregate")
        with self.assertRaises(ValueError):
            union.select(self.data, required=["admitted"])

    def test_table_structure(self):
        rows = union.select(self.data, school="rice.edu")
        book = union._tables(self.data, rows)
        self.assertIn("条件筛选", book)
        self.assertEqual(len(book["本校资料"]), 2)
        self.assertIn("anchor_dataset", book["本校资料"][0])
        self.assertIn("common_with_anchor", book["条件筛选"][0])
        self.assertEqual(len(book["局部仿真"]), 2)
        self.assertTrue(all(len(r) == len(book["条件筛选"][0]) for r in book["条件筛选"]))

    def test_usc_label_bands(self):
        self.assertTrue(usc_levels.undergraduate_band("CSCI 104L"))
        self.assertTrue(usc_levels.undergraduate_band("EE 400x"))
        self.assertFalse(usc_levels.undergraduate_band("MATH 002"))
        self.assertEqual(usc_levels.band("X 800"), "unclassified")
        self.assertEqual(usc_levels.band("MATH 25"), "unclassified")
        self.assertEqual(usc_levels.program_band([]), "no_listed_codes")
        self.assertEqual(usc_levels.program_band(["A 402", "A 502"]), "includes_undergraduate_band")
        self.assertEqual(usc_levels.program_band(["A 702", "A 502"]), "graduate_band_only")
        self.assertEqual(usc_levels.program_band(["A 502", "A 802"]), "other_or_unclassified")
        self.assertEqual(self.item("usc-engineering")["ug_timed"], 819)


if __name__ == "__main__":
    unittest.main()
