"""Guard against double counting seat labels and silently reconciling different sources."""

from unittest import TestCase

from .fetch import page_fields
from .report import markdown
from .review import HERE, NONE, audit, build, load, progress_rows, sections


class GuideTests(TestCase):
    def test_boundaries(self):
        x = build()
        e = x["editions"]
        self.assertEqual([r["unique_crns"] for r in e], [50, 56, 58])
        self.assertEqual((x["common_crns"], x["distinct_crns"]), (49, 59))
        self.assertEqual([r["printed_labels"] for r in e], [42, 42, 43])
        self.assertEqual([r["label_sum"] for r in e], [781, 781, 791])
        self.assertEqual([r["multiple_section_rows"] for r in e], [0, 5, 6])
        self.assertEqual(e[1]["dropped"], ["92258"])
        self.assertEqual(e[2]["added"], ["94869", "94943"])

    def test_linked_components(self):
        x = build()
        self.assertEqual(x["mechanism_counts"], dict(manual=1, system=4, unspecified=5))
        for e in x["editions"]:
            self.assertEqual(e["paired_label_sum"], 244)
            self.assertEqual(e["paired_labels"], 10)
        self.assertEqual(x["math"]["course_pairs"], 3)
        self.assertEqual(x["math"]["labels_sum"], 72)
        self.assertEqual((x["math"]["additional_roles"], x["math"]["prior_unresolved"]), (6, 12))

    def test_unresolved_disagreement(self):
        x = build()
        records = x["math"]["records"]
        self.assertTrue(all(r["same_room"] and r["same_start"] for r in records))
        self.assertEqual([(r["ref"], r["guide_days"], r["department_days"]) for r in records
                          if not r["same_days"]], [("89456", "MW", "MWF")])
        self.assertIsNone(x["claims"]["specifics"]["ml"]["number_in_title"])
        self.assertIn("PHYS 2211 HP1", x["claims"]["pairs"][-1]["note"])

    def test_page_break_and_component_tampering(self):
        c, d = load()
        rows = d["editions"][1]["observations"]
        _, groups, _ = sections(rows, c, 1)
        self.assertEqual(groups[30], {"ids": ["94034"], "seats": 25, "linked": False})
        self.assertNotIn(31, groups)
        rows[31 - 6][1] = ["99999"]
        with self.assertRaisesRegex(ValueError, "page break"):
            sections(rows, c, 1)
        c, d = load()
        c["pairs"][0]["guide_seats"] *= 2
        with self.assertRaisesRegex(ValueError, "companion"):
            audit(c, d)

    def test_reader_keeps_only_numerical_facts(self):
        raw = "Demo section\nPlease note: You MUST register for both\n25 HP seats\n99998\n99999\n"
        self.assertEqual(page_fields(8, raw), [8, ["99998", "99999"], 25, True])
        with self.assertRaisesRegex(ValueError, "layout"):
            page_fields(8, raw + "14 HP seats")
        c, d = load()
        rows = d["editions"][2]["observations"]
        rows[0][1] = rows[1][1][:]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            sections(rows, c, 2)

    def test_public_limits(self):
        x = build()
        (row,) = progress_rows()
        self.assertEqual(markdown(x), (HERE / "README.md").read_text("utf8"))
        for key in NONE:
            self.assertIsNone(x[key])
            self.assertIsNone(row[key])
        self.assertFalse(x["holdout_eligible"])
        for field in ("verified_eligibility", "verified_seat_capacity", "verified_term_demand"):
            self.assertIsNone(x[field])
        for f in ("claims.json", "labels.json", "README.md"):
            self.assertNotIn("@", (HERE / f).read_text("utf8"))
