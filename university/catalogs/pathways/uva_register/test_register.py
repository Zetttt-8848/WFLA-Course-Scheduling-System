from copy import deepcopy
import unittest

from . import records as r, source


class RegisterTest(unittest.TestCase):
    def test_release(self):
        summary = r.verify()
        self.assertEqual((332, 112), (summary["distinct_timed_labels"], summary["timed_labels_in_both"]))
        for item, total, timed, independent, other, blocks, single in (
                ("2026_fall", 966, 610, 339, 17, 688, 39), ("2027_spring", 1011, 650, 352, 9, 740, 65)):
            term = summary["terms"][item]
            self.assertEqual(total, term["class_rows_in_scope"])
            self.assertEqual(independent, term["independent_count_only"])
            self.assertEqual(other, term["untimed_other_count_only"])
            self.assertEqual(timed, term["timed_sections"])
            self.assertEqual(blocks, len(list(r.meetings(item))))
            self.assertEqual(single, sum(m["single_date"] for m in r.meetings(item)))

    def test_term_scoping(self):
        ids = [{row["class_id"] for row in r.sections(t)} for t in source.TERMS.values()]
        self.assertTrue(ids[0] & ids[1])
        self.assertEqual(1260, len({(x["term"], x["class_id"]) for x in r.sections()}))
        self.assertEqual(26, len(r.sources()))
        with self.assertRaises(ValueError):
            list(r.sections("2026_spring"))
        self.assertEqual(2, len(list(r.progress_rows())))

    def test_lecture_lab_inversion(self):
        parts = [x for x in r.sections("2026_fall") if x["course"] == "CHE 4491"]
        self.assertEqual([(0, 55), (3, 15), (3, 15), (3, 15)], [(x["units"], x["capacity"]) for x in parts])
        self.assertEqual(["Lecture", "Laboratory", "Laboratory", "Laboratory"], [x["component"] for x in parts])
        self.assertEqual(["T", "W", "R"], [x["meetings"][0]["days"] for x in parts[1:]])

    def test_extra_days_not_weekly(self):
        blocks = [m for m in r.meetings("2026_fall") if m["class_id"] == "17646"]
        self.assertEqual(["2026-08-25", "2026-10-08", "2026-11-19"], [b["first"] for b in blocks])
        self.assertEqual([False, True, True], [b["single_date"] for b in blocks])
        self.assertEqual(["MWF", "R", "R"], [b["days"] for b in blocks])
        self.assertEqual([50, 120, 120], [b["minutes"] for b in blocks])
        studio = [x for x in r.meetings("2027_spring") if x["course"] == "ENGR 1020" and x["single_date"]]
        self.assertEqual(19, len(studio))
        self.assertEqual({("2027-05-05", 240)}, {(m["first"], m["minutes"]) for m in studio})

    def test_caps_and_partial_units(self):
        rows = list(r.sections("2026_fall"))
        triple = next(x for x in rows if x["course"] == "CHE 4448")
        self.assertEqual((26, 36), (triple["capacity"], triple["combined_capacity"]))
        self.assertTrue(any(x["capacity"] == 0 for x in rows))
        self.assertTrue(any(x["units"] == 1.5 for x in rows))

    def test_published_field_allowlist(self):
        allowed = {"source", "course", "course_line", "class_id", "section", "line", "units", "meetings", "term",
                   "component", "capacity", "combined_capacity", "capacity_line", "school_id", "url"}
        for row in r.sections():
            self.assertEqual(set(row), allowed)
            self.assertNotEqual(row["component"], "Independent Study")
            for b in row["meetings"]:
                self.assertEqual(set(b), {"first", "last", "line", "date_line", "days", "start", "end", "minutes",
                                          "single_date"})
        for doc in r.sources():
            self.assertTrue(all(set(x) == {"course", "component", "count", "reason"} for x in doc["other_components"]))

    def test_reject_orphan_or_unsafe(self):
        fields = ["### Fall 2026 Chemical Engineering Class Schedule", "subject=CHE", "CHE 4474", "16916", "001",
                  "· Lecture (2 Units)", "capacity=55", "Aug 25 - Dec 8", "Mo|We · 9:00 AM - 9:50 AM"]
        page = {"url": source.URLS["1268-CHE"], "status": "undergrad_prefix", "checked_through": 1000,
                "rows": [[i, None, s] for i, s in enumerate(fields)]}
        entries, _ = source.parse("1268-CHE", page)
        self.assertEqual(entries[0]["meetings"][0]["minutes"], 50)
        for line, value in ((0, "### Spring 2027 Chemical Engineering Class Schedule"), (2, "CHE 5111"),
                            (4, "other"), (5, "· Independent Study (2 Units)"), (6, "18 / 55"), (7, "Sep 15"),
                            (8, "Mo · 8:00 AM - 7:30 AM")):
            altered = deepcopy(page)
            altered["rows"][line][-1] = value
            with self.assertRaises(ValueError):
                source.parse("1268-CHE", altered)


if __name__ == "__main__":
    unittest.main()
