import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ...model import read_rows
from .records import (RELEASE, candidates, exception_rows, meetings, sections, shared_locations,
                      verify)
from .source import PUBLIC_FIELDS, allowlist


class WhartonSectionTests(unittest.TestCase):
    def test_scope_and_denominators(self):
        report = verify()
        self.assertEqual(len(read_rows(RELEASE / "sources.jsonl")), 37)
        for term, n in (("202630", 249), ("202710", 252), ("202720", 0)):
            rows = sections(term)
            self.assertEqual(len(rows), n)
            self.assertEqual(sum(report[term]["public_list_rows"].values()), n)
            self.assertTrue(all(r["ug_basis"] == "department_undergraduate_schedule_wu" for r in rows))
        with self.assertRaises(ValueError):
            sections("Fall 2026")

    def test_candidates_capture_midday_and_ambiguity(self):
        self.assertEqual(candidates("12:00", "1:29"), [["12:00", "13:29"]])
        self.assertEqual(candidates("8:30", "9:59"), [["08:30", "09:59"], ["20:30", "21:59"]])
        self.assertEqual(candidates("TBA", "TBA"), [])
        self.assertEqual(candidates("11:00", "12:29"), [])
        with self.assertRaises(ValueError):
            candidates("0:00", "12:29")
        self.assertEqual(len(meetings()), 49)
        self.assertEqual(len(meetings(allow_policy=True)), 228)
        self.assertEqual(len(meetings("202710")), 0)
        self.assertEqual(len(meetings("202710", allow_policy=True)), 231)
        self.assertTrue(all(not r["estimated"] and r["secondary_source"] for r in meetings()))

    def test_independent_timestamps_and_discrepancy(self):
        rows = {r["section_id"]: r for r in sections()}
        self.assertEqual(len(exception_rows()), 59)
        self.assertEqual(rows["FNCE2400401"]["start"], "08:30")
        self.assertEqual(rows["ACCT1010001"]["clock_status"], "multiple_policy_candidates")
        self.assertEqual(rows["ACCT1010001"]["section"], "001")
        self.assertIsNone(rows["ACCT1010001"]["start"])
        self.assertEqual(rows["MGMT2240002"]["conflicts"], ["start", "end"])
        self.assertIsNone(rows["MGMT2240002"]["room_key"])
        self.assertEqual(rows["STAT4220001"]["conflicts"], ["first", "last"])
        self.assertTrue(all(not r["conflicts"] for r in meetings(allow_policy=True)))
        self.assertIn(["BEPP2300401", "FNCE2300401", "REAL2300401"], shared_locations(rows.values()))

    def test_allowlist_and_untrusted_fields(self):
        raw = read_rows(RELEASE / "202630.jsonl")[0]["facts"]
        row = {**raw, "other": "discard"}
        filtered, = allowlist(json.dumps({"count": 1, "results": [row]}))
        self.assertEqual(set(filtered), set(PUBLIC_FIELDS))
        self.assertEqual(filtered, raw)
        with self.assertRaises(ValueError):
            allowlist(json.dumps({"count": 2, "results": [row]}))
        with self.assertRaises(ValueError):
            allowlist(json.dumps({"count": 1, "results": [{**raw, "room_number": "unsafe text"}]}))

    def test_crlf_and_change_detection(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for p in RELEASE.iterdir():
                (folder / p.name).write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            verify(folder)
            with (folder / "202710.jsonl").open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                verify(folder)
