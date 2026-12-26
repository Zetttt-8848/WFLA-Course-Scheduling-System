from unittest import TestCase

from . import brown_roles as m
from ..common import digest


class Roles(TestCase):
    def test_totals(self):
        rows = list(m.notices())
        self.assertEqual(len(rows), 33+36+9)
        self.assertEqual(sum(len(r["course_links"]) for r in rows), 35+39+9)
        self.assertEqual(m.coverage(), {"uta+hta+joint": 9, "uta+hta": 26, "hta": 4, "unknown": 3})
        self.assertEqual(len(list(m.progress_rows())), 3)
        self.assertTrue(all(r["staff_count"] is None for r in rows))

    def test_shared_label_is_not_two_notices(self):
        table = {r["course"]: r for r in m.by_crn()}
        self.assertEqual(table["CSCI0320"]["hiring_labels"]["hta"], "cs0320/1340")
        self.assertEqual(table["CSCI1340"]["hiring_labels"]["hta"], "cs0320/1340")
        self.assertNotEqual(table["CSCI0320"]["hiring_labels"]["uta"],
                            table["CSCI1340"]["hiring_labels"]["uta"])
        self.assertEqual(table["CSCI0111-E"]["crn"], "16127")
        self.assertTrue(all(x is None for x in table["CSCI0111-E"]["hiring_labels"].values()))
        self.assertTrue(all(table["CSCI0111"]["hiring_labels"].values()))
        self.assertEqual(table["CSCI1952-A"]["hiring_labels"]["uta"], "cs1952A")
        self.assertTrue(all(r["available_hours"] is None for r in table.values()))

    def test_term_level_and_key_guards(self):
        for invalid in ("cs011", "cs0111/2911", "cs1952-A", "CSCI0111", "cs3010"):
            with self.assertRaises(ValueError):
                m.unpack(invalid)
        for field, val in [("term", "2027-spring"), ("notice_count", 39)]:
            d = m.read(m.FILE)
            d["facts"]["uta"][field] = val
            d["sources"]["uta"]["selected_sha256"] = digest(d["facts"]["uta"])
            with self.assertRaises(ValueError):
                m.validate(d)
