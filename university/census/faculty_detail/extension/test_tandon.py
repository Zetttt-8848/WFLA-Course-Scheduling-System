from unittest import TestCase

from ..common import digest
from . import tandon as m


class TandonTest(TestCase):
    def test_visible_panels(self):
        rows = list(m.census_rows())
        self.assertEqual(len(rows), 30)
        self.assertEqual(len(list(m.progress_rows())), 5)
        self.assertEqual([v["headcount"] for v in rows if v["term"] == "Fall 2024"], [248, 187, 221, 124, 133, 413])
        self.assertEqual(sum(v["truncated"] for v in rows), 5)
        self.assertTrue(all(v["standing"] is v["demand"] is None for v in rows))

    def test_coordinate_and_scope_checks(self):
        for change in ("series", "years", "scope"):
            data = m.read(m.FILE)
            facts = data["facts"]
            if change == "series":
                facts["headcount"][m.PROGRAMS[3]].reverse()
            elif change == "years":
                facts["years"][-1] = 2026
            else:
                facts["all_tandon_students"] = 1326
            data["sources"]["dashboard"]["selected_sha256"] = digest(facts)
            with self.assertRaises(ValueError):
                m.validate(data)
