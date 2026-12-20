from unittest import TestCase

from .parse import AAD, codes
from .records import RELEASE, read_pages, verify


class BostonCatalogTest(TestCase):
    def test_snapshot(self):
        result = verify()
        self.assertEqual(result["linked_entries"], 55)
        self.assertEqual(result["pages"], 47)
        self.assertEqual(result["samples"], 6)
        self.assertEqual(result["all_years_with_code"], 4)

    def test_two_samples_one_program(self):
        page = next(p for p in read_pages(RELEASE) if p["key"] == AAD)
        a, b = page["samples"]
        self.assertLess(a["years"][-1]["heading"], b["heading"])
        self.assertNotEqual(a["title"], b["title"])
        self.assertTrue(all(term is None for plan in (a, b) for y in plan["years"] for term, *_ in y["items"]))

    def test_explicit_year_does_not_supply_a_course_number(self):
        page = next(p for p in read_pages(RELEASE) if p["key"] == "mcas/music")
        y = page["samples"][0]["years"][-1]
        self.assertEqual(y["label"], "Senior Year")
        self.assertFalse(any(row[1] for row in y["items"]))

    def test_shorthand(self):
        self.assertEqual(codes("CHEM1109–1110"), [["CHEM1109", "1110"]])
        self.assertEqual(codes("AADS/ENGL4538"), [["ENGL4538", None]])
        self.assertFalse(codes("MATH1100A 2026 2451"))
