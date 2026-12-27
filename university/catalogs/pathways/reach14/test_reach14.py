import csv
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import re
from unittest import TestCase
from unittest.mock import mock_open, patch

from ...model import read_json
from . import audit, coverage as c, decisions as d, reports, review, sourcecheck


class ReleaseAudit(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = read_json(c.baseline.SNAPSHOT)
        cls.now = c.verify()
        cls.rows = d.verify()

    def test_signed_first_pass_and_seven_id_followup_are_distinct(self):
        directory, original, added = d.material()
        self.assertEqual((len(directory), len(original), len(added)), (115, 115, 7))
        self.assertEqual(review.summarize(original.values())["decisions"],
                         {"linked": 105, "unresolved": 9, "excluded": 1})
        first = {pid for pid, r in original.items() if r["decision"] == "linked"}
        final = {pid for pid, r in self.rows.items() if r["references"]}
        self.assertEqual({original[p]["name"] for p in first - final}, {"Mathematical and Statistical Sciences"})
        self.assertEqual({original[p]["name"] for p in final - first}, {"BA/BS and Master of Legal Studies"})
        law, = [self.rows[p] for p in final - first]
        self.assertEqual((law["periods"], law["references"][0]["edition"]), (["historical"], "2018-19"))
        self.assertTrue(all(not any(d.eligible(x) for x in original[pid]["references"]) for pid in added))
        summary = d.summary(self.rows)
        self.assertEqual(summary["status"], {"linked": 105, "unresolved": 8, "excluded": 1, "index_only": 1})
        self.assertEqual([summary[k] for k in ("observations", "rechecks", "urls", "documents",
                                                "credited_references", "credited_urls")],
                         [243, 12, 184, 180, 122, 104])
        with patch.object(d, "seal", return_value="moved"):
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                d.reconstruct()

    def test_denominator_nulls_and_reference_only_scope(self):
        self.assertEqual([self.now["summary"][m]["program_ids"] for m in c.METRICS],
                         [4322, 3069, 1416, 1069, 611])
        self.assertEqual([self.now["summary"][m]["checked_schools"] for m in c.METRICS],
                         [41, 35, 35, 35, 35])
        self.assertEqual([self.now["directory"][m] for m in ("primary", "no_link_in_scope",
                                                              "evidence_without_sample")], [4332, 10, 2906])
        changed = 0
        for old, row in zip(self.before["schools"], self.now["schools"], strict=True):
            changed += old != row
            self.assertEqual({m for m in c.METRICS if old["counts"][m] is None},
                             {m for m in c.METRICS if row["counts"][m] is None})
            for key in ("school_id", "primary", "expanded_unit", "directory_term",
                        "modeled_programs", "tested_programs"):
                self.assertEqual(old[key], row[key])
        self.assertEqual(changed, 12)
        all_progress, added = list(c.progress_rows()), list(d.progress_rows())
        self.assertEqual((len(all_progress), len(added)), (41, 12))
        self.assertTrue(all(r["status"] == "reference_only" and r["evidence_type"] == "real_partial"
                            for r in all_progress + added))

    def test_independent_metric_reconstruction_detects_count_preserving_source_swap(self):
        claims = audit.recount()
        self.assertEqual(len(claims), 194)
        self.assertEqual(claims, d.claims(self.rows))
        metric, pid, url = min(claims)
        changed = claims - {(metric, pid, url)} | {(metric, pid, url + "#different")}
        with patch.object(audit, "recount", return_value=changed):
            with self.assertRaisesRegex(ValueError, "source reconstruction"):
                c.build()
        bad = deepcopy(self.now)
        bad["schools"][0]["modeled_programs"] = 1
        with self.assertRaisesRegex(ValueError, "validation status"):
            audit.reconcile(self.before, bad, claims)

    def test_periods_never_grant_other_sources_credit(self):
        by_period = d.summary(self.rows)["by_period"]
        self.assertEqual({p: [by_period[p][m] for m in c.METRICS] for p in by_period},
                         {"current": [20, 11, 0, 0, 0], "historical": [29, 18, 1, 1, 1],
                          "future": [3, 0, 0, 0, 0], "cohort": [4, 3, 1, 1, 1],
                          "undated": [54, 20, 5, 5, 2]})
        future = [x for r in self.rows.values() for x in r["references"] if x["period"] == "future"]
        self.assertTrue(all(x.get("codes") and x["metrics"] == [c.EVIDENCE] for x in future))
        with self.assertRaisesRegex(ValueError, "future"):
            d.classify(["current", "future"], "linked")

    def test_overlapping_ids_and_one_to_many_evidence(self):
        bsba = {r["name"]: r for r in self.rows.values() if r["school_id"] == "georgetown.edu"}
        self.assertEqual(len({r["references"][0]["url"] for r in bsba.values()}), 1)
        self.assertEqual(bsba["International Business"]["references"][0]["metrics"], [c.EVIDENCE])
        self.assertEqual(bsba["Regional Studies"]["references"][0]["codes"], ["STRT 3260", "STRT 4270"])
        ibe = [r for r in self.rows.values() if r["overlap"] == "umich-ibe"]
        self.assertEqual((len(ibe), len({r["program_id"] for r in ibe}), len({r["name"] for r in ibe})),
                         (2, 2, 1))
        ucsd, = [r for r in self.rows.values() if r["school_id"] == "ucsd.edu"]
        self.assertEqual(len(ucsd["references"]), 8)
        self.assertEqual(len({x["url"] for x in ucsd["references"]}), 8)
        self.assertEqual(d.summary({ucsd["program_id"]: ucsd})["added"][c.EVIDENCE], 1)

    def test_index_only_or_broken_material_never_promoted_by_same_name(self):
        records = {r["name"]: r for r in self.rows.values()}
        self.assertEqual(records["Mathematical and Statistical Sciences"]["status"], "index_only")
        self.assertEqual(records["Business Analytics (BANA-MS)"]["status"], "excluded")
        self.assertEqual(records["Applied Multilingual Studies"]["references"], [])
        self.assertEqual(records["Engineering Physics"]["periods"], ["historical"])
        self.assertEqual(records["Nursing"]["periods"], ["undated"])
        self.assertEqual(records["Nursing"]["references"][0]["metrics"], [c.EVIDENCE])
        self.assertTrue(all(x["via"] in {"reader", "page"} and x["use"] == "evidence"
                            for r in records.values() for x in r["references"]))

    def test_invalid_citations_and_witnesses_fail_closed(self):
        row = next(s for s in self.before["schools"] if s["school_id"] == "usc.edu")
        ref = next(x for r in self.rows.values() if r["name"] == "Dance (BFA)" for x in r["references"])
        for bad in ({"url": "https://usc.edu.example.org/test"}, {"url": "https://usc.edu/auth/login"},
                    {"url": "https://login:secret@usc.edu/path"}, {"via": "http_404"},
                    {"via": "page"}, {"period": "current"}, {"period": "historical", "edition": "2027"},
                    {"codes": [ref["codes"][0]] * 2}, {"sample": ref["sample"][:1] * 2},
                    {"sample": [[1, "fall", "WRONG 1"], [2, "spring", "WRONG 2"]]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                review.validate_reference({**ref, **bad}, "usc.edu", row)
        raw = [r for r in review.read(["georgetown.edu"]).values()]
        with self.assertRaisesRegex(ValueError, "ID"):
            review.validate(raw[:1] * 2, "georgetown.edu", list(self.rows.values()), row)

    def test_every_remaining_id_and_anchor_is_reproducible(self):
        missing = list(csv.DictReader(StringIO(reports.remaining(self.rows))))
        self.assertEqual(len(missing), 10)
        self.assertEqual({x["program_id"] for x in missing},
                         {pid for pid, r in self.rows.items() if not r["references"]})
        anchors = list(csv.DictReader(StringIO(reports.anchors(self.rows))))
        self.assertEqual((len(anchors), len({x["program_id"] for x in anchors})), (41, 7))
        self.assertFalse(any(x["period"] in {"current", "future"} for x in anchors))
        self.assertEqual([x["course"] for x in anchors if x["name"].startswith("Choral Music")],
                         ["MUCO 132a", "MUCO 132b", "MUCO 232a", "MUCO 232b", "MUCD 340", "MUCD 441",
                          "MUCM 440", "MUCO 441"])
        four = {r["name"] for r in self.rows.values() if any(c.FOUR in x["metrics"] for x in r["references"])}
        self.assertEqual(four, {"Urban Technology", "Choral Music (BA)*", "Social Work (BSW)", "Dance (BFA)"})
        markdown = reports.table(self.rows)
        self.assertEqual(len(re.findall(r"\]\(https://", markdown)), 115 + 243)
        self.assertTrue(all(pid.split("/")[-1] in markdown for pid in self.rows))
        with self.assertRaisesRegex(ValueError, "unsafe CSV"):
            reports._csv(("name",), [(" =injected",)])

    def test_recorded_source_bytes_and_json_curriculum_locations(self):
        docs = sourcecheck.inventory(self.rows)
        self.assertEqual(len(docs), 11)
        self.assertEqual(sum(d["observations"] for d in docs.values()), 17)
        self.assertEqual(sum(d["eligible"] for d in docs.values()), 8)
        with patch("builtins.open", mock_open(read_data=b"changed")):
            with self.assertRaisesRegex(ValueError, "bytes differ"):
                sourcecheck.check(Path("changed.html"), documents=docs)
        url, = [doc["url"] for doc in docs.values() if doc["url"].endswith("human-technology-interaction")]
        course_group = [{"text": x + " Units 4"} for x in ("ACAD 217", "ACAD 288")]
        body = [{}] * 9 + [{"primary": {"text": [{"text": "Academy Technology Requirements (12 Units)"}]}},
                           {"items": [{"accordion_content": course_group}]}]

        def example():
            doc = {"props": {"pageProps": {"page": {"data": {"body": body}}}}}
            return ('<script type="application/json">' + json.dumps(doc) + '</script>').encode()

        sourcecheck.html_markers(url, example())
        course_group[1]["text"] = "ACAD 999 Units 4"
        with self.assertRaisesRegex(ValueError, "factual marker"):
            sourcecheck.html_markers(url, example())

    def test_export_is_deterministic_and_requires_a_new_target(self):
        files = c.artifacts(self.now)
        self.assertEqual(set(files), {c.SNAPSHOT, reports.TABLE, reports.OPEN, reports.PLANS})
        for path, text in files.items():
            self.assertEqual(text, path.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                c.write_new(path, text)
        options = {"--out": c.SNAPSHOT, "--evidence": reports.TABLE,
                   "--remaining": reports.OPEN, "--anchors": reports.PLANS}
        for arg, path in options.items():
            with patch("sys.argv", ["coverage", arg, "new-output"]), patch.object(c, "build", return_value=self.now), \
                    patch.object(c, "write_new") as writer:
                c.main()
                writer.assert_called_once_with(Path("new-output"), files[path])


class PriorReleaseReplay(TestCase):
    def test_full_complement_and_per_url_join(self):
        self.assertEqual(c.replay(c.verify()), 194)

    def test_previous_editions_and_unknown_metric_survive(self):
        old, = c.query("cmu.edu", title="Chinese", period="historical")
        self.assertEqual(old["edition_sources"][0]["basis"], "historical_major")
        self.assertFalse(old["review"])
        self.assertTrue(all(r["sources"] is None and r["edition_sources"] is None
                            for r in c.query("bu.edu", metric=c.YEAR)))
        with self.assertRaises(ValueError):
            list(c.query("usc.edu", period="guess"))

    def test_new_edition_filters_use_source_not_program(self):
        self.assertEqual(len(list(c.query("usc.edu", reviewed_only=True))), 38)
        self.assertEqual(len(list(c.query("usc.edu", added_only=True))), 37)
        history, = c.query("usc.edu", title="Animation and Digital Arts", period="historical")
        self.assertEqual(len(history["sources"]), 1)
        self.assertEqual(history["edition_sources"][0]["edition"], "2021-fall")
        self.assertFalse(list(c.query("usc.edu", title="Animation and Digital Arts",
                                      metric=c.NAMED, period="undated")))
        self.assertEqual(len(list(c.query("illinois.edu", period="future", added_only=True))), 3)
        self.assertFalse(list(c.query("illinois.edu", period="future", metric=c.NAMED, added_only=True)))
        open_row, = c.query("cmu.edu", title="Applied Multilingual Studies", reviewed_only=True)
        self.assertEqual((open_row["scope"], open_row["sources"]), ("unresolved", []))
        self.assertFalse(list(c.query("cmu.edu", title="Applied Multilingual Studies", added_only=True)))
