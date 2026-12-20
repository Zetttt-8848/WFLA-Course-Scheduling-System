import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from .maps import edge_groups
from .records import RELEASE, load_paths, mechanical_variant, printed_comparison, term_options, verify


class GraingerTest(unittest.TestCase):
    def test_directory_scope(self):
        s = verify()
        self.assertEqual((s["directory"], s["grainger_bs_directory"], s["linked_directory_ids"]), (194, 23, 17))
        self.assertEqual((s["mapped_index_rows"], s["historical"], s["terms"]), (29, 21, 400))
        self.assertEqual(s["coded_all_years_ids"], 16)
        self.assertEqual(len(list(term_options(3))), 29)
        self.assertEqual(len(list(term_options(3, historical=True))), 50)
        for year in (True, 0, 1.0, 5):
            with self.assertRaises(ValueError):
                list(term_options(year))
        with self.assertRaises(ValueError):
            list(term_options(2, "summer"))

    def test_cohort_boundaries(self):
        p = next(row for row in load_paths() if row["path_id"] == "cs-map")
        history = list(term_options(1, program_id=p["program_id"], historical=True))
        self.assertEqual(len(history), 3)
        self.assertEqual(len(list(term_options(1, program_id=p["program_id"]))), 1)
        self.assertIn("CS 124", [i.get("code") for i in p["terms"][0]["items"]])
        old = next(t for t in history if t["path_id"] == "cs-map-before-fa2021")
        self.assertIn("CS 125", [i.get("code") for i in old["items"]])
        self.assertTrue(any(n.get("optional") and n["targets"] == ["CS100"] for n in p["notes"]))
        physics = [p for p in load_paths(historical=True) if p["program"] == "Physics"]
        self.assertEqual(len(physics), 3)
        self.assertEqual(sum(bool(p["program_id"]) for p in physics), 1)
        self.assertEqual(physics[0]["edition"]["year_status"], "conflict")

    def test_edges_and_alternatives(self):
        self.assertEqual(edge_groups({"pre": ["C", "A", "A"], "co": ["B", "C"]}),
                         {"pre_only": ["A"], "co_only": ["B"], "credit_or_concurrent": ["C"]})
        p = mechanical_variant("odd")
        by_code = {i["id"]: i for t in p["terms"] for i in t["items"]}
        self.assertEqual(edge_groups(by_code["TAM210"])["pre_only"], ["PHYS211"])
        self.assertIn("MATH241", edge_groups(by_code["TAM210"])["credit_or_concurrent"])
        self.assertEqual(by_code["ME290"]["credit"], [0, 0])
        self.assertEqual(by_code["ME340"]["credit"], [3.5, 3.5])
        self.assertEqual(by_code["STATS"]["credit"], [3, 4])
        self.assertEqual(p["notes"][6]["bundles"], [["ECE 110", "ECE 210"], ["ECE 110", "ECE 211"]])
        self.assertTrue(p["notes"][8]["unmatched"])

    def test_rotation_is_derived_and_conserves_courses(self):
        variants = [mechanical_variant(k) for k in ("odd", "even")]

        def inventory(path):
            return Counter((i["id"], tuple(i["credit"])) for t in path["terms"] for i in t["items"])

        direct = next(p for p in load_paths() if p["path_id"] == "mechanical-map")
        self.assertTrue(all(inventory(variant) == inventory(direct) for variant in variants))
        self.assertEqual([v["terms"][0]["variant_sum"][0] for v in variants], [15, 16])
        self.assertEqual([[t["season"] for t in v["terms"] if any(i["id"] == "ME470" for i in t["items"])]
                          for v in variants], [["fall"], ["spring"]])
        self.assertEqual(printed_comparison([direct])["ranges_not_equal"], [1, 2, 7])
        with self.assertRaises(ValueError):
            mechanical_variant(1)

    def test_crlf_and_drift(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for source in RELEASE.iterdir():
                (folder / source.name).write_bytes(source.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            verify(folder)
            with (folder / "maps.jsonl").open("ab") as stream:
                stream.write(b" ")
            with self.assertRaises(ValueError):
                verify(folder)
