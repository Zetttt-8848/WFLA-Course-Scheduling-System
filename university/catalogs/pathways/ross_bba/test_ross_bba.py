"""Offline invariants for the Ann Arbor Ross BBA registration brief."""
from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree
import re

from . import audit, changes, evidence, plans, prerequisites, progress, report, scope, winter


class RossEvidenceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = evidence.load()
        cls.pairs = cls.inputs.pairs

    def test_guide_drift_and_line_endings(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in evidence.SEAL:
                original = (evidence.ROOT / name).read_text("utf-8")
                (folder / name).write_bytes(original.replace("\n","\r\n").encode())
            self.assertEqual(evidence.load(folder),self.inputs)
            target = folder / "crosswalk.csv"
            target.write_bytes(target.read_bytes().replace(b"001",b"002"))
            with self.assertRaisesRegex(ValueError, "Changed Ross"):
                evidence.load(folder)

    def test_every_transition(self):
        summary, rows = changes.review(self.pairs)
        audit.audit_changes(self.inputs,summary,rows,changes.classify)
        self.assertEqual(summary["transition_categories"], {
            "bcom_only_request":18, "acc_still_affected":18, "unchanged":36,
            "both_request":576, "unlisted_link":5184})
        rows[0]["actual_swap"] = True
        with self.assertRaisesRegex(ValueError, "actual offer"):
            audit.audit_changes(self.inputs,summary,rows,changes.classify)

    def test_conflict_scope_changes_the_lower_bound(self):
        for acc,bcom in self.pairs:
            one = changes.screen(self.pairs,(acc,bcom),"bcom_only")
            two = changes.screen(self.pairs,(acc,bcom),"acc_involved")
            self.assertEqual(abs(int(one["alternate_bcom"])-int(bcom)),9)
            self.assertEqual((one["section_change_lower_bound"],two["section_change_lower_bound"]),(1,2))
            self.assertIsNone(two["alternate_bcom"])
            self.assertIsNone(one["actual_swap"])
            self.assertIsNone(two["pass_95"])

    def test_bad_starts(self):
        for pair in [("1","009"),("1","1"),("0","001"),(1,1)]:
            with self.assertRaises(ValueError):
                changes.screen(self.pairs,pair,"bcom_only")
        with self.assertRaises(ValueError):
            changes.screen(self.pairs,("1","001"),"unspecified")

    def test_sophomore_pair_never_promises_an_unverified_link(self):
        self.assertEqual(changes.sophomore_request(accounting_changes=True,strategy_changes=False),"incomplete_pair")
        self.assertEqual(changes.sophomore_request(accounting_changes=True,strategy_changes=True),
                         "pair_identity_unverified")
        self.assertIsNone(self.inputs.sources["winter_2027"]["sophomore_section_crosswalk"])

    def test_independent_distribution_and_credit_versions(self):
        summaries, contrast, rows = plans.review(self.inputs)
        audit.audit_plans(summaries,contrast,rows)
        self.assertEqual([r["position_projection"]["windows_only"] for r in summaries],[256,512,512,512])
        self.assertEqual(summaries[1]["winter_2027_exchange_sensitivity"]["windows_only"],189)
        self.assertEqual([r["named_fixed_credits"] for r in summaries],[31.5,32.5,32.5,32.5])
        self.assertEqual(contrast["missing_from_overview_table"],["ACC 301"])
        self.assertEqual((contrast["overview_named_sum"],contrast["overview_heading"]),(29.5,35.5))
        summaries[-1]["position_projection"]["petition_level_from_core_alone"] = 0
        with self.assertRaisesRegex(ValueError,"threshold"):
            audit.audit_plans(summaries,contrast,rows)

    def test_floating_window_never_borrows_future_exceptions(self):
        oldest, junior, _, latest = self.inputs.sources["direct_entry"]
        codes = ["BE 300","FIN 300","MKT 300","TO 300"]
        with self.assertRaises(ValueError):
            list(plans.floating_assignments(latest,codes,junior_winter_abroad=True))
        for item in plans.floating_assignments(oldest,codes):
            self.assertNotIn("2F",item.values())
        for item in plans.floating_assignments(junior,codes,junior_winter_abroad=True):
            self.assertNotIn("3W",item.values())
            self.assertLessEqual(list(item.values()).count("2F"),1)

    def test_unknown_grade_flags_and_variants(self):
        read = prerequisites.catalog_predicate
        for key in prerequisites.RULES:
            self.assertIsNone(read(key,{}))
            self.assertFalse(read(key,{k:False for k in prerequisites.TOKENS}))
        self.assertIsNone(read("fy_and_bba100_or_transfer",dict(fy=True,ba100=True,bba_transfer=False)))
        self.assertTrue(read("fy_and_bba100_or_transfer",dict(fy=True,bba_transfer=True)))
        self.assertIsNone(read("fy_and_sophomore_core",dict(fy=True,sophomore_fall=True)))
        self.assertTrue(read("floating",dict(bba_third=True,ba200=True)))
        self.assertTrue(read("floating",dict(bba_second=True,fy=True,ba100=True)))
        self.assertTrue(read("floating",dict(fy=True,bba_transfer=True)))
        for invalid in [{"unknown":True},{"fy":1},{"bba_first":True,"bba_second":True}]:
            with self.assertRaises(ValueError):
                read("floating",invalid)

    def test_read_only_replication(self):
        summary = report.verify()
        entry, = progress.progress_rows()
        self.assertEqual((entry["status"],entry["evidence_type"]),("reference_only","real_partial"))
        for field in ("K","N","pass_95","hard_violations"):
            self.assertIsNone(entry[field])
            self.assertIsNone(summary[field])
        rows = list(csv.DictReader(StringIO(report.files()["year_check.csv"])))
        self.assertEqual(len(rows),12)
        self.assertTrue(all(r["actual_eligible_students"] == r["meeting_times"] == r["available_seats"] == ""
                            for r in rows))
        with self.assertRaisesRegex(ValueError,"Unsafe"):
            report._csv([{"field":"=test"}])

    def test_admission_route_and_reserved_sections_are_separate(self):
        info = scope.registration(self.inputs)
        self.assertEqual(info["math_115"]["common_numbers"], [])
        self.assertEqual(info["math_115"]["first_year_bba"],["234","245","265","285"])
        self.assertIsNone(info["math_115"]["bba_meetings"])
        self.assertIsNone(info["completed_registrations"])
        with patch.dict(scope.MATH,{"csp":("234",)}), self.assertRaisesRegex(ValueError,"pool"):
            scope.registration(self.inputs)

    def test_ordinary_review_and_petition_thresholds(self):
        policy = self.inputs.sources["limits_2026"]
        for credit,first,expected in [
            (11.5,True,"below_full_time"),(12,True,"within_ordinary_credit_band"),
            (18,False,"within_ordinary_credit_band"),(18.5,True,"first_full_term_no_increase"),
            (19.5,False,"advisor_review"),(20,False,"advisor_review_and_committee_petition")
        ]:
            self.assertEqual(scope.credit_screen(policy,credit,first_full_term=first),expected)
        for invalid in (True,-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                scope.credit_screen(policy,invalid,first_full_term=True)

    def test_academic_calendar_has_six_views_of_fifty_five_dates(self):
        rows = winter.templates()
        self.assertEqual((len(rows), len({r["meeting_date"] for r in rows})),(110,55))
        for pattern in ("MW","TR"):
            views = {key:[r["meeting_date"] for r in rows if r["period"] == key and r["pattern"] == pattern]
                     for key in ("first","second","full")}
            self.assertEqual(views["first"]+views["second"],views["full"])
        self.assertTrue(all(r["assigned_section"] is r["confirmed_meeting"] is None for r in rows))
        with patch.dict(winter.PUBLISHED,{"first_TR":[114]}), self.assertRaisesRegex(ValueError,"calendar"):
            winter.templates()

    def test_exam_times_are_local_conditional_candidates(self):
        periods = {r["course"]:r for r in winter.special(self.inputs)}
        self.assertEqual(len(periods),7)
        self.assertNotIn("BCOM 250",periods)
        self.assertEqual(periods["TO 300"]["possible_label"],"W27(B)")
        self.assertEqual(periods["ACC 300"]["day"],"2027-04-29")
        self.assertTrue(all(not r["permission_to_change"] and not r["actual_assignment"]
                            and r["possible_label"] != "W27(A)" for r in periods.values()))
        self.assertEqual(len(winter.notes()["excluded_regular_rows"]),3)

    def test_diagram_and_public_links(self):
        root = ElementTree.fromstring(report.files()["pairs.svg"])
        labels = [e.text for e in root.iter("{http://www.w3.org/2000/svg}text")]
        self.assertEqual([s for s in labels if s.isdigit() and len(s) == 3],[b for _,b in self.pairs])
        self.assertFalse(any(e.tag.endswith(("script","a","image")) for e in root.iter()))
        readme = (evidence.ROOT / "README.md").read_text("utf-8")
        refs = re.findall(r"\]\(([^()]+)\)",readme)
        self.assertIn(winter.FINALS,refs)
        self.assertIn(scope.CSP,refs)
        self.assertIn("18 × 162 × 2",readme)
        for ref in refs:
            if "://" in ref:
                uri = urlsplit(ref)
                self.assertEqual(uri.scheme,"https")
                self.assertIn(uri.netloc,{"rossweb.bus.umich.edu","ro.umich.edu","lsa.umich.edu"})
            else:
                self.assertTrue((evidence.ROOT / ref).is_file(),ref)
