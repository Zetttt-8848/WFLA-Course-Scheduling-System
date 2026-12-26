from collections import Counter
from unittest import TestCase

from . import index, economics, parse, proof, records, rules


class MichiganLsa(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = records.verify()
        cls.menu = {d["key"]: d for d in records.menu()}
        cls.old = {d["key"]: d for d in records.programs()}

    def test_reconcile(self):
        self.assertEqual((len(self.old), len(self.menu)), (72, 95))
        self.assertEqual(self.old.keys() - self.menu.keys(), {"plantbiology"})
        self.assertEqual({k for k, v in self.menu.items() if v["role"] == "M"} - self.old.keys(), {index.BBS})
        self.assertIsNone(self.menu[index.BBS]["program_id"])
        self.assertEqual(self.old[index.PLANT]["scope"], "historical_discontinued")
        self.assertIsNone(self.old[index.PLANT]["fall_2026"])
        self.assertEqual(self.old[index.BGS]["scope"], "degree_without_major")
        self.assertEqual(self.result["old_named"], 60)
        self.assertEqual(self.result["old_named_non_archived"], 59)

    def test_parent_identity(self):
        self.assertEqual(self.menu["actuarialmathematics"]["parent_key"], "mathematics")
        self.assertEqual(self.menu["medicalanthropology"]["parent_key"], "anthropology")
        self.assertEqual(self.menu["screenwriting"]["parent_key"], "filmtelevisionandmedia")
        self.assertEqual(self.menu["economics"]["program_id"], self.old["economics"]["program_id"])
        self.assertEqual(self.old["datascience"]["name"], "Data Science (BS)")
        self.assertEqual(self.old["computerscience"]["name"], "Computer Science (BS)")
        self.assertEqual(sum(r["role"] == "sm" for r in self.menu.values()), 23)
        self.assertEqual(len({r["parent_program_id"] for r in self.menu.values() if r["role"] == "sm"}), 7)

    def test_strict_terms(self):
        self.assertEqual(Counter(r["role"] for r in records.versions("Fall 2026")), {"M": 26, "sm": 7})
        self.assertEqual(self.result["original_ids_explicit_fall_2026"], 25)
        self.assertEqual(self.result["winter_2027_latest_majors_also_with_fall_2026"], 24)
        econ, = records.versions("Fall 2026", key="economics")
        self.assertEqual((econ["effective"], econ["through"]), ("Winter 2026", "Fall 2026"))
        self.assertEqual(econ["reported_min_credits"], 30)
        self.assertEqual(parse.coverage_status(econ, "Winter 2027"), "after_end")
        recent, = records.versions("Winter 2027", key="economics")
        self.assertEqual(parse.coverage_status(recent, "Fall 2027"), "end_unspecified")
        self.assertFalse(list(records.versions("Fall 2027", key="economics")))

    def test_no_honors_version_leakage(self):
        blocks = parse.project([(150, "Effective Fall 2026"), (155, "### Requirements"),
                                (157, "HIST 101, 105 or 111"), (160, "### Honors"),
                                (162, "Effective Winter 2014"), (164, "HIST 499")], "test", set())
        block, = blocks
        self.assertEqual(block["effective"], "Fall 2026")
        row, = parse.interpret(block["rows"])
        self.assertEqual(row["codes"], ["HIST 101"])
        self.assertEqual(row["shared_prefix"], ["HIST 105", "HIST 111"])
        self.assertEqual(parse.code_list("ECON 300-499, MATH 400-level"), ([], []))
        self.assertEqual(parse.code_list("ECON 101X or ECON 101")[0], ["ECON 101X", "ECON 101"])

    def test_cs(self):
        first = set(rules.cs_examples("Winter 2026", stage="all_prerequisites"))
        later = set(rules.cs_examples("Winter 2027", stage="all_prerequisites"))
        self.assertEqual((len(first), len(later)), (30, 45))
        self.assertLess(first, later)
        self.assertTrue(all("EECS 245" in x for x in later - first))
        self.assertTrue(all(len(set(x)) == 4 and "EECS 280" in x for x in later))
        self.assertEqual(len(list(rules.cs_examples("Winter 2026"))), 15)
        self.assertEqual(len(list(rules.cs_examples("Winter 2027"))), 18)

    def test_economics(self):
        frame = economics.compare()
        self.assertEqual(frame["catalog_matches_across_editions"],
                         {"listed": 8, "not_listed_in_group": 6, "unobserved": 7})
        self.assertEqual(frame["courses"], 14)
        self.assertEqual(frame["course_mentions"], 14)
        self.assertEqual(frame["earlier_annual_credit_labels"], 12)
        self.assertEqual(frame["course_codes_in_csp"], 4)
        stats, = [r for r in frame["rows"] if r["course"] == "STATS 250"]
        self.assertEqual(stats["components"], {"LAB": 1})
        self.assertIsNone(stats["verified_bundles"])
        self.assertTrue(all(r["current_eligibility"] is None for r in economics.compare_pairs()))

    def test_source_text(self):
        s = ("L1: 【1†Example (Major)】 [Button: M] [Button: NAT]\n"
             "L2: 【2†Example (Minor)】 [Button: m] [Button: NAT]")
        self.assertEqual(index.extract_menu([s, s]), [[1, "Example (Major)", "M", "NAT"]])
        block = {"profile": 190, "scope": [[150, "Effective Fall 2026"], [153, "advising office"]]}
        observed, windows = proof.join([block, block])
        self.assertEqual(observed, [(150, "Effective Fall 2026")])
        self.assertEqual(windows, [190, 190])
