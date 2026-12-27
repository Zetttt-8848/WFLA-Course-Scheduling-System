"""Scope, margins and missing rights must remain distinct."""

from copy import deepcopy
import json
import unittest

from .registry import build
from .room_scope import FILE, markdown, reconcile


class RoomScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory = build()
        cls.controls = json.loads(FILE.read_text("utf8"))

    def test_one_source_per_campus_without_room_authority(self):
        report = reconcile(self.inventory, self.controls)
        self.assertEqual(report["campuses"], 41)
        self.assertEqual(report["room_records"], report["records_with_capacity"] + report["unknown_capacity_records"])
        self.assertEqual(report["unknown_capacity_records"], 18)
        self.assertEqual({x["school_id"] for x in report["rows"]}, set(self.controls))
        self.assertEqual(len({x["source"] for x in report["rows"]}), 41)
        self.assertEqual(FILE.with_name("ROOM_SCOPE.md").read_text("utf8"), markdown(report))
        for row in report["rows"]:
            self.assertIsNone(row["verified_room_windows"])
            self.assertIsNone(row["term_specific_authorization"])
            self.assertEqual(row["status"], "reference_only")

    def test_rejects_bad_links_and_fabricated_grants(self):
        for changes in ({"term_specific_authorization": True}, {"unit": ""},
                        {"source": self.controls["ucsd.edu"]["source"]}):
            copy = deepcopy(self.controls)
            copy["wisc.edu"].update(changes)
            with self.assertRaises(ValueError):
                reconcile(self.inventory, copy)

    def test_rejects_capacity_mismatch(self):
        inventory = deepcopy(self.inventory)
        inventory["schools"][0]["with_capacity"] += 1
        with self.assertRaises(ValueError):
            reconcile(inventory, self.controls)


if __name__ == "__main__":
    unittest.main()
