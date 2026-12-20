from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from .catalog import counts, snippet
from .records import RELEASE, load_paths, program_pages, verify


class CollegePrograms(unittest.TestCase):
    def setUp(self):
        self.pages = {p["label"]: p for p in load_paths()}

    def test_denominators(self):
        data = verify()
        self.assertEqual(data["distinct_urls"], 90)
        self.assertEqual(data["degree_links"], 102)
        self.assertEqual(data["linked_directory_ids"], 77)
        self.assertEqual(data["named_list_ids"], 67)
        self.assertIsNone(self.pages["Data Science (BS)"]["program_id"])
        self.assertEqual(self.pages["BBA + Quantitative Science (Second Major)"]["fields"]["degree"], "BBA")
        self.assertEqual(len(self.pages["Italian Studies (BA)"]["departments"]), 2)
        self.assertEqual(len(program_pages(self.pages["Biology (BA)"]["program_id"])), 2)
        with self.assertRaises(ValueError):
            program_pages(None)

    def test_policy_fields_and_source_disagreements(self):
        self.assertEqual(counts("35–41"), [35, 41])
        self.assertEqual(counts("Minimum of 36"), [36, None])
        self.assertEqual(counts("15+"), [15, None])
        for degree, table, body in [("BA", 42, 38), ("BS", 62, 57)]:
            p = self.pages["Biology (" + degree + ")"]
            self.assertEqual(p["fields"]["hours"], [table, table])
            self.assertEqual(p["structured"]["body_minimum_hours"], body)
        groups = self.pages["Economics (BA)"]["structured"]["optional_areas"]
        self.assertEqual(len(groups), 9)
        self.assertEqual(groups[-1]["groups"][0]["or_credits"]["course"], "ECON 494")
        self.assertEqual(groups[1]["groups"][-1]["level_min"], 300)

    def test_labs_entry_and_tracks(self):
        p = self.pages["Engineering Sciences (BS)"]["structured"]
        self.assertEqual(p["tracks"][2]["lab_if_paired"], ["ENVS 347", "ENVS 347L"])
        self.assertEqual(p["tracks"][1]["research_495_or_499_max"], 1)
        cs = self.pages["Computer Science (BS)"]["structured"]
        self.assertEqual(len(cs["shared"]), 10)
        self.assertEqual(cs["variants"][1]["choose_two"], ["CS 442", "CS 443", "CS 444", "CS 470"])
        for degree in ("BA", "BS"):
            a, b = self.pages["Chemistry (" + degree + ")"]["structured"]["conditional_routes"]
            self.assertIsNone(a[-1]["year"])
            self.assertEqual(a[0]["courses"], ["CHEM 202Z", "CHEM 202ZL"])
            self.assertEqual(b[0]["season"], "spring")

    def test_implicit_labels(self):
        n, refs, _, _, carry = snippet(4, "MATH 111, 112 and 211 or ENVS OX 131Q. CS 300-level.")
        self.assertEqual(refs, ["MATH 111", "ENVS OX 131Q"])
        self.assertEqual(carry, [["MATH 111", "112"], ["MATH 111", "211"]])
        self.assertEqual(n, 4)

    def test_crlf_and_drift(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for f in RELEASE.iterdir():
                (folder / f.name).write_bytes(f.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            verify(folder)
            with (folder / "rules.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaises(ValueError):
                verify(folder)
