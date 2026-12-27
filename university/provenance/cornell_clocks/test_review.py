"""Audit term separation, archival assumptions, exposure and publication boundaries."""

from unittest import TestCase

from .fetch import _facts
from .patterns import ARCHIVED, CATALOG, NOON_ALTERNATIVE, classify, distribution, protected, screen
from .report import markdown
from .review import HERE, NONE, build, check_sources, check_term, load, progress_rows, read, replay
from .roster import profile, summary


class ClockTests(TestCase):
    def test_grid_comparison(self):
        _, old = profile()
        self.assertEqual((len(ARCHIVED), len(CATALOG), len(NOON_ALTERNATIVE)), (29, 166, 7))
        self.assertEqual(CATALOG - old, {(day, "19:30", end) for day in "MW" for end in ("22:00", "22:30")})
        self.assertEqual(sum(protected(*p) for p in CATALOG), 5)
        self.assertEqual(ARCHIVED["19:30", "21:55"], "MW")
        self.assertEqual(ARCHIVED["10:10", "11:25"], "TR")
        self.assertEqual(classify("TR", "11:40", "12:55")["catalog"], "ambiguous_noon")
        self.assertEqual(classify("MW", "11:40", "12:55")["archive"], "weekday_not_listed")
        self.assertEqual(classify("TR", "11:40", "12:55")["archive"], "compatible_days")

    def test_bounds_and_approvals(self):
        self.assertFalse(protected("MW", "15:35", "16:25"))
        self.assertFalse(protected("MW", "19:30", "20:20"))
        self.assertTrue(protected("R", "14:00", "16:30"))
        self.assertTrue(protected("F", "19:30", "20:20"))
        self.assertFalse(protected("S", "11:15", "12:05"))
        self.assertTrue(protected("U", "08:00", "08:50"))
        x = screen("2019-fall", "T", "19:30", "21:55", term_approval="2026-fall")
        self.assertIn("reserved_exam_evening", x["review"])
        self.assertFalse(x["same_term_document"])
        self.assertIsNone(x["authorized"])
        self.assertIn("free_time", screen("2026-fall", "M", "14:00", "16:30")["review"])
        with self.assertRaises(ValueError):
            classify("TM", "10:10", "11:00")
        with self.assertRaises(ValueError):
            classify("TR", "23:40", "12:55")
        with self.assertRaises(ValueError):
            screen("2020-fall", "TR", "10:10", "11:00")

    def test_windows(self):
        self.assertEqual(distribution("11:40", "2018"), 2)
        self.assertIsNone(distribution("12:00", "2018"))
        self.assertEqual(distribution("12:00", "2023"), 3)
        self.assertEqual(distribution("13:59", "2023"), 3)
        self.assertEqual(distribution("14:00", "2023"), 4)
        self.assertIsNone(distribution("19:30", "2023"))
        x = build()["short_session_overlap_days"]
        self.assertEqual(x["2019-fall"], {"session_window": 0, "modal_meeting_span": 0})
        self.assertEqual(x["2026-fall"], {"session_window": 9, "modal_meeting_span": 0})

    def test_missing_and_duplicate(self):
        a = ("UG", "MAIN", "ITH", "8", "LEC", "P", "1", "2019-08-29", "2019-12-10", 1,
             "MW", "10:10", "11:25", "2019-08-29", "2019-12-10")
        b = (*a[:9], 2, None, None, None, None, None)
        x = summary([a, a, b, ("GR", *a[1:])], "2019-fall")
        self.assertEqual((x["sections"], x["records"], x["repeated"], x["partial_clocks"]), (1, 2, 1, 1))
        with self.assertRaisesRegex(ValueError, "Divergent"):
            summary([a, (*a[:10], "TR", *a[11:])], "2019-fall")

    def test_roster_replay_and_frozen_totals(self):
        d = replay()["observations"]
        a, b = d["2019-fall"], d["2026-fall"]
        self.assertEqual((a["all_rows"], a["records"], a["sections"], a["fixed"]), (13209, 7696, 7569, 4878))
        self.assertEqual((b["all_rows"], b["records"], b["sections"], b["fixed"]), (10773, 6695, 6207, 5413))
        self.assertEqual(a["durations"]["145"], 109)
        self.assertEqual(b["durations"]["145"], 0)
        self.assertEqual(a["sessions"]["7W2"]["modal_meeting_span"][0], "2019-10-21")
        self.assertEqual(a["sessions"]["7W2"]["session_window"][0], "2019-10-23")
        self.assertEqual((a["pattern_review"]["compatible_days"], b["pattern_review"]["listed"]), (4272, 4305))
        self.assertEqual((b["flags"]["noon"], b["flags"]["listed_and_protected"]), (327, 169))
        self.assertEqual(d["historical_sample"], dict(aem3249=4, aem4532=4, math2310=1, cs3110=1, info3950=1))

    def test_drift(self):
        d = build()["observations"]["2019-fall"]
        d["no_fixed_clock"] += 1
        with self.assertRaises(ValueError):
            check_term(d)
        m = read(HERE / "manifest.json")
        del m["AEM"]
        with self.assertRaises(ValueError):
            check_sources(m)

    def test_source_whitelist(self):
        m = dict(classMtgNbr=1, timeStart="10:10AM", timeEnd="11:00AM", startDt="08/29/2019",
                 endDt="12/10/2019", pattern="TR", instructors=["REDACT"], facilityDescr="REDACT")
        section = dict(ssrComponent="LEC", classNbr=99, campus="MAIN", location="ITH",
                       startDt=m["startDt"], endDt=m["endDt"], instructionMode="P",
                       meetings=[m], notes="REDACT")
        group = dict(sessionCode="1", sessionBeginDt=m["startDt"], sessionEndDt=m["endDt"],
                     classSections=[section])
        course = dict(subject="ABC", catalogNbr="1010", acadCareer="UG", crseId=9,
                      crseOfferNbr=1, enrollGroups=[group], description="REDACT")
        self.assertNotIn("REDACT", str(_facts([course])))

    def test_reference_only(self):
        x = build()
        self.assertFalse(x["holdout_eligible"])
        text = markdown(x)
        self.assertEqual(text, (HERE / "README.md").read_text("utf8"))
        for ref in load()["sources"].values():
            self.assertIn(ref["url"], text)
        rows = list(progress_rows())
        self.assertEqual(len(rows), 2)
        for item in [x, *rows]:
            self.assertEqual(item["status"], "reference_only")
            self.assertEqual(item["evidence_type"], "real_partial")
            for k in NONE:
                self.assertIsNone(item[k])
