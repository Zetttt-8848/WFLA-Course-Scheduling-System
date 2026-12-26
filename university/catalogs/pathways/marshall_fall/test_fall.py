"""Fast offline release and independent counting tests. Deeper checks are explicit CLI commands."""
import itertools
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from . import records, search, audit


class MarshallFall(unittest.TestCase):
    def test_release(self):
        report = records.verify()
        proof = audit.verify()
        self.assertEqual((report["plans"], report["program_ids"], report["fall_columns"]), (7, 5, 25))
        self.assertEqual((report["trials"], report["frontier_witnesses"]), (66, 65))
        self.assertEqual(proof["trials_with_all_slots"], 46)
        self.assertEqual(report["scopes"]["literal_0"]["all"]["states"],
                         {"nonoverlap": 18, "unrepresented": 7})
        self.assertEqual(report["scopes"]["literal_0"]["entry"]["with_an_icon_free_pattern"], 0)
        self.assertEqual(report["scopes"]["literal_0"]["all"]["no_outside_and_has_a_pattern"], 6)

    def test_accounting_pair(self):
        row = audit.verify()["accounting"]
        self.assertEqual([row["cases"][str(i)]["nonoverlap"] for i in (0, 10, 11, 15)], [18, 18, 0, 0])
        self.assertEqual(row["slots"], [2, 3])
        self.assertEqual([s["section"] for s in row["clocks"]], ["14058", "14064", "14065"])
        counts = []
        for mode in ("literal", "x_suffix_review"):
            for gap in (0, 15):
                case, = (v for v in records.compare(mode=mode, gap=gap) if v["id"] == "marshall-4-1-y3")
                counts.append(None if case["trial"] is None else case["trial"]["without_overlap"])
        self.assertEqual(counts, [None, None, 146, 0])

    def test_freshman_bundle(self):
        for gap, product, count, lower_bound in ((0, 21555072, 3342561, 0), (15, 20575296, 590133, 50)):
            case, = (v for v in records.compare(gap=gap) if v["id"] == "marshall-5-1-y1")
            t = case["trial"]
            self.assertEqual((t["product"], t["without_overlap"]), (product, count))
            self.assertEqual(t["bounds"][2][0], lower_bound)
            self.assertFalse(case["outside"])
            self.assertFalse(t["without_overlap_or_badge"])
            self.assertTrue(all(len(v["selection"]) == 4 for v in t["frontier"]))

    def test_ambiguous_timing(self):
        for mode, lower in (("literal", 180), ("exclude_disputed_internship", 0)):
            case, = (v for v in records.compare(mode=mode) if v["id"] == "marshall-5-1-y2")
            self.assertEqual(case["trial"]["bounds"][2][0], lower)
            self.assertTrue(case["internship_warning"])
            self.assertEqual(len(case["accepted"]), 4)
            self.assertEqual(len(case["sizes"]), 4 if lower else 3)
        with self.assertRaises(ValueError):
            list(records.compare(gap=10))

    def test_closed_inputs(self):
        with tempfile.TemporaryDirectory() as parent:
            p = Path(parent) / "snapshot"
            shutil.copytree(records.RELEASE, p)
            f = p / "cases.jsonl"
            f.write_bytes(f.read_bytes().replace(b'"gap":0', b'"gap":1', 1))
            with self.assertRaises(ValueError):
                records.verify(p)
            with self.assertRaises(ValueError):
                records.publish(p)

    def test_overlapping_domains_are_rejected(self):
        a = SimpleNamespace(course="A", ids=("1",))
        for b in (SimpleNamespace(course="B", ids=("1",)), SimpleNamespace(course="A", ids=("2",))):
            with self.assertRaises(ValueError):
                search.check_disjoint({1: [a], 2: [b]})

    def test_multiple_days_in_section(self):
        row = {"fixed": True, "intervals": [{"days": "MW", "start": "08:55", "end": "09:50"},
                                            {"days": "M", "start": "16:30", "end": "17:10"}]}
        self.assertEqual(search.costs(search.fall.mask(row)), (495, 400, 20))
        self.assertEqual(search.interval_cost([row]), (495, 400, 20))
        with self.assertRaises(ValueError):
            search.interval_cost([row, row])

    def test_weights_and_pareto_by_direct_product(self):
        # Equal clocks can have different D-clearance markings. Keep multiplicities and a clear witness.
        times = {"A": [("M", "08:30", "09:30", True), ("M", "08:30", "09:30", False),
                       ("T", "09:00", "10:00", True)],
                 "B": [("M", "09:40", "10:40", False), ("T", "09:30", "10:30", True)],
                 "C": [("T", "16:20", "17:20", False), ("M", "10:50", "11:50", True)]}
        rows = {}
        for code, parts in times.items():
            rows[code] = {code+str(j): {"section": code+str(j), "component": "Lecture", "units_min": 4,
                                       "units_max": 4, "fixed": True, "identity_conflict": False,
                                       "intervals": [{"days": day, "start": x, "end": y}], "clearance_icon": badge}
                          for j, (day, x, y, badge) in enumerate(parts)}
        for gap in (0, 10, 11, 15):
            domains = {k: [SimpleNamespace(course=k, ids=(v,), busy=search.fall.mask(r, gap))
                           for v, r in opts.items()] for k, opts in rows.items()}
            result = search.enumerate_times(domains, rows, gap)
            self.assertEqual((result["product"], result["compressed_product"]), (12, 8))
            counts, clean = Counter(), Counter()
            for selection in itertools.product(*(group.values() for group in rows.values())):
                if any(audit.clash(audit._times(a), audit._times(b), gap) for a, b in itertools.combinations(selection, 2)):
                    continue
                cost = search.interval_cost(selection)
                counts[cost] += 1
                clean[cost] += int(not any(r["clearance_icon"] for r in selection))
            expected = sorted(c for c in counts if not any(d != c and all(y <= x for y, x in zip(d, c))
                                                            for d in counts))
            direct = (sum(counts.values()), sum(clean.values()))
            independent = audit.count([list(audit.pool(k, list(opts.values()), 4, gap)) for k, opts in rows.items()], gap)
            self.assertEqual(direct, independent)
            self.assertEqual((result["without_overlap"], result["without_overlap_or_badge"]), direct)
            self.assertEqual([tuple(v["cost"]) for v in result["frontier"]], expected)
            for point in result["frontier"]:
                key = tuple(point["cost"])
                self.assertEqual((point["combinations"], point["no_badge"]), (counts[key], clean[key]))
                selected = [rows[k][i] for _, k, ids in point["selection"] for i in ids]
                self.assertEqual(key, search.interval_cost(selected))
                self.assertEqual(clean[key] > 0, not any(s["clearance_icon"] for s in selected))


if __name__ == "__main__":
    unittest.main()
