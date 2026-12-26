from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import menu, project, rules
from . import records as r


class ChicagoGuidance(unittest.TestCase):
    def test_ledger(self):
        summary = r.verify()
        self.assertEqual(summary["page_reported"], [69, 68])
        self.assertEqual(summary["menu_rows"], 82)
        self.assertEqual(summary["menu_tags"]["Major"], 56)
        self.assertEqual(summary["menu_links"], {"exact": 53, "name_alias": 2, "nested_option": 2})
        self.assertEqual(summary["menu_major_titles_without_old_id"], ["Geographic Information Science"])
        self.assertEqual(summary["distinct_program_ids"], {"evidence": 58, "named_list": 21, "sample": 13,
                         "sample_with_year_code": 11, "sample_with_four_year_codes": 0})
        rows = {v["name"]: v for v in r.programs()}
        self.assertIsNone(rows["Archaeology"]["selector"])
        self.assertEqual(rows["Applied Mathematics"]["selector"]["title"], "Mathematics")
        self.assertIsNone(rows["Cognitive Science"]["program_section"])

    def test_institutional_examples(self):
        cases = r.load_paths()
        self.assertEqual(Counter(p["guidance_only"] for p in cases),
                         {None: 12, "pre_health": 3, "exploring_humanities_social_sciences": 2, "exploring_stem": 2})
        self.assertEqual(len({p["id"] for p in cases}), 19)
        e = menu.catalog()["Economics"]["program_id"]
        p = menu.catalog()["Public Policy"]["program_id"]
        example, = r.term_options(1, "Autumn", program_id=e)
        self.assertEqual([example], list(r.term_options(1, "Autumn", program_id=p)))
        self.assertEqual(example["program_ids"], [e, p])
        self.assertEqual([v["codes"][0] for v in example["items"]], ["HUMA 12300", "MATH 15100", "GRMN 12001"])
        self.assertEqual([len(v["items"]) for v in r.term_options(1, "Autumn", guidance="pre_health")], [3, 4, 4])
        with self.assertRaises(ValueError):
            list(r.term_options(None, "Autumn", program_id=e))

    def test_graded_fields_without_year_assignment(self):
        cases = r.load_paths()
        salc = [p for p in cases if p["source"] == rules.SALC]
        self.assertEqual(len(salc), 2)
        for row in salc:
            block, = row["terms"]
            self.assertIsNone(block["year"])
            self.assertIsNone(block["season"])
            self.assertEqual(sum(s["units"] for s in block["items"]), 1100)
            self.assertEqual(sum(len(s["codes"]) for s in block["items"]), 11)
        hr, = (p for p in cases if p["source"] == rules.RIGHTS)
        self.assertEqual([t["year"] for t in hr["terms"]], [2, 3, 3, 4])
        self.assertEqual(hr["terms"][2]["season"], "Summer")
        self.assertFalse(any(s["codes"] for t in hr["terms"] for s in t["items"]))

    def test_coded_options_count_rows_once(self):
        self.assertEqual(sum(1 for _ in rules.climate_choices("policy")), 5985)
        choices = list(rules.climate_choices("science"))
        self.assertEqual(len(choices), 210)
        self.assertIn(("GEOS 23600", "ENSC 23600"), choices[0])
        options = set(rules.climate_choices("finance"))
        self.assertEqual(len(options), 126)
        self.assertTrue(all(len(selection) == 4 for selection in options))
        self.assertTrue(any(("BUSN 20100", "BUSN 30000") in c for c in options))
        with self.assertRaises(ValueError):
            list(rules.climate_choices("science_communication"))

    def test_entry_rules(self):
        program = rules.FRAGMENTS[rules.GENDER]
        self.assertEqual([p["courses"] for p in program["by_entry"]], [13, 11, 11])
        self.assertEqual(program["by_entry"][-1]["prior"], {"GNSE 29501": ["GNSE 19501"]})
        self.assertEqual(rules.FRAGMENTS["Public Policy"]["planned_from"], "Spring 2027")
        self.assertFalse(rules.FRAGMENTS[rules.SALC]["civilization_sequence_core_overlap"])

    def test_single_department_join(self):
        rows = list(r.supply())
        self.assertEqual([s["section"] for s in rows], list(range(11001, 11006)))
        self.assertTrue(all(s["term"] == "Autumn 2026" for s in rows))
        self.assertTrue(all(s["available_seats"] is None for s in rows))
        self.assertEqual(sum(len(s["labs"]) for s in rows), 25)
        self.assertEqual({i for s in rows for i in s["example_ids"]}, {"hydepark-autumn-121", "hydepark-autumn-174"})

    def test_extract(self):
        fields = project.facts("Two courses. MATH 13100-13200 or MATH 15200 (200 units)")
        self.assertEqual(fields[0], ["MATH 15200"])
        self.assertEqual(fields[1], [["MATH 13100", "13200"]])
        self.assertEqual(fields[3:], [[2], [200]])
        raw = "L12: contact staff@example.invalid\nL14: CMSC 14100"
        self.assertEqual(list(project.indexed(raw)), [(14, None, "CMSC 14100")])

    def test_crlf_and_bad_checksums(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in (project.FIELDS, "menu.json", "coverage.json"):
                data = (r.RELEASE / name).read_bytes().replace(b"\r\n", b"\n")
                (out / name).write_bytes(data.replace(b"\n", b"\r\n"))
            self.assertEqual(r.verify(out)["directory_ids"], 58)
            p = out / project.FIELDS
            p.write_bytes(p.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                r.verify(out)
