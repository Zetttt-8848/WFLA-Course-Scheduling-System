"""Independent release checks, including attempts to manufacture current or undergraduate claims."""
from __future__ import annotations

from copy import deepcopy
import csv
from pathlib import Path
import tempfile
import unittest

from ...model import read_json
from . import audit, coverage as c, progress_rows, raw, records


class TestRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.verify()
        cls.before = read_json(c.baseline.SNAPSHOT)
        cls.items, cls.refs = records.read()

    def test_denominator_and_coverage(self):
        self.assertEqual(self.data["directory"]["primary"], 4332)
        self.assertEqual(self.data["directory"]["expanded_unit"], 4178)
        self.assertEqual(self.data["directory"]["no_link_in_scope"], 5)
        self.assertEqual(self.data["directory"]["evidence_without_sample"], 2908)
        self.assertEqual([self.data["summary"][m]["program_ids"] for m in c.METRICS],
                         [4327, 3074, 1419, 1072, 612])
        self.assertEqual([self.data["summary"][m]["checked_schools"] for m in c.METRICS],
                         [41, 35, 35, 35, 35])
        old = {r["school_id"]: r for r in self.before["schools"]}
        changed = {s["school_id"] for s in self.data["schools"] if s["counts"] != old[s["school_id"]]["counts"]}
        self.assertEqual(changed, {"cmu.edu", "upenn.edu"})

    def test_all_4332_ids(self):
        self.assertEqual(c.replay(self.data), {"admissions_ids": 4332, "open_ids": 5, "new_claims": 15})

    def test_strict_period_filters(self):
        self.assertFalse(list(c.query("cmu.edu", reviewed_only=True, period="current")))
        historical = list(c.query("cmu.edu", added_only=True, period="historical"))
        self.assertEqual(len(historical), 3)
        self.assertEqual({r["edition_sources"][0]["edition"] for r in historical}, {"2025-26", "2008-10"})
        current, = c.query("upenn.edu", reviewed_only=True, period="current")
        self.assertEqual(current["edition_sources"][0]["edition"], "2026-27")
        self.assertFalse(list(c.query("upenn.edu", period="current", metric=c.SAMPLE, added_only=True)))
        only, = c.query("cmu.edu", added_only=True, metric=c.FOUR, period="historical")
        self.assertEqual(only["name"], "Mathematical and Statistical Sciences")
        with self.assertRaises(ValueError):
            list(c.query("cmu.edu", period="undocumented"))

    def test_preserve_prior_edition_sources(self):
        old, = c.baseline.query("cmu.edu", title="Chinese", period="historical")
        new, = c.query("cmu.edu", title="Chinese", period="historical")
        self.assertEqual(new["edition_sources"], old["edition_sources"])
        self.assertEqual(new["sources"], old["sources"])

    def test_separate_reviews_from_formal_acceptance(self):
        rows = list(progress_rows())
        self.assertEqual(len(rows), 5)
        self.assertEqual(sum(r["coverage"]["reviewed"] for r in rows), 9)
        self.assertEqual(len(list(c.progress_rows())), 41)
        for r in rows + list(c.progress_rows()):
            self.assertEqual((r["status"], r["evidence_type"]), ("reference_only", "real_partial"))
            for field in ("N", "K", "hard_violations", "pass_95"):
                self.assertIsNone(r.get(field))

    def test_no_duplicate_or_graduate_credit(self):
        for school, n in (("illinois.edu", 3), ("emory.edu", 1), ("cornell.edu", 1)):
            entries = list(c.query(school, reviewed_only=True))
            self.assertEqual(len(entries), n)
            self.assertTrue(all(not r["sources"] and r["exclusion"] for r in entries))
        with (c.ROOT / "review.csv").open(encoding="utf-8", newline="") as f:
            reviewed = list(csv.DictReader(f))
        with (c.ROOT / "remaining.csv").open(encoding="utf-8", newline="") as f:
            remaining = list(csv.DictReader(f))
        self.assertEqual({r["program_id"] for r in reviewed}, set(self.items))
        self.assertEqual({r["program_id"] for r in remaining},
                         {r["program_id"] for r in reviewed if not r["credit_url"]})
        self.assertEqual(len(remaining), 5)

    def test_sample_geometry_and_penn_load_totals(self):
        with (c.ROOT / "terms.csv").open(encoding="utf-8", newline="") as f:
            terms = list(csv.DictReader(f))
        self.assertEqual(len(terms), 28)
        self.assertEqual(len({(t["program_id"], t["year"], t["term"]) for t in terms}), 28)
        self.assertEqual(sum(bool(t["selected_code"]) for t in terms), 13)
        self.assertEqual(sum(float(t["load_cu"] or 0) for t in terms), 34)
        self.assertTrue(all(not t["selected_code"] for t in terms if t["period"] == "current"))

    def test_reject_unsupported_evidence(self):
        for key, mutate in (
                ("cmu08", lambda r: r.update(decision="current")),
                ("cmu25history", lambda r: r["plan"]["terms"].__setitem__(2, "79-200")),
                ("cmu25ams", lambda r: r["rules"].update(major_units=[54, 57])),
                ("penn", lambda r: r["plan"].update(kind="sample")),
                (None, lambda r: r.update(codes=["99-999", "99-998"]))):
            altered = deepcopy(self.items)
            mutate(next(r for r in altered.values() if r["primary"] == key))
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.recount(altered, self.refs)
        altered = deepcopy(self.items)
        altered.pop(next(pid for pid in altered if pid.startswith("cornell.edu/")))
        with self.assertRaises(ValueError):
            audit.recount(altered, self.refs)

    def test_reject_tampered_sources(self):
        altered = deepcopy(self.refs)
        altered["cmu08"]["edition"] = "2026-27"
        with self.assertRaises(ValueError):
            audit.recount(self.items, altered)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(ValueError):
                raw.check_files(path, self.refs)
            first = next(iter(self.refs))
            (path / (first + ".pdf")).write_bytes(b"?" * self.refs[first]["size"])
            with self.assertRaises(ValueError):
                raw.check_files(path, self.refs)

    def test_canary_denominator_and_fabricated_success(self):
        for key in ("primary", "no_link_in_scope"):
            data = deepcopy(self.data)
            data["directory"][key] -= 1
            with self.assertRaises(ValueError):
                audit.reconcile(self.before, data, set(records.support()))
        changed = deepcopy(self.data)
        changed["schools"][0]["counts"]["evidence"] += 1
        with self.assertRaises(ValueError):
            audit.reconcile(self.before, changed, set(records.support()))
