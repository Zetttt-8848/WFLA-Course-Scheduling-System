"""Offline integrity and scope checks for native curricula."""
import unittest

from ..model import read_rows
from .native import CAL, DAR, SD, FIRST, DAR_NEURO, reconcile
from .records import RELEASE, candidates, read_pages, verify


def by_id(school):
    rows = read_rows(RELEASE / school / "links.jsonl")
    return {p["code"] or p["name"]: row for p, row in zip(candidates(school), rows)}


class NativeTests(unittest.TestCase):
    def test_release(self):
        self.assertEqual(verify(CAL, RELEASE / CAL)["tables"], 33)
        self.assertEqual(verify(DAR, RELEASE / DAR)["linked_to_observed_page"], 53)
        self.assertEqual(verify(SD, RELEASE / SD)["linked_to_observed_page"], 164)

    def test_caltech_shared_first_year_and_tracks(self):
        rows = read_pages(RELEASE / CAL)
        self.assertEqual(len(next(p for p in rows if p["url"] == FIRST)["grids"]), 2)
        links = by_id(CAL)
        self.assertNotIn(FIRST, links["APh"]["evidence"])
        self.assertFalse(links["ISP"]["new_units"])
        self.assertEqual(links["CS"]["new_units"][0]["basis"], "eas")
        tab = next(p for p in rows if p["url"] in links["GPS"]["evidence"])["grids"]
        self.assertEqual(len(tab), 5)
        self.assertIn("Geology Track", [t["heading"] for t in tab])

    def test_reconcile_no_numeric_substitution(self):
        entries = [[2, ["CS 1"], [], ["9", None, "or 9"]],
                   [3, [], ["total"], ["9", "0", "9"]]]
        self.assertEqual(reconcile(entries), ["equal", "unavailable", "unavailable"])

    def test_discrepancy_not_corrected(self):
        source = by_id(CAL)["CS"]["evidence"][0]
        cs = next(p for p in read_pages(RELEASE / CAL) if p["url"] == source)
        self.assertEqual(cs["grids"][0]["stages"][0]["checks"], ["difference", "equal", "difference"])

    def test_dartmouth_context_limits(self):
        cards = by_id(DAR)
        self.assertEqual(cards["French"]["scope"], "department_review")
        self.assertEqual(cards["French Studies"]["scope"], "department")
        self.assertIn(DAR_NEURO, cards["Neuroscience"]["evidence"])
        self.assertEqual(cards["Biophysical Chemistry"]["evidence"], cards["Chemistry"]["evidence"])

    def test_ucsd_context(self):
        cards = by_id(SD)
        self.assertEqual(cards["College Special Individual Majors BA"]["scope"], "unmatched")
        self.assertEqual(cards["Computer Science BS"]["scope"], "curriculum_context")
        self.assertFalse(any(p.get("edition") for p in read_pages(RELEASE / SD)))
