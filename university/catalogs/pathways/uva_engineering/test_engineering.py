"""Offline unit and release tests for the public engineering templates."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
from shutil import copytree
import tempfile
import unittest

from . import records, branches, source


class TestEngineering(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = records.rules()
        cls.charts = {(p["key"], p["route"]): p for p in records.load_paths()}

    def test_manifest(self):
        summary = records.verify()
        self.assertEqual([summary["by_metric"][k] for k in records.METRICS], [10, 9, 6, 2, 2])
        self.assertEqual([summary[k] for k in ("slots", "with_exact_codes", "explicit_slot_units")],
                         [312, 195, 171])
        self.assertEqual(len({p["program_id"] for p in self.charts.values()}), 6)
        self.assertTrue(all(p["source_sha256"] is None for p in records.sources()))
        self.assertFalse(any(k == "es" for k, _ in self.charts))
        es = next(p for p in records.programs() if p["key"] == "es")
        self.assertFalse(es["accepting_new_students"])
        self.assertEqual([key for key, pid, _ in records.support() if pid == es["program_id"]], ["evidence"])

    def test_numeric_totals(self):
        for degree, total, route in (("sys", 129, "calc_1"), ("me", 131, "class_2029"),
                                     ("ae", 131, "class_2029")):
            plan = self.charts[degree, route]
            terms = plan["terms"]
            self.assertEqual([t["ordinal"] for t in terms], list(range(1, 9)))
            self.assertTrue(all(not t["season"] and not t["year"] for t in terms))
            self.assertEqual(sum(t["printed_units"] for t in terms), total)
            self.assertEqual([t["printed_units"] for t in terms],
                             [sum(i["units"][0] for i in t["items"]) for t in terms])

    def test_capstone_and_physics(self):
        variants = list(branches.course_options(self.charts["me", "class_2029"]))
        self.assertEqual(len(variants), 4)
        pairs = Counter()
        for p in variants:
            terms = p["terms"]
            pairs[tuple(t["items"][0]["selected"][0] for t in terms[-2:])] += 1
            physics = terms[2]["items"][4]
            self.assertIn(physics["selected"], [["PHYS 2415", "PHYS 2419"], ["ECE 2200"]])
            self.assertEqual(physics["units"], [4, 4])
        self.assertEqual(pairs, {("MAE 4610", "MAE 4620"): 2, ("MAE 4690", "MAE 4700"): 2})

    def test_systems_substitution(self):
        variants = list(branches.course_options(self.charts["sys", "calc_1"]))
        self.assertEqual(len(variants), 4)
        substitutions = [p["terms"][2]["items"][1] for p in variants]
        self.assertEqual(sum(x["selected"] == ["CS 2100"] for x in substitutions), 2)
        self.assertTrue(all(x["selected_units"] is None for x in substitutions if x["selected"] == ["CS 2100"]))

    def test_mse_precedence(self):
        plan = self.charts["mse", "later_2090"]
        terms = deepcopy(plan["terms"])
        rows = branches.mse_screen(terms, self.rules)
        self.assertEqual(len(rows), 8)
        self.assertFalse(any(r["failures"] or r["unresolved"] for r in rows))
        terms[2]["season"] = "spring"
        rows = branches.mse_screen(terms, self.rules)
        self.assertEqual({r["code"] for r in rows if r["failures"]}, {"MSE 2101", "MSE 3050"})
        transfer = self.charts["mse", "transfer"]["terms"]
        self.assertEqual(sum(bool(x["unresolved"]) for x in branches.mse_screen(transfer, self.rules)), 3)
        self.assertFalse(any(x["unresolved"] for x in branches.mse_screen(transfer, self.rules,
                         known_prior={"APMA 2120", "PHYS 2415"})))

    def test_mse_conditional(self):
        variants = list(branches.mse_transfer_options(self.charts["mse", "transfer"]))
        self.assertEqual(len(variants), 4)
        for v in variants:
            self.assertEqual(sum(len(t["items"]) for t in v["terms"]), 17)
            self.assertTrue(all(t["derived_units"] is None for t in v["terms"]))
            self.assertEqual(Counter(s["shared_slot"] for t in v["terms"] for s in t["items"]
                                     if "shared_slot" in s), {"mse_1": 1, "mse_3": 1})

    def test_bme_scenarios(self):
        p = self.charts["bme", "split_core"]
        self.assertEqual(len(p["terms"]), 10)
        self.assertTrue(all(t["season"] is None for t in p["terms"]))
        base = list(branches.split_core_options(p, self.rules))
        delayed = list(branches.split_core_options(p, self.rules, delay_probability=True))
        self.assertEqual(len(base), 24)
        for a, b in zip(base, delayed, strict=True):
            self.assertEqual(sum(x["derived_units"] for x in a["loads"]), 126)
            self.assertTrue({9, 10}.issubset(a["loads"][3]["source_rows"]))
            self.assertEqual([x["derived_units"]-y["derived_units"] for x, y in zip(a["loads"], b["loads"])],
                             [0, 0, 0, 3, -3, 0, 0, 0])
            rows = [line for block in a["loads"] for line in block["source_rows"]]
            self.assertEqual(len(set(rows)), 39)
        self.assertFalse(any(s["codes"] for t in p["terms"] for s in t["items"] if s["labels"]))

    def test_electrical_and_cs(self):
        ee = self.rules["ee"]
        self.assertEqual(sum(ee["credit_groups"].values()), 128)
        self.assertEqual(ee["prerequisites"]["ECE 2600"]["before_or_concurrent"], ["APMA 2130", "ECE 2700"])
        self.assertIn("CSO 2130", ee["additional_choice"])
        self.assertIn("CS 2130", ee["prerequisites"]["ECE 3430"]["before"])
        self.assertTrue(all(not s["units"] for t in self.charts["ee", "flowchart"]["terms"] for s in t["items"]))
        choices = list(branches.bscs_math(self.rules))
        self.assertEqual(len(choices), 5)
        self.assertTrue(all(not {"APMA 3120", "APMA 3150"}.issubset(x) for x in choices))
        self.assertTrue(self.rules["cs"]["capstone"]["manual_review"])

    def test_wrong_label_and_modified_release(self):
        with self.assertRaises(ValueError):
            source.verify_labels({0: "APMA 3101"}, {"source": "test", "terms": [
                source.term(1, [source.slot(0, "APMA 3100")])]})
        with tempfile.TemporaryDirectory() as tmp:
            target = copytree(records.RELEASE, Path(tmp) / "data")
            p = target / "plans.jsonl"
            p.write_bytes(p.read_bytes().replace(b"APMA 1090", b"APMA 1091"))
            with self.assertRaises(ValueError):
                records.verify(target)
