import tempfile
import unittest
from collections import Counter
from itertools import product
from pathlib import Path
from shutil import copy

from . import announcement as a, records as r, rules, samples


class RegistrationLimits(unittest.TestCase):
    def test_seal_and_shared_pages(self):
        report = r.verify()
        self.assertEqual((report["directory_ids"], report["pages"], report["tracks"]), (38, 37, 26))
        cs = [p for p in r.programs() if p["name"] == "Computer Science"]
        self.assertEqual(len({p["program_id"] for p in cs}), 2)
        self.assertEqual(len({p["source"] for p in cs}), 1)
        self.assertLess(cs[0]["panel"][1], cs[1]["panel"][0])
        self.assertEqual([p["name"] for p in r.programs() if p["panel"][1] is None],
                         ["Spanish and Portuguese"])

    def test_crlf_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            p = out / r.FIELDS
            p.write_bytes((r.RELEASE / r.FIELDS).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            copy(r.RELEASE / "coverage.json", out)
            self.assertEqual(r.verify(out)["directory_ids"], 38)
            p.write_bytes(p.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                r.verify(out)

    def test_replay_and_suppression(self):
        raw = "\n".join([
            f"Computer Science | Undergraduate Announcement ({rules.COS_URL})",
            "# Undergraduate Announcement 2026 - 2027", "L56: A.B.", "L57: ### Program of Study",
            "L58: COS 216 and 220", "L59: Offering type", "L60: B.S.E.",
            "L61: ### Program of Study", "L62: COS 300-level courses",
            "L63: Contact address contact@example.invalid COS 112", "L64: COS 211 or 212", "L65: ## Faculty",
        ])
        data = a.from_text(raw, a.BSE, "Computer Science", 60)
        self.assertEqual(data["fields"][-1][3:5], [["COS 211"], ["COS 212"]])
        self.assertFalse(any(f[3] for f in data["fields"][:-1]))
        self.assertNotIn("@", str(data))
        self.assertEqual((data["start"], data["end"]), (60, 65))

    def test_level_and_ellipsis(self):
        self.assertEqual(a.labels("MAT 202/204/217 or MAT 201 and COS 300-level courses."),
                         (["MAT 202", "MAT 201"], ["MAT 204", "MAT 217"]))
        self.assertEqual(a.labels("COS 498A-499A"), ([], []))
        self.assertEqual(a.labels("ECO 396 and ECO 398."), (["ECO 396", "ECO 398"], []))

    def test_template_identity(self):
        by_metric = {}
        for metric, pid, _ in r.support():
            by_metric.setdefault(metric, set()).add(pid)
        self.assertEqual({k: len(v) for k, v in by_metric.items()},
                         {"evidence": 38, "named_list": 36, "sample": 4,
                          "sample_with_year_code": 4, "sample_with_four_year_codes": 2})
        for p in r.load_paths():
            if p["name"] == samples.ECE:
                self.assertTrue(all(t["season"] is None for t in p["terms"]))
                self.assertFalse(list(r.term_options(p, 1, "Fall")))
            if p["name"] == samples.CBE:
                self.assertEqual([len(t["items"]) for t in p["terms"]], [4, 5, 5, 5, 5, 4, 4, 4])
            if p["name"] == "Physics":
                with self.assertRaises(ValueError):
                    list(r.term_options(p, 1, "Fall"))

    def test_alternatives_and_coupling(self):
        for path in r.load_paths():
            if path["name"] != samples.MAE:
                continue
            if path["variant"].startswith("standard"):
                self.assertEqual(len(list(r.paired_options(path, 2))), 2)
                self.assertTrue(all(len(t["items"]) == 5 for t in path["terms"]))
            else:
                pairs = list(r.paired_options(path, 4))
                self.assertEqual([(f[-1], s[-1]) for f, s in pairs],
                                 [("MAE 498", "MAE 499"), ("MAE 498G", "MAE 499G")])
                self.assertFalse(list(r.paired_options(path, 3)))

    def test_eco_alternatives(self):
        entries = set(rules.eco_entrance())
        self.assertEqual(Counter(map(len, entries)), {4: 8, 5: 4})
        self.assertTrue(all(("POL 345" in x) == ("POL 346" in x) for x in entries))
        self.assertEqual(len(set(rules.eco_core())), 8)

    def test_planned_labels_against_cartesian_product(self):
        planned = rules.planned()[1]
        terms = {t: {r["code"] for r in planned if r["term"] == t} for t in rules.TERMS}
        placements = Counter()
        groups = list(rules.cs_crosswalk())
        for term_combo in product(rules.TERMS, repeat=4):
            for row in groups:
                if all(c in terms[t] for t, c in zip(term_combo, row["codes"])):
                    self.assertIn(term_combo, row["placements"])
                    placements[term_combo.count("Fall 2026")] += 1
        self.assertEqual([placements[i] for i in range(5)], [36, 138, 190, 112, 24])
        self.assertEqual(sum(map(lambda x: len(x["placements"]), groups)), sum(placements.values()))
        self.assertEqual((len(groups), sum(not x["missing"] for x in groups)), (700, 320))
        self.assertEqual(rules.comparison()["with_alternatives"]["choices_with_two_each"], 180)
