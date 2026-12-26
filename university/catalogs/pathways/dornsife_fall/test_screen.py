from unittest import TestCase

from . import records as r, screen as s


class Fall(TestCase):
    def test_replay(self):
        stats = r.verify(deep=True)
        self.assertEqual(next(r.progress_rows())["coverage"], stats)
        entry = stats["entry"]
        self.assertEqual([entry[k] for k in ("columns", "programs", "rows", "rows_checked")], [109, 92, 457, 232])
        self.assertEqual(entry["gap0"]["weekly_witness"], 99)
        self.assertEqual(entry["gap15"]["weekly_witness"], 89)
        self.assertEqual(entry["gap15_sensitivity"]["weekly_witness"], 94)
        self.assertEqual(entry["gap0_no_outside_rows_witness"], 10)
        self.assertIsNone(stats["registration_verified"])

    def test_positions(self):
        rows = [x for x in r.terms() if not x["exclude_entry"]]
        bad = [x for x in rows if x["gap0"]["status"] == "no_weekly_combination"]
        self.assertEqual(len(bad), 1)
        self.assertEqual((bad[0]["ref"], bad[0]["page"], bad[0]["gap0"]["conflict"]), (125, 2, [2, 3]))
        self.assertEqual({x["ref"] for x in rows if x["gap0"]["missing"]}, {11, 32})
        changes = {x["ref"] for x in rows if x["gap15"]["status"] != x["gap15"]["sensitivity"]}
        self.assertEqual(changes, {41, 54, 56, 58, 60})

    def test_hour_difference(self):
        index, groups = s.load_index()
        a, = groups["IRAN 120"]
        b, = groups["MDES 201"]
        self.assertEqual((a["section"], b["section"]), ("41502", "41550"))
        self.assertEqual((s.fall.mask(a) & s.fall.mask(b)).bit_count(), 100)
        info, _ = s.candidate_set(index, groups, "IRAN 120", None, 0)
        self.assertEqual(info["credit"], "chart_unstated")
        with self.assertRaisesRegex(ValueError, "time conflict"):
            s.verify_selection({2: ("IRAN 120", ["41502"]), 3: ("MDES 201", ["41550"])}, groups, index,
                               {2: {"labels": ["IRAN 120"]}, 3: {"labels": ["MDES 201"]}}, 0)

    def test_scope(self):
        self.assertEqual(s.allowed({"labels": ["BISC 315L", "BISC 404L"],
                                    "by_option": {"BISC 315L": "Fall", "BISC 404L": "Spring"}}), ["BISC 315L"])
        self.assertTrue(s.exclusion({"kind": "partial_options"}))
        self.assertTrue(s.exclusion({"kind": "course", "special_session": "Maymester"}))
        self.assertEqual(s.diagnose({})[0], "no_closed_label_rows")
        self.assertEqual(s.diagnose({1: []})[0], "unresolved_rows")

    def test_three_row_conflict(self):
        # All pairs have a time assignment, three one-of-two rows cannot fit.
        by_row = {n: [s.fall.Candidate(f"X{n}", (f"{n}-{x}",), x) for x in (1, 2)] for n in (10, 20, 30)}
        self.assertEqual(s.diagnose(by_row), ("no_weekly_combination", None, [10, 20, 30]))
        by_row[40] = [s.fall.Candidate("Z", ("z",), 4)]
        self.assertEqual(s.diagnose(by_row), ("no_weekly_combination", None, [10, 20, 30]))
