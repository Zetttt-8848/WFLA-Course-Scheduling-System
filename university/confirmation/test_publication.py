"""Exercise every recorded action without repeating stochastic or timed optimization."""
from base64 import b64decode, b64encode
from copy import deepcopy
from pathlib import Path
import json
import unittest

from tempfile import TemporaryDirectory
from ..campus.schema import Invalid
from .exercise_table import table
from .publication import ARCHIVE, TABLE, contents, exercise, progress_rows


class SyntheticRelease(unittest.TestCase):
    def test_reconstruct_and_compare_all_actions(self):
        bundle, report = contents(full=True)
        self.assertEqual(table(bundle, report), TABLE.read_text("utf8"))
        self.assertIsNone(report["pass_95"])
        self.assertEqual(len(report["unverified"]),22)
        self.assertEqual(sum(not report["choices"][u]["threshold_met"] for u in report["required"]),14)
        self.assertEqual(sum(not a.get("within_change_limit",True)
                             for a in report["choices"].values()),5)
        rows = list(progress_rows())
        self.assertEqual(len(rows),71)
        self.assertTrue(all(r["pass_95"] is None and r["evidence_type"] == "synthetic" for r in rows))
        self.assertEqual(len({(r["scenario_id"],r["run_id"]) for r in rows}),71)
        new = report["choices"]["demand_surge.medium"]
        self.assertTrue(new["threshold_met"])
        self.assertEqual((new["K"],new["N"],new["new_K"],new["new_N"]),(100,105,0,5))
        self.assertIsNone(new["recovery_rate"])
        self.assertEqual(report["choices"]["travel_delay.light"]["recovered"],40)
        self.assertFalse(any(v["both_primary_improved"] for v in report["comparisons"].values()))
        self.assertEqual(report["comparisons"]["coverage/balanced"]["instructor"]
                         ["paired"]["peak"]["worse"], 1)

    def test_changed_evidence_or_role_cannot_be_exported(self):
        bundle, report = contents()
        for mode in ("remove", "change", "promote"):
            candidate = deepcopy(bundle)
            if mode == "remove":
                candidate["trial"]["actions"].pop()
            elif mode == "change":
                candidate["doc"]["students"].pop()
            else:
                candidate["study"]["channel"] = "confirmation"
            with self.assertRaises(Invalid):
                exercise(candidate,report)
        report["choices"]["normal"]["pass_95"] = True
        with self.assertRaises(Invalid):
            exercise(bundle,report)

    def test_compression_and_label_guards(self):
        data = json.loads(ARCHIVE.read_bytes())
        encoded = b64decode(data["json_zlib_base64"])
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "trial.json"
            for fields in (dict(pass_95=True), dict(size=10**10), dict(size=data["size"]-1),
                           dict(json_zlib_base64=b64encode(encoded + encoded).decode()),
                           dict(json_zlib_base64=b64encode(encoded[:-7]).decode())):
                target.write_text(json.dumps({**data, **fields}), encoding="utf8")
                with self.assertRaises(Invalid):
                    contents(target)
