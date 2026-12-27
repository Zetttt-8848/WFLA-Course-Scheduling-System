"""Offline fixtures for source parsing and room-minute checks."""

from datetime import date
from unittest import TestCase

from .public import DAYS, HERE, allocation, parse
from .report import markdown
from .review import (NONE, build, check_day, check_gap, compare, display, fixed_rows, inventory_index,
                     load, progress_rows, structural, timeline, union, validate)

WEEK = date(2026, 9, 14)
CODE = "041"
EMPTY = ('AV Rooms <input type="hidden" name="date" value="2026-09-14">'
         '<input name="view" value="week"><input id="scope-av" value="av" checked>'
         'Building has no AV Rooms. <a href="/building/041/schedule/?view=week&amp;date=2026-09-14'
         '&amp;scope=all">Show all spaces</a>')


def sample():
    header = ('<input type="hidden" name="date" value="2026-09-14">'
              'Days before today are shown as last refreshed.'
              '<caption>Example, 14 September to 20 September, AV Rooms, rooms 1-1 of 1</caption>'
              '<tr><th scope="row" class="schedule-room"><a href="/building/041/">202</a></th>')
    cells = []
    for i, day in enumerate(DAYS):
        label = ("Class 1 h 15 min, EMS 30 min, free 22 h 15 min" if i == 0
                 else "not loaded" if i == 1 else "free all day")
        total = "1 h 45 min" if i == 0 else ""
        cells.append(f'<td class="schedule-day-cell"><span class="visually-hidden">'
                     f'{day} {14+i} Sep: {label}</span>{total}</td>')
    return header + "".join(cells) + "</tr>"


class AtlantaWeekTests(TestCase):
    def test_source_types(self):
        self.assertEqual(allocation("Class 1 h 15 min, free 22 h 45 min"), [75, 0, 0, 0, 1365])
        self.assertEqual(allocation("free all day"), [0, 0, 0, 0, 1440])
        self.assertIsNone(allocation("not loaded"))
        for x in ("", "Class 24 h, Class 1 min", "Class 1 h", "Class 23 h 60 min", "Other 24 h"):
            with self.assertRaises(ValueError):
                allocation(x)

    def test_layout_changes(self):
        row = parse(sample(), WEEK, CODE)["202"]
        self.assertEqual(row[0], [75, 30, 0, 0, 1335])
        self.assertIsNone(row[1])
        self.assertEqual(row[2][-1], 1440)
        for old, new in (("2026-09-14", "2025-09-14"), ("1-1 of 1", "1-1 of 2"), ("Wed 16", "Thu 16"),
                         ("1 h 45 min", "1 h 50 min"), ("/041/", "/042/"), ("202</a>", "Room 202</a>")):
            with self.assertRaises(ValueError):
                parse(sample().replace(old, new), WEEK, CODE)

    def test_empty_av_view(self):
        self.assertEqual(parse(EMPTY, WEEK, CODE), {})
        for html in (EMPTY.replace("checked", ""), EMPTY.replace("view=week", "view=day"), EMPTY + sample()):
            with self.assertRaises(ValueError):
                parse(html, WEEK, CODE)
        with self.assertRaises(ValueError):
            parse(EMPTY, WEEK, "002")

    def test_union_and_reviewed_room(self):
        self.assertEqual(union([(5, 12), (2, 7), (5, 12), (12, 16), (18, 30)]), 26)
        with self.assertRaises(ValueError):
            union([(10, 10)])
        rows, info = fixed_rows(inventory_index())
        self.assertEqual((info["literal"], info["reviewed"], info["fixed"]), (407, 409, 426))
        pair = [r for r in rows if r["ref"] in ("95000", "95001")]
        self.assertEqual(timeline(pair, CODE, date(2026, 9, 15), "all_math"), {"202": 75})
        self.assertEqual(timeline(pair, CODE, date(2026, 9, 15), "literal_all_math"), {})
        self.assertEqual(sum(info["clocks"].values()), len(rows))

    def test_total_duration_does_not_establish_clock(self):
        observed = {"A": [50, 30, 0, 0, 1360], "B": [75, 0, 0, 0, 1365], "D": None}
        expected = {"A": 75, "B": 75, "C": 75, "D": 50}
        gap = compare(expected, observed)
        row = display(observed.values())
        check_day(row, 3)
        check_gap(gap, expected, row)
        self.assertEqual((gap["short"], gap["long_enough"], gap["unknown"]), (1, 1, 2))
        self.assertEqual((gap["class_deficit"], gap["any_deficit"]), (25, 0))
        gap["any_deficit"] = 30
        with self.assertRaises(ValueError):
            check_gap(gap, expected, row)
        with self.assertRaises(ValueError):
            display([[True, 0, 0, 0, 1439]])

    def test_scope_and_pilot(self):
        x = build()
        first, last = x["scope"]["weekly_windows"]
        self.assertEqual(x["totals"][x["scope"]["pilot"]["week"]]["buildings"], 1)
        for week in (first, last):
            row = x["totals"][week]
            self.assertEqual((row["buildings"], row["inventory"]), (49, 443))
            self.assertEqual(row["room_days"], row["observed"] * 7)
        self.assertEqual(x["totals"][first]["free_all_day"], 2338)
        self.assertGreater(x["totals"][last]["booked_days"], 0)
        self.assertNotIn("2026-12-09", x["comparisons"]["all_math"])
        self.assertNotIn("2026-12-10", x["comparisons"]["all_math"])
        self.assertIsNone(x["booking_intervals_verified"])
        self.assertIsNone(x["room_service_verified"])
        self.assertFalse(x["holdout_eligible"])

    def test_no_partial_replay(self):
        baseline, changed = load(), load()
        changed["buildings"][0]["checked"] = "2026-12-27T16:00:00+00:00"
        self.assertEqual(structural(baseline), structural(changed))
        changed["buildings"][0]["digest"] = "f" * 64
        self.assertNotEqual(structural(baseline), structural(changed))
        changed["buildings"].pop()
        with self.assertRaises(ValueError):
            validate(changed)
        changed = load()
        changed["buildings"][0]["daily"][0][-1] += 1
        with self.assertRaises(ValueError):
            validate(changed)

    def test_public_boundary(self):
        (row,) = progress_rows()
        self.assertEqual(row["evidence_type"], "real_partial")
        self.assertEqual(row["status"], "reference_only")
        x = build()
        for key in NONE:
            self.assertIsNone(x[key])
            self.assertIsNone(row[key])
        self.assertEqual(markdown(x), (HERE / "README.md").read_text("utf8"))
        self.assertNotIn("@", (HERE / "summary.json").read_text("utf8"))
