import tempfile
import unittest
from pathlib import Path

from . import parse, proof, records, supplement
from ...model import digest


class PennTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = records.verify()
        cls.pages = {r["name"]: r for r in records.pages()}
        cls.paths = {p["program_id"]: p for p in records.load_paths()}

    def test_primary_and_separate_historical_sources(self):
        self.assertEqual(len(self.pages), 196)
        self.assertEqual(len({d["program_id"] for d in records.programs()}), 212)
        self.assertEqual(self.stats["ids"], dict(evidence=211, named_list=184, sample=43,
                                                sample_with_year_code=43, sample_with_four_year_codes=14))
        self.assertEqual(self.pages["Fine Arts, BFA"]["status"], ["admissions_paused"])
        self.assertIsNone(supplement.HISTORICAL["program_id"])
        self.assertEqual(supplement.ARABIC["basic_and_intermediate_span"], "ARAB 0100-0400")
        self.assertEqual(len(list(supplement.interdisciplinary())), 10)

    def test_project_text_without_expanding_ranges(self):
        u = parse.ROOT + "example/"
        text = "\n".join([f"Example < University of Pennsylvania ({u})", "metadata",
                          "Plan of Study Grid", "Freshman", "Fall | Course Units",
                          "Select 1 course from NURS 3550-NURS 3680 | 1", "| Course Units | 1",
                          "| Total Course Units | 1"])
        v = parse.index_hit(text, via=u, profile=2)
        row, = parse.parse_hit(v)["plans"]
        self.assertEqual(row["years_with_codes"], [])
        self.assertTrue(row["verified_cu"])
        self.assertEqual(row["kind"], "categories")
        self.assertIn("range", row["terms"][0]["items"][0]["markers"])
        self.assertEqual(parse.fields([(3, "### contact | advisor@example.edu | 1")]), [])
        self.assertFalse(list(proof.chosen([v])))

    def test_workload_only(self):
        templates = list(records.load_templates())
        self.assertEqual(len(templates), 160)
        self.assertEqual(len({p["program_id"] for p in templates}), 152)
        self.assertFalse(self.paths.keys() & {p["program_id"] for p in templates})
        self.assertTrue(all(not p["years_with_codes"] and p["verified_cu"] for p in templates))
        writing = [p for p in templates if p["name"] == "Writing, BAAS"]
        self.assertEqual({(p["attendance"], p["cu"]) for p in writing},
                         {("full_time", "10.00"), ("less_than_full_time", "5.00")})
        for plan in writing:
            self.assertTrue(all(t["year"] is None for t in plan["terms"]))
            self.assertEqual([r["part"] for r in plan["terms"][0]["items"]], [None, 1, 2])

    def test_non_interchangeable_terms_and_eligibility(self):
        dmd = self.pages["Digital Media Design, BSE"]
        vic = self.pages["Visual and Interactive Computing, BSE"]
        self.assertNotEqual(vic["program_id"], dmd["program_id"])
        self.assertTrue(vic["temporal_review"] and dmd["temporal_review"])
        self.assertIn("Fall 2026", [r.get("last_admission") for r in dmd["policies"]])
        self.assertIn("Fall 2027", [r.get("first_admission") for r in vic["policies"]])
        wharton = self.pages["Accounting, BS"]
        self.assertIn("Fall 2027", [r.get("effective_offering") for r in wharton["policies"]])
        self.assertNotIn(4, self.paths[wharton["program_id"]]["years_with_codes"])

    def test_term_cells(self):
        self.assertEqual(len(self.paths), 42)
        self.assertEqual(len(list(records.term_options(1, "fall", exact_cu=True))), 40)
        self.assertEqual(self.stats["authored_term_balance"], {"exact": 336, "unknown": 2})
        bio = self.pages["Bioengineering, BSE"]
        term, = records.term_options(1, "fall", program_id=bio["program_id"])
        self.assertTrue(any(b["mode"] == "options" and b["codes"] == ["CHEM 1012", "CHEM 1151"]
                            and b["cu"] == "1" for b in term["bundles"]))
        nursing = self.pages["Nursing, BSN"]
        term, = records.term_options(3, "fall", program_id=nursing["program_id"])
        self.assertTrue(any(b["mode"] == "together" and b["cu"] == "3" for b in term["bundles"]))
        self.assertTrue(any(b["mode"] == "menu" and b["cu"] == "1" for b in term["bundles"]))

    def test_interdisciplinary(self):
        path = self.paths[supplement.NHCM_ID]
        self.assertEqual((len(path["terms"]), path["cu"]), (10, "51.5"))
        self.assertTrue(path["verified_cu"] and path["temporal_review"])
        self.assertEqual(path["rules"]["printed_offering"]["NURS 4000"]["calendar_year_parity"], "odd")
        self.assertEqual(path["years_with_codes"], [1, 2, 3, 4, 5])
        self.assertNotIn(supplement.VIPER_ID, self.paths)
        self.assertEqual(set(supplement.VIPER), {"url", "term", "evidence", "templates",
                                                "templates_with_year_code", "templates_with_first_four", "terms"})

    def test_concentration_options(self):
        people_free = list(supplement.communication())
        self.assertEqual([len(v["published_terms"]) for v in people_free], [33, 9, 16, 22])
        row = people_free[0]
        options = list(supplement.communication_options(row["program_id"], advertised_term="Fall 2026"))
        self.assertEqual(len(options), 16)
        for group in options:
            self.assertEqual(len(set(group)), 3)
            self.assertTrue(all("Fall 2026" in row["published_terms"][c] for c in group))
            self.assertGreaterEqual(sum(3000 <= int(c[5:]) <= 4999 for c in group), 2)
            self.assertNotIn("COMM 3999", group)

    def test_rebuild_and_newlines(self):
        row = self.pages["Computer Science, BSE"]
        u = row["url"].removesuffix("index.html")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dest = root / "2"
            dest.mkdir()
            path = dest / (digest(u.encode()) + ".txt")
            path.write_text("Computer Science, BSE < University of Pennsylvania (" + u + ")\nmetadata\n"
                            "CIS 1100 | Course | 1\nTotal Course Units | 1", encoding="utf8")
            proof.save(root / "new", proof.rebuild(root))
            restored, = proof.load(root / "new")
            self.assertEqual(restored["fields"][0][3], ["CIS 1100"])
            before = proof.seals(root / "new")
            shard = root / "new" / "fields-01.jsonl"
            shard.write_bytes(shard.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(proof.seals(root / "new"), before)
            shard.write_bytes(shard.read_bytes().replace(b"CIS 1100", b"CIS 9999"))
            self.assertNotEqual(proof.seals(root / "new"), before)
