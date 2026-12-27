"""Regression checks for separation of two public intervals from hypothetical travel."""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import evidence, progress, report


class ChangeoverProgressTests(TestCase):
    def test_only_one_reference_even_though_two_degrees_share_the_pair(self):
        entry, = progress.progress_rows()
        self.assertEqual((entry["school_id"], entry["term"]), ("usc.edu", "2026-fall"))
        self.assertEqual((entry["evidence_type"], entry["status"]), ("real_partial", "reference_only"))
        for key in ("N", "K", "pass_95", "hard_violations"):
            self.assertIsNone(entry[key])
        self.assertEqual(entry["coverage"], dict(
            sample_plan_edition="2026-27", sample_season=None, sample_degree_plans=2, linked_lines=46,
            exact_fall_number_lines=12, distinct_fall_sections=12, printed_gaps_minutes={"Tue": 10, "Thu": 10},
            pending_discussions=4, hypothetical_transfer_and_delay_cases=175,
        ))
        self.assertIn("hypothetical", entry["blocker"])
        self.assertEqual((evidence.ROOT.parents[4] / entry["artifact_path"]), evidence.ROOT / "README.md")

    def test_stale_rows_and_invented_observations_are_rejected(self):
        files = report.files()
        study = json.loads(files["review.json"])
        conditions = files["conditions.csv"]
        changed = conditions.replace(",,,,\n", ",True,,,\n", 1)
        self.assertNotEqual(conditions, changed)
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for name, text in files.items():
                (folder / name).write_text(text, encoding="utf-8")
            (folder / "conditions.csv").write_text(changed, encoding="utf-8")
            with patch.object(evidence, "ROOT", folder), patch.object(report, "files", return_value=files):
                with self.assertRaisesRegex(ValueError, "Stale"):
                    list(progress.progress_rows())
                files["conditions.csv"] = changed
                with self.assertRaisesRegex(ValueError, "Conditional"):
                    list(progress.progress_rows())
                files["conditions.csv"] = conditions
                (folder / "conditions.csv").write_text(conditions, encoding="utf-8")
                files["review.json"] = json.dumps({**study, "co_enrollment": True})
                (folder / "review.json").write_text(files["review.json"], encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Partial"):
                    list(progress.progress_rows())
