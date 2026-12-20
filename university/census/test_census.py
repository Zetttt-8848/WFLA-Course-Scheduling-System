"""Offline release tests. No mutable IPEDS or campus service needed for CI."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from .__main__ import assemble, canonical, verify
from .checks import reconcile
from .extract import identities, identity, value
from .schema import FIELDS, RANKS, STATUS
from .source import pins, read, records, verify_zip


class CensusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = verify()
        cls.mapping = read("crosswalk.json")
        cls.by_id = {x["school_id"]: x for x in cls.data["institutions.json"]}

    def test_release_and_dynamic_scope(self):
        self.assertEqual(set(self.by_id), {x["school_id"] for x in self.mapping})
        self.assertEqual(len(self.data["rank_counts.json"]), len(self.mapping) * len(STATUS))
        self.assertEqual(len(self.data["field_counts.json"]), len(self.mapping) * len(FIELDS))
        # The school list, not an assumed size or a ranking index, drives validation.
        one = self.mapping[:1]
        small = {name: [row for row in rows if row["school_id"] == one[0]["school_id"]]
                 for name, rows in self.data.items() if isinstance(rows, list)}
        self.assertEqual(len(reconcile(small, one)), len(one))

    def test_omitted_row_and_explicit_zero_differ(self):
        self.assertEqual(self.by_id["caltech.edu"]["undergraduates_part_time"], 0)
        c = next(r for r in self.data["controls.json"] if r["school_id"] == "caltech.edu")
        self.assertIsNone(c["controls"]["undergraduates_part_time"])
        self.assertEqual(c["controls_missing"]["undergraduates_part_time"], "absent")
        self.assertIsNone(self.by_id["upenn.edu"]["teaching_assistants"])
        self.assertEqual(value(None, "N"), (None, "absent"))
        self.assertEqual(value({"XN": "A", "N": ""}, "N"), (None, "A"))
        self.assertEqual(value({"XN": "R", "N": "0"}, "N"), (0, "R"))
        for flag, text in [("R", "-2"), ("P", "500"), ("A", "0"), ("Z", "0"), ("R", "")]:
            with self.assertRaises(ValueError):
                value({"XN": flag, "N": text}, "N")

    def test_documented_observations_and_review_cases(self):
        mit = self.by_id["mit.edu"]
        self.assertEqual((mit["unitid"], mit["undergraduates"], mit["graduates"]),
                         (166683, 4535, 7351))
        self.assertEqual((mit["instructional_full_time"], mit["instructional_part_time"],
                          mit["instructional_fte"]), (1379, 331, 1489.33))
        self.assertEqual(sum(mit[k] for k in RANKS if k != "all_ranks"), 1379)
        controls = {r["school_id"]: r for r in self.data["reconciliation.json"]}
        self.assertIn("HR", controls["mit.edu"]["response_review"])
        alert, = controls["duke.edu"]["field_scope_alerts"]
        self.assertEqual((alert["cipcode"], alert["metric"], alert["field_value"],
                          alert["school_value"]), ("52.0000", "transfer_in", 116, 52))
        self.assertIn("487092", self.by_id["emory.edu"]["scope"])

    def test_reject_swaps_duplicates_and_missing_rows(self):
        with self.assertRaises(ValueError):
            identities([self.mapping[0], self.mapping[0]])
        m = self.mapping[0]
        with self.assertRaises(ValueError):
            identity(m, {(m["unitid"], None): {"INSTNM": m["name"], "STABBR": m["state"],
                                               "WEBADDR": "www.unrelated.edu"}})
        for action in ("unitid", "remove", "duplicate"):
            data = deepcopy(self.data)
            rows = data["field_counts.json"]
            if action == "unitid":
                rows[0]["unitid"] += 1
            elif action == "remove":
                rows.pop()
            else:
                rows.append(rows[0])
            with self.assertRaises(ValueError):
                reconcile(data, self.mapping)

    def test_reject_corrupted_values_even_without_digest(self):
        for filename, column in [
            ("institutions.json", "undergraduates"), ("institutions.json", "instructional_full_time"),
            ("institutions.json", "instructional_fte"), ("institutions.json", "professors"),
            ("rank_counts.json", "instructors"), ("field_counts.json", "full_time"),
        ]:
            data = deepcopy(self.data)
            row = next(r for r in data[filename] if r[column] is not None)
            row[column] += 500000
            with self.assertRaises(ValueError, msg=column):
                reconcile(data, self.mapping)
        data = deepcopy(self.data)
        data["institutions.json"][0]["students_total"] = True
        with self.assertRaises(ValueError):
            reconcile(data, self.mapping)

    def test_published_numeric_snapshot_integrity(self):
        data = {name: rows for name, rows in self.data.items()
                if name.endswith(".json") and name not in
                ("integrity.json", "dictionary.json", "reconciliation.json")}
        self.assertEqual(canonical(assemble(data)), canonical(self.data))
        changed = deepcopy(data)
        changed["institutions.json"][0]["students_fte"] += 1
        self.assertNotEqual(assemble(changed)["integrity.json"], self.data["integrity.json"])

    def test_pins_and_stream_filter(self):
        member = pins()["EF2024A"]["member"]
        contents = b"UNITID,EFALEVEL,XEFTOTLT,EFTOTLT\n101234,1,R,17\n204321,1,R,21\n"
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "EF2024A.zip"
            with ZipFile(path, "w") as z:
                z.writestr(member, contents)
            pin = dict(member=member, sha256=sha256(path.read_bytes()).hexdigest(),
                       member_bytes=len(contents), member_sha256=sha256(contents).hexdigest())
            self.assertTrue(verify_zip(path, pin))
            rows = records(Path(temp), "EF2024A", {101234})
            self.assertEqual(list(rows), [(101234, 1)])
            self.assertEqual(rows[101234, 1]["EFTOTLT"], "17")
            with ZipFile(path, "w") as z:
                z.writestr(member, contents + contents.splitlines(keepends=True)[1])
            with self.assertRaises(ValueError):
                verify_zip(path, pin)
            with self.assertRaises(ValueError):
                records(Path(temp), "EF2024A", {101234})


if __name__ == "__main__":
    unittest.main()
