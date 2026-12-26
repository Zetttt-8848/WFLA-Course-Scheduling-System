from unittest import TestCase

from ..common import digest
from . import berkeley_econ_current as e


class EconCurrent(TestCase):
    def test_coverage(self):
        rows = e.class_rows()
        self.assertEqual(len({r["ccn"] for r in rows}), 200)
        self.assertEqual(sum(bool(r["independent_check"]) for r in rows), 3)
        self.assertEqual(sum(r["displayed"]["enrolled"] for r in rows if r["component"] == "LEC"), 5431)
        self.assertEqual(sum(r["displayed"]["enrolled"] for r in rows if r["component"] == "DIS"), 4507)
        self.assertEqual(sum(r["earlier_limit"] is not None for r in rows), 38)
        self.assertTrue(all(r["availability"] is None and r["official_effective_at"] is None for r in rows))
        self.assertEqual(len(list(e.progress_rows())), 1)

    def test_inconsistent_margins(self):
        rows = {r["ccn"]: r for r in e.class_rows()}
        self.assertEqual([rows["21852"]["earlier_limit"], rows["21852"]["displayed"]["limit"]], [480, 510])
        self.assertEqual(rows["21860"]["room_ceiling_p61"], 30)
        self.assertEqual(rows["21860"]["displayed"]["open"], -1)
        self.assertEqual(rows["21860"]["meetings"][0]["last"], "2026-12-11")
        self.assertEqual(rows["21900"]["nominal_room_above_limit"], -3)
        self.assertEqual(rows["26442"]["nominal_room_above_limit"], -3)
        self.assertEqual(rows["21902"]["displayed"]["open"], -3)
        self.assertIsNone(rows["21902"]["room_ceiling_p61"])

    def test_reject_changed_projection(self):
        for field in ("limit", "enrolled", "waitlisted"):
            d = e.read(e.FILE)
            group = d["facts"]["21898"]["associated"]
            group[0][field] += 1
            d["sources"]["21898"]["associated"]["selected_sha256"] = digest(group)
            with self.assertRaises(ValueError):
                e.validate(d)

    def test_child_conflict(self):
        checks = e.read(e.CHECKS)
        checks["facts"]["21860"]["meetings"][0]["first"] = "2026-09-01"
        checks["sources"]["21860"]["selected_sha256"] = digest(checks["facts"]["21860"])
        with self.assertRaises(ValueError):
            e.validate(e.read(e.FILE), checks)
