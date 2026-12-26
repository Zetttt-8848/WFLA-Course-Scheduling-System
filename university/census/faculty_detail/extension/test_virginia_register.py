from unittest import TestCase

from . import virginia_register as m


class VirginiaRegisterTest(TestCase):
    def test_version_scope_and_season(self):
        d = m.read(m.FILE)
        self.assertEqual(d, m.collect())
        self.assertEqual(len(list(m.progress_rows())), 2)
        rows = m.validate(d)
        self.assertEqual([(r["items"], r["with_code"], r["any_code_seen"], r["distinct_matched_classes"])
                          for r in rows], [(83, 67, 58, 199), (88, 60, 59, 189)])

    def test_preserve_ambiguous_routes(self):
        rows = list(m.items("2026_fall"))
        self.assertEqual(len(rows), 475)
        self.assertEqual(sum(r["season_status"] == "unknown" for r in rows), 205)
        self.assertTrue(all(r["transfer_specific"] is True for r in rows if r["route"] == "transfer"))
        self.assertTrue(all(r["year"] is None and r["season"] is None
                            for r in rows if r["basis"] == "ordinal_only"))
        self.assertTrue(all(r["enrollment_cell"] is r["actual_requests"] is r["applicable_to_register_term"]
                            is r["admissible_component_links"] is None for r in rows))

    def test_chemical_lecture_and_labs(self):
        from university.catalogs.pathways.uva_register import records as reg

        found = [r for r in m.items("2026_fall") if "CHE 4491" in r["course_to_class_ids"]]
        self.assertTrue(found)
        ids = {n for r in found for n in r["course_to_class_ids"]["CHE 4491"]}
        sections = [r for r in reg.sections("2026_fall") if r["class_id"] in ids]
        self.assertEqual(len(sections), 4)
        self.assertEqual({r["course"] for r in sections}, {"CHE 4491"})
        self.assertEqual({(r["component"], r["units"]) for r in sections}, {("Lecture", 0), ("Laboratory", 3)})

    def test_no_historic_population_recast(self):
        d = m.read(m.FILE)
        d["coverage"]["2026_fall"]["same_term_population"] = 1
        with self.assertRaises(ValueError):
            m.validate(d)
        with self.assertRaises(ValueError):
            list(m.items("2024_fall"))
