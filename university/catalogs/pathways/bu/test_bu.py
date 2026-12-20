from unittest import TestCase

from ..records import BU, RELEASE, read_pages, verify


class BostonUniversity(TestCase):
    def test_native_crosswalk(self):
        result = verify(BU, RELEASE / BU)
        self.assertEqual(result["pages_observed"], 194)
        self.assertEqual(result["linked_to_observed_page"], 202)
        self.assertEqual(result["linked_to_page_with_tokens"], 175)
        self.assertEqual(result["course_mentions"], 7543)

    def test_context_only(self):
        pages = read_pages(RELEASE / BU)
        self.assertEqual(sum(any(r[2] for r in p["observations"]) for p in pages), 170)
        self.assertTrue(all(p["edition"] is None and not p.get("grids") for p in pages))
        rows = [r for p in pages for r in p["observations"]]
        self.assertEqual(sum(bool(r[7]) for r in rows), 126)
        self.assertEqual(sum(bool(r[8]) for r in rows), 1107)
        self.assertEqual(sum("prereq" in r[3] for r in rows), 197)
