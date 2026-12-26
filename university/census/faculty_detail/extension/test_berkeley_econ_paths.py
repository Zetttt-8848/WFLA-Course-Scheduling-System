import unittest

from . import berkeley_econ_paths as m


class Economics(unittest.TestCase):
    def test_paths(self):
        f = m.pathways()
        first = f["first_year"]
        transfer = f["transfer"]
        self.assertEqual(first["sample_terms"][2]["choose_one_each"], transfer["sample_terms"][0]["choose_one_each"])
        self.assertEqual(transfer["sample_terms"][1]["also_core"], "econometrics")
        self.assertEqual([v["upper_elective_slots"] for v in transfer["sample_terms"][-2:]], [3, 2])
        self.assertEqual(f["transfer_web"]["declared_on_transfer_if_applied_economics_from"], "Fall 2027")
        self.assertEqual(f["degree"]["starts"]["ECON 128"], "Spring 2027")
        self.assertNotIn("UGBA 103", sum(f["degree"]["outside_rows"], []))
        self.assertIn("STAT 131A", transfer["statistics_admission"])
        self.assertIn("STAT C131A", f["degree"]["degree_statistics_spellings"])

    def test_join(self):
        rows = m.course_rows()
        self.assertEqual(sum(r["role"] == "upper_elective" for r in rows), 18)
        self.assertEqual(sum(r["enrolled"] for r in rows if r["role"] == "introduction"), 930)
        self.assertTrue(all(r["actual_major_enrollment"] is None for r in rows))
        self.assertEqual(sum(len(r["linked_ccns"]) for r in rows), 173)
        self.assertEqual(len(list(m.progress_rows())), 1)

    def test_modified_rule(self):
        d = m.read(m.FILE)
        d["facts"]["first_year"]["admission_core_buckets_required"] = 1
        d["sources"]["first_year"]["selected_sha256"] = m.digest(d["facts"]["first_year"])
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        d["facts"]["degree"]["inside"].append("ECON C3")
        with self.assertRaises(ValueError):
            m.validate(d)
