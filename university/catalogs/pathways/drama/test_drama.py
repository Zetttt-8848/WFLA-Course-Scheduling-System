"""Offline tests, including validation of relative ordering and deliberately unassigned seasons."""
import shutil
import tempfile
import unittest
from pathlib import Path

from . import records, source


class DramaTest(unittest.TestCase):
    def test_release(self):
        totals = records.verify()
        self.assertEqual(list(totals["by_metric"].values()), [13, 7, 7, 7, 6])
        self.assertEqual((totals["slots"], totals["multi_named_groups"]), (278, 49))
        self.assertEqual(totals["without_unit_numeral"], 2)
        self.assertEqual(totals["with_approval_warning"], 6)
        self.assertEqual(len({p["facts"]["catalogue_pointer"] for p in records.programs()}), 13)

    def test_conditions(self):
        programs = {p["name"]: p for p in records.programs()}
        ba = programs[source.LABELS[source.BA]]
        for name in source.emphasis_names():
            p = programs[name]
            self.assertEqual(p["parent_id"], ba["program_id"])
            self.assertFalse(p["has_groups"])
            self.assertEqual(p["facts"]["earliest_emphasis_semester"], 2)
            self.assertEqual("audition" in p["facts"], "Musical Theatre" in name)
        visual = programs[source.LABELS[source.VPA]]["facts"]
        self.assertEqual(len(visual["partner_labels"]), 7)
        self.assertTrue(visual["current_usc_only"])
        self.assertEqual(visual["degree_units"], 128)

    def test_year_only_and_range(self):
        ba, = (p for p in records.load_paths() if p["slug"] == source.BA)
        self.assertEqual(records._years(ba), {1, 2, 3})
        for group in records.group_options(4, program_id=ba["program_id"]):
            self.assertIsNone(group["season"])
            self.assertEqual(group["named_slots"], [])
            self.assertEqual(group["items"][0]["range"], [300, 499])
            self.assertEqual(group["items"][0]["codes"], [])
        self.assertEqual(len(list(records.group_options(1))), 14)

    def test_alternating_years(self):
        observed = [g for y in range(1, 5) for g in records.group_options(y)
                    if any("alternate_years" in i["flags"] for i in g["items"])]
        self.assertEqual([(g["year"], g["group"]) for g in observed], [(3, 1), (4, 1)])
        for g in observed:
            item, = [i for i in g["items"] if "alternate_years" in i["flags"]]
            self.assertEqual(item["codes"], ["THTR 443", "THTR 491"])
            self.assertNotIn(item["slot"], g["named_slots"])

    def test_ambiguous_alternatives(self):
        self.assertEqual(source.slot("THTR 001 or THTR 002 (2 units)", 3)["kind"], "one_of")
        self.assertEqual(source.slot("THTR 003 or THTR 004 (6 units)", 2)["kind"], "or_credit_review")
        self.assertEqual(source.slot("THTR 001/002 (4 units)", 1)["kind"], "slash_review")
        self.assertEqual(source.slot("THTR 123aL", 2)["codes"], ["THTR 123aL"])
        self.assertIsNone(source.slot("THTR 123aL", 2)["units"])
        self.assertEqual(source.slot("THTR 233 (2 units) or Elective", 1)["kind"], "course_or_category")
        with self.assertRaises(ValueError):
            source.slot("THTR 123 + THTR 456 (3 units)", 1)
        with self.assertRaises(ValueError):
            source.slot("New unknown subject", 1)

    def test_no_optional_units_inferred(self):
        all_rows = [i for p in records.load_paths() for g in p["groups"] for i in g["items"]]
        self.assertEqual(sum("optional" in i["flags"] for i in all_rows), 2)
        self.assertEqual(sum(not i["units"] for i in all_rows), 2)
        self.assertEqual(sum(i["kind"] == "or_credit_review" for i in all_rows), 2)
        self.assertTrue(any(i["codes"] == ["THTR 225g"] and not i["units"] for i in all_rows))

    def test_changed_source_or_data(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data"
            shutil.copytree(records.RELEASE, path)
            groups = path / "groups.jsonl"
            groups.write_bytes(groups.read_bytes().replace(b"THTR 125", b"THTR 999", 1))
            with self.assertRaises(ValueError):
                records.verify(path)
            with self.assertRaises(ValueError):
                records.publish(path, path, "2026-12-26")


if __name__ == "__main__":
    unittest.main()
