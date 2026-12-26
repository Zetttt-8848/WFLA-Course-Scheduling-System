from unittest import TestCase

from ..common import digest
from . import virginia_arts as m


class TestVirginiaArts(TestCase):
    def test_years_and_populations(self):
        rows = {r["term"]: r["coverage"] for r in m.progress_rows()}
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows["Fall 2026"]["arts_undergraduate"], 10835)
        self.assertNotIn("arts_degree_minimum", rows["Fall 2026"])
        self.assertEqual(rows["Fall 2026 entry"]["arts_degree_minimum"], 108)
        self.assertEqual(rows["Transfer guide 2026-12-18"]["full_time_minimum"], 12)
        self.assertEqual(rows["Registration guidance 2024-06-01"]["open_cap"], 18)

    def test_wrong_scope_or_changed_rule(self):
        for k, col, value in [("transfer", "standard", 12), ("registration", "pre_open_cap", 18),
                              ("enrollment", "arts_undergraduate", 12081),
                              ("advising", "term", "Fall 2026")]:
            data = m.read(m.FILE)
            data["facts"][k][col] = value
            data["sources"][k]["selected_sha256"] = digest(data["facts"][k])
            with self.assertRaises(ValueError):
                m.validate(data)
