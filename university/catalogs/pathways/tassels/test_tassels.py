from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from . import geometry, records


class Tassels(TestCase):
    def test_sources_and_denominator(self):
        summary = records.verify()
        self.assertEqual([summary[k] for k in ("maps", "ids", "paths", "quarters", "slots")],
                         [36, 36, 63, 888, 2664])
        self.assertEqual(summary["coded_four_year_ids"], 9)
        self.assertEqual(next(records.progress_rows())["coverage"], summary)
        self.assertEqual(sum(p["method"] == "renamed_for_2026" for p in records.load_paths()), 2)

    def test_no_guess_outside_labeled_year(self):
        sample = next(p for p in records.load_paths() if p["title"] == "BUSINESS ECONOMICS"
                      and p["plan_years"] == 3)
        self.assertEqual(sum(t["units"] for t in sample["terms"]), 166)
        self.assertEqual([t["units"] for t in sample["outside"]], [0, 0, 14, 0])
        self.assertTrue(all("year" not in t for t in sample["outside"]))
        opts = list(records.term_options(4, "spring", program_id=sample["program_id"], include_flagged=True))
        self.assertEqual([o["plan_years"] for o in opts], [4])

    def test_block_anomalies(self):
        self.assertEqual(len(list(records.term_options(1))), 59)
        self.assertEqual(len(list(records.term_options(1, include_flagged=True))), 63)
        sample = next(p for p in records.load_paths() if p["title"] == "FINANCIAL ACTUARIAL MATHEMATICS"
                      and p["plan_years"] == 4)
        t = sample["terms"][8]
        self.assertEqual((t["units"], sum(i["units"] for i in t["items"])), (17, 18))
        self.assertEqual(list(records.problems(sample)), [("subtotal", 3, 1)])
        with self.assertRaises(ValueError):
            list(records.term_options(0))

    def test_label_logic(self):
        self.assertEqual(geometry.identifiers("Econ 103 + 103L UD"),
                         {"labels": ["Econ 103", "Econ 103L"], "links": ["+"], "expanded": [1]})
        self.assertEqual(geometry.identifiers("Math 3A/31A (QR)")["links"], ["/"])
        self.assertEqual(geometry.identifiers("French 100 or 101 UD")["links"], ["or"])
        self.assertNotIn("labels", geometry.slot("FL Level 4 or 2nd FL Level 1", 4, 1))
        self.assertNotIn("labels", geometry.slot("1st Math UD Sequence (2)", 4, 1))
        self.assertEqual(geometry.slot("Greek/Latin 1", 5, 2)["language_pair_level"], 1)
        self.assertRaises(ValueError, geometry.identifiers, "Math 31A and 31B")

    def test_crlf_and_tamper(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for path in records.RELEASE.iterdir():
                raw = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
                (folder / path.name).write_bytes(raw)
            self.assertEqual(records.verify(folder), records.verify())
            with (folder / "plans.jsonl").open("ab") as f:
                f.write(b" ")
            self.assertRaises(ValueError, records.verify, folder)
