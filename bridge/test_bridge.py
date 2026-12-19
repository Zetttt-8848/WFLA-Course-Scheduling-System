"""Run with python -B -m unittest -v from bridge/ without third-party packages."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .common import load, read_csv
    from .p4_bridge import analyze, resolve_lunch
    from .line_screen import screen
else:
    from common import load, read_csv
    from p4_bridge import analyze, resolve_lunch
    from line_screen import screen


HERE = Path(__file__).resolve().parent


def fixture(name):
    return load(HERE / "synthetic" / (name + ".csv"))


class TestBridge(unittest.TestCase):
    def setUp(self):
        self.timetable = fixture("timetable")
        self.lunch = fixture("lunch")
        self.zones = fixture("zones")

    def test_eight_students(self):
        report = analyze(self.timetable, self.lunch, self.zones)
        mon, tue = report["checks"]
        self.assertEqual(list(mon.values()), [1, 8, 8, 0, 0, 0, 0, 8, 2, 6, 0])
        self.assertEqual(list(tue.values()), [2, 8, 6, 1, 1, 0, 1, 5, 1, 4, 0])
        od = {(r["第四节地点"], r["午餐点"]): r["人数"] for r in report["od"] if r["星期"] == 1}
        self.assertEqual(od["A301", "A304"], 2)
        self.assertEqual(od["A304", "A301"], 1)
        self.assertEqual(list(report["line"][0].values()), [1, 8, 2, 2, 1, 2, 1, 4, 2])
        self.assertEqual(list(report["line"][1].values()), [2, 5, 1, 1, 1, 1, 1, 2, 1])
        self.assertNotIn("S01", json.dumps(report))

    def test_no_dest_does_not_imply_zero(self):
        report = analyze(self.timetable)
        self.assertIsNone(report["checks"][0]["有效OD"])
        self.assertIsNone(report["checks"][1]["午餐点未知"])
        self.assertEqual(sum(row["人数"] for row in report["origins"]), 14)
        self.assertEqual(report["od"], [])
        self.assertRaises(ValueError, analyze, self.timetable, None, self.zones)

    def test_inclusive_start_exclusive_end_and_unknown_origins(self):
        self.timetable[0]["节数"] = 1  # P3 only
        self.timetable[2]["教室"] = "?"
        result = analyze(self.timetable, self.lunch)
        mon = result["checks"][0]
        self.assertEqual(mon["缺第四节"], 2)
        self.assertEqual(mon["起点未知"], 1)
        self.assertEqual(mon["已知起点"], 5)
        self.assertEqual(mon["有效OD"], 5)

    def test_day_specific_roster_and_unmatched_lunch(self):
        self.lunch.extend([{"星期": day, "学生": "X", "午餐点": "A301"} for day in (1, 3)])
        mon, tue, wed = analyze(self.timetable, self.lunch)["checks"]
        self.assertEqual([r["仅午餐表"] for r in (mon, tue, wed)], [1, 0, 1])
        self.assertEqual([r["表内人数"] for r in (mon, tue, wed)], [8, 8, 0])

    def test_class_map_and_personal_exceptions(self):
        students, classes, overrides = [fixture(k) for k in ("students", "classes", "overrides")]
        actual = resolve_lunch(students, classes, overrides)
        self.assertEqual(analyze(self.timetable, actual), analyze(self.timetable, self.lunch))
        self.assertEqual(actual[13]["午餐点"], "")  # explicit '?' beats class default
        self.assertRaises(ValueError, resolve_lunch, students, classes * 2)
        self.assertRaises(ValueError, resolve_lunch, students * 2, classes)
        self.assertRaises(ValueError, resolve_lunch, students, classes, overrides * 2)
        self.assertRaises(ValueError, resolve_lunch, students[:1], classes, overrides)

    def test_ambiguous_or_duplicate_rows_fail(self):
        for update in ({"查看对象": "S01"}, {"学生": "S01;S01"}, {"学生": "S01；S02"},
                       {"人数": 3}, {"星期": 0}, {"节数": 0}, {"教室": "=3+1"},
                       {"课型": "待安排"}, {"起始节": 12, "节数": 2}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                analyze([{**self.timetable[0], **update}])
        self.assertRaises(ValueError, analyze, self.timetable * 2)
        self.assertRaises(ValueError, analyze, self.timetable, self.lunch * 2)
        extra = {**self.timetable[0], "课次": "SECOND"}
        self.assertRaisesRegex(ValueError, "冲突", analyze, self.timetable + [extra])

    def test_line_screen_unknowns_are_not_crossings(self):
        od = analyze(self.timetable, self.lunch)["od"]
        mon = screen(od, [])[0]
        self.assertEqual((mon["穿越"], mon["原地"], mon["路线未知"]), (0, 2, 6))
        self.assertRaises(ValueError, screen, od, [{"地点": "A301", "侧别": "X"}])
        self.assertRaises(ValueError, screen, od, self.zones * 2)
        self.assertRaises(ValueError, screen, od * 2, self.zones)
        # Missing or unknown lunch is shown as a gap, outside the OD partition.
        empty = analyze(self.timetable, [], self.zones)
        self.assertEqual(empty["checks"][0]["午餐点未知"], 8)
        self.assertEqual(empty["line"][0]["有效OD"], 0)

    def test_csv_parsing(self):
        raw = '\ufeffa,b\r\n001,"c,d"\r\n'
        self.assertEqual(read_csv(raw.encode()), [{"a": "001", "b": "c,d"}])
        for malformed in ("a,b\n1", "a,b\n1,2,3", "a,a\n1,2", "a,\n1,2",
                          'a,b\n"unclosed,2', "", "a,b", b"\xff"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                read_csv(malformed)

    def test_standalone_scripts_export_only_aggregates_and_never_overwrite(self):
        def run(*args, ok=True):
            proc = subprocess.run([sys.executable, "-S", "-B", "-X", "utf8", *args],
                                  cwd=HERE, capture_output=True)
            self.assertEqual(proc.returncode == 0, ok, proc.stderr.decode())

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = ("p4_bridge.py", "synthetic/timetable.csv", "--out", root / "report")
            run(*args, "--dest", "synthetic/lunch.csv")
            run(*args, ok=False)
            run("line_screen.py", root / "report/p4_od.csv", "--zones", "synthetic/zones.csv",
                "--out", root / "line.csv")
            self.assertEqual(load(root / "line.csv")[0]["穿越"], "4")
            run(*args[:-1], root / "origins")
            self.assertFalse((root / "origins/p4_od.csv").exists())
            run(*args[:-1], root / "groups", "--classes", "synthetic/classes.csv",
                "--students", "synthetic/students.csv", "--dest", "synthetic/overrides.csv",
                "--zones", "synthetic/zones.csv")
            self.assertEqual(load(root / "groups/p4_od.csv"), load(root / "report/p4_od.csv"))
            self.assertEqual(load(root / "groups/line.csv"), load(root / "line.csv"))
            for path in root.rglob("*.csv"):
                self.assertNotIn(b"S01", path.read_bytes())


if __name__ == "__main__":
    unittest.main()
