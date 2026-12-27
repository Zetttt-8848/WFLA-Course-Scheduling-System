"""Offline source tests use a tiny constructed page, free of university prose."""
from __future__ import annotations

from copy import deepcopy
import csv
import io
import json
import re
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from ...model import digest, read_json
from . import audit, chart, coverage, decisions, fall, ordinal, reports, usc


def fixture():
    """Keep only the structural labels, the eight number anchors and reported totals."""
    sample = usc.verify()
    blocks = {}

    def block(n, name, edited, **fields):
        blocks[name] = dict(name=name, order=n, lastEdit=edited, content=fields)

    block(1, "who-is-program-for", "", richText="128 units. Auxiliary option, optional 131 units.")
    block(2, "curriculum-head", sample["heading_edited"], richText="2026-2027 Academic Year")
    rows = []
    for record in sample["terms"]:
        year, semester = (usc.ORDINALS[record[k] - 1] for k in ("year", "semester"))
        title = f"YEAR {year}, SEMESTER {semester} (TOTAL UNITS: {record['units']})"
        # Artificial one-unit placeholders exercise line counting, never actual course assignments.
        n = record["line_count"] - 1
        example = (f'<p>{record["example_number"]} <a href="{record["course_url"]}">Example</a> '
                   f'({record["units"] - n} units)</p>')
        rows.append(dict(title=title, content=example + "<p>Placeholder (1 unit)</p>" * n))
    block(3, "curriculum-track", sample["sample_edited"], title="128-UNIT SAMPLE CURRICULUM", rows=rows)
    block(4, "curriculum-footer", "", richText="USC Catalogue rules supersede this illustration.")
    block(5, "requirements-accordian", sample["requirements_edited"], rows=[
        dict(title="CORE REQUIREMENTS", content="ARCH 104 and ARCH 108"),
        dict(title="REQUIREMENTS FOR BACHELOR OF SCIENCE IN ARCHITECTURE + INVENTIVE TECHNOLOGIES",
             content="128 units. 74 units core seminars and major electives, 48 units General Education, "
                     "6 units free electives."),
        dict(title="ALLOCATION OF ELECTIVE UNITS", content="9 units")])
    return dict(title=usc.TITLE, blocks=blocks)


def encode_object(page):
    value = json.dumps({usc.KEY: page}, ensure_ascii=False, separators=(",", ":"))
    raw = value.replace("&", "&a;").replace("'", "&s;").replace('"', "&q;").replace("<", "&l;").replace(">", "&g;")
    doc = '<script type="application/json" id="usc-arch-state">' + raw + "</script>"
    # Compare actual compact serialization, including the brackets around the selected object.
    return doc.encode(), digest(json.dumps(page, ensure_ascii=False, separators=(",", ":")).encode())


class PageTests(unittest.TestCase):
    def test_angular_section_and_code_anchors(self):
        simulated = fixture()
        simulated["test"] = "Don't swap A & B <example>."
        html, sha = encode_object(simulated)
        with patch.object(usc, "PAGE_OBJECT", sha):
            self.assertEqual(usc.compare(io.BytesIO(html)), sha)
            # A key split across the 256 KiB buffer boundary must still resolve.
            padding = b"x" * (256 * 1024 - html.index(usc.KEY.encode()) - 7)
            self.assertEqual(usc.compare(io.BytesIO(padding + html)), sha)
        with self.assertRaisesRegex(ValueError, "outside the selected facts"):
            usc.compare(io.BytesIO(html))

    def test_other_scripts_or_programs_cannot_stand_in(self):
        body, _ = encode_object(fixture())
        for change in (body.replace(b"usc-arch-state", b"unrelated"),
                       body.replace(usc.KEY.encode(), b"similar-program"),
                       body.replace(b"application/json", b"text/javascript"),
                       body.replace(usc.TITLE.encode(), b"Other School")):
            with self.assertRaises(ValueError):
                usc.object_from_page(io.BytesIO(change))

    def test_edition_is_from_heading_not_edit_date(self):
        page = fixture()
        page["blocks"]["curriculum-head"]["content"]["richText"] = "2025-2026 Academic Year"
        with self.assertRaisesRegex(ValueError, "edition"):
            usc.extract(page)
        page = fixture()
        page["blocks"]["curriculum-footer"]["content"]["richText"] = "An example"
        with self.assertRaisesRegex(ValueError, "authority"):
            usc.extract(page)
        page = fixture()
        page["blocks"]["requirements-accordian"]["content"]["rows"][0]["content"] = "ARCH 1040 and ARCH 108"
        with self.assertRaisesRegex(ValueError, "core example"):
            usc.extract(page)

    def test_semester_order_and_course_location(self):
        page = fixture()
        rows = page["blocks"]["curriculum-track"]["content"]["rows"]
        rows[0], rows[1] = rows[1], rows[0]
        with self.assertRaisesRegex(ValueError, "semester"):
            usc.extract(page)
        page = fixture()
        term = page["blocks"]["curriculum-track"]["content"]["rows"][2]
        term["content"] = term["content"].replace("/courses/218-", "/courses/219-")
        with self.assertRaisesRegex(ValueError, "course number"):
            usc.extract(page)

    def test_item_count_and_total_both_matter(self):
        for text in ("0 units", "2 units", "-1 units", "0.1 units", "unknown units"):
            page = fixture()
            row = page["blocks"]["curriculum-track"]["content"]["rows"][1]
            row["content"] = row["content"].replace("1 unit)", text + ")", 1)
            with self.assertRaisesRegex(ValueError, "term units"):
                usc.extract(page)

    def test_degree_split_cannot_change_even_if_sum_holds(self):
        page = fixture()
        item = page["blocks"]["requirements-accordian"]["content"]["rows"][1]
        item["content"] = item["content"].replace("74", "73").replace("48", "49")
        with self.assertRaisesRegex(ValueError, "degree totals"):
            usc.extract(page)

    def test_no_requests_in_default_verification_and_no_redirects(self):
        with patch.object(usc, "build_opener", side_effect=AssertionError("offline test fetched a page")):
            self.assertEqual(usc.verify()["authority"], "USC Catalogue")
            self.assertEqual(usc.extract(fixture()), usc.verify())
        self.assertIsNone(usc.SamePage().redirect_request(None, None, 302, None, {}, "https://example.com"))


class OrdinalTests(unittest.TestCase):
    def test_all_26_terms_are_observations_only(self):
        plans = ordinal.verify()
        summary = ordinal.summary(plans)
        self.assertEqual(summary["status"], {"equal": 23, "unexplained": 2, "within_range": 1})
        self.assertEqual((summary["plans"], summary["semesters"], summary["unit_lines"]), (3, 26, 111))
        self.assertEqual(summary["named_season_claims"], 0)
        self.assertEqual([sum(t["units"] for t in p["terms"]) for p in plans], [160, 128, 128])
        self.assertEqual(set(decisions.support()), {(m, usc.PID, usc.URL)
                                                   for m in (coverage.EVIDENCE, coverage.NAMED)})
        self.assertEqual(decisions.summary(decisions.index())["ordinal_semesters"], 8)
        for degree in plans[:2]:
            previous = coverage.baseline.editions.index()[degree["program_id"]]
            self.assertEqual(previous["periods"], ["historical"])
            self.assertEqual(previous["references"][0]["edition"], "2013-14")

    def test_two_gaps_and_one_interval_survive_export(self):
        terms = list(csv.DictReader(io.StringIO(ordinal.CSV.read_text("utf-8"))))
        self.assertEqual(len(terms), 26)
        flagged = [(t["degree"], t["year"], t["semester_ordinal"], t["printed_units"],
                    t["listed_minimum"], t["listed_maximum"], t["check"]) for t in terms if t["check"] != "equal"]
        self.assertEqual(flagged, [
            ("BArch", "4", "1", "16", "15", "15", "unexplained"),
            ("BArch", "4", "2", "16", "14", "18", "within_range"),
            ("BSAS", "3", "1", "15", "14", "14", "unexplained")])

    def test_elective_range_choice_and_footnote(self):
        sample = ("<p>One (4 units) or Other (4 units)</p><p>Elective (2–4 units)</p>"
                  "<p>Item (3 unit\ufeffs)</p><p>**PHYS 000 allows 4 units under a separate rule.</p>")
        groups = ordinal.unit_groups(sample)
        self.assertEqual(groups, dict(unit_groups=[[2, 4, 1], [3, 3, 1], [4, 4, 1]],
                                      footnotes=1, alternatives=1))
        result = ordinal.classify({**groups, "units": 10})
        self.assertEqual(result, dict(minimum=9, maximum=11, printed=10, check="within_range", item_count=3))
        self.assertEqual(ordinal.classify({**groups, "units": 12})["check"], "unexplained")

    def test_ambiguous_or_invalid_term_must_stop(self):
        for line in ("A (4 units) or B (3 units)", "A (4 units) and B (4 units)",
                     "A (4-2 units)", "A (0 units)", "A (-1 units)", "A (1.5 units)", "*Other option"):
            with self.assertRaises(ValueError):
                ordinal.unit_groups("<p>" + line + "</p>")
        altered = ordinal.verify()
        altered[0]["terms"][1]["semester"] = 1
        with self.assertRaisesRegex(ValueError, "incomplete"):
            ordinal.checked(altered)

    def test_arithmetic_is_independent_of_heading(self):
        page = fixture()
        target, = [p for p in ordinal.verify() if p["program_id"] == usc.PID]
        terms = ordinal.read_plan(page, target)
        self.assertEqual([ordinal.classify(t)["check"] for t in terms], ["equal"] * 8)
        terms[0]["units"] += 1
        self.assertEqual(ordinal.classify(terms[0])["check"], "unexplained")
        with patch.object(usc, "build_opener", side_effect=AssertionError("unknown destination")):
            with self.assertRaisesRegex(ValueError, "unknown program"):
                usc.read_public_page(usc.URL + "?different", lambda f: None)


class FallTests(unittest.TestCase):
    def test_match_every_link_and_retain_unverified_permissions(self):
        stamp, rows = fall.matches()
        self.assertEqual(stamp, "2026-12-20T11:29:31.864Z")
        info = fall.summary(rows)
        self.assertEqual((len(rows), info["with_fall_display"], info["absent_exact_match"]), (21, 8, 13))
        self.assertEqual({r["code"] for r in rows if r["section"]},
                         {"ARCH 102A", "ARCH 104", "ARCH 218", "ARCH 219", "ARCH 318", "ARCH 319",
                          "ARCH 470A", "ARCH 588"})
        self.assertTrue(all(r[k] is None for r in rows for k in ("eligible", "room", "available_seats")))
        self.assertEqual([r["code"] for r in rows if r["undergraduate_use_check"] == "unverified"],
                         ["ARCH 581", "ARCH 521", "ARCH 588"])
        self.assertIsNone(info["schedule_pass"])
        self.assertEqual(len(list(csv.DictReader(io.StringIO(fall.CSV.read_text("utf-8"))))), 21)

    def test_exact_weekly_gap_and_no_claim_about_rooms(self):
        _, rows = fall.matches()
        pairs = fall.pair_checks(rows)
        self.assertEqual([item["shortest_gap"] for item in pairs], [None, None, None, 10])
        self.assertEqual(pairs[-1]["sections"], ["11353", "11385"])
        self.assertTrue(any(r["clearance_icon"] and r["section"] == "11385" for r in rows))
        self.assertTrue(any(r["clearance_icon"] is False and r["section"] == "11353" for r in rows))

    def test_negative_unknown_and_positive_condition_checks_are_distinct(self):
        self.assertEqual(fall.credit_check(), "unverified")
        self.assertEqual(fall.credit_check(1.99, True, True, True), "condition_not_met")
        self.assertEqual(fall.credit_check(4, False, True, True), "condition_not_met")
        self.assertEqual(fall.credit_check(3, True, False, True), "condition_not_met")
        self.assertEqual(fall.credit_check(3, True, True, None), "unverified")
        self.assertEqual(fall.credit_check(2, True, True, True), "listed_conditions_documented")
        for bad in (True, -1, "3.0", float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                fall.credit_check(bad)

    def test_preserves_printed_numbers_and_rejects_misplaced_links(self):
        page = fixture()
        first = page["blocks"]["curriculum-track"]["content"]["rows"][0]
        first["content"] = '<p>102A <a href="https://arch.usc.edu/courses/102al-placeholder">Example</a></p>'
        self.assertEqual(fall.page_numbers(page)[0], ("102A",))
        first["content"] = first["content"].replace("/102al-", "/104-")
        with self.assertRaisesRegex(ValueError, "ARCH label"):
            fall.page_numbers(page)

    def test_only_academic_selectors_need_to_be_unique(self):
        page = fixture()
        target, = [p for p in ordinal.verify() if p["program_id"] == usc.PID]
        page["blocks"].update(gallery_a=dict(name="student-work"), gallery_b=dict(name="student-work"))
        self.assertEqual(len(ordinal.read_plan(page, target)), 8)
        page["blocks"]["extra"] = dict(name="curriculum-track")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            ordinal.read_plan(page, target)


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = read_json(coverage.baseline.SNAPSHOT)
        cls.data = coverage.verify()

    def test_merges_one_program_and_preserves_unknowns(self):
        rows = decisions.verify()
        self.assertEqual(len(rows), 10)
        self.assertEqual({pid for pid, r in rows.items() if r["references"]}, {usc.PID})
        self.assertEqual(audit.recount(), set(decisions.support()))
        self.assertEqual([r["school_id"] for r, prior in zip(self.data["schools"], self.before["schools"],
                                                              strict=True) if r != prior], ["usc.edu"])
        self.assertEqual(self.data["directory"]["primary"], 4332)
        self.assertEqual(self.data["directory"]["no_link_in_scope"], 9)
        self.assertEqual(self.data["directory"]["evidence_without_sample"], 2907)
        self.assertEqual([self.data["summary"][m]["program_ids"] for m in coverage.METRICS],
                         [4323, 3070, 1416, 1069, 611])
        self.assertEqual([self.data["summary"][m]["checked_schools"] for m in coverage.METRICS],
                         [41, 35, 35, 35, 35])
        progress = list(coverage.progress_rows()) + list(decisions.progress_rows())
        self.assertEqual(len(progress), 42)
        self.assertTrue(all(r["status"] == "reference_only" and r["evidence_type"] == "real_partial"
                            and "pass_95" not in r for r in progress))

    def test_independent_recount_rejects_swaps(self):
        fake = {(m, usc.PID, usc.URL + "#unrelated") for m in (coverage.EVIDENCE, coverage.NAMED)}
        with patch.object(audit, "recount", return_value=fake):
            with self.assertRaisesRegex(ValueError, "claim reconstruction"):
                coverage.build()
        mutated = deepcopy(self.data)
        next(row for row in mutated["schools"] if row["school_id"] == "usc.edu")["modeled_programs"] = 1
        with self.assertRaisesRegex(ValueError, "validation"):
            audit.reconcile(self.before, mutated)

    def test_other_sources_cannot_be_promoted(self):
        old, checks = decisions.source_rows()
        checks[0]["status"] = "linked"
        with patch.object(decisions, "source_rows", return_value=(old, checks)):
            with self.assertRaisesRegex(ValueError, "promoted"):
                decisions.reconstruct()
        with patch.object(decisions, "REVIEW_HASH", "wrong"):
            with self.assertRaisesRegex(ValueError, "frozen input"):
                decisions.source_rows()

    def test_chart_scale_and_accessible_description(self):
        root = ET.parse(chart.FIGURE).getroot()
        self.assertEqual(root.attrib["aria-labelledby"], "title desc")
        self.assertIn("34, 33, 36, 25", root.find(".//*[@id='desc']").text)
        self.assertTrue(all(e.tag.rsplit("}", 1)[-1] in {"svg", "title", "rect", "desc", "text"}
                            for e in root.iter()))
        bars = [item for item in root if item.attrib.get("id", "").startswith("y")]
        self.assertEqual(len(bars), 8)
        for bar, term in zip(bars, usc.verify()["terms"], strict=True):
            self.assertEqual(bar.attrib["id"], f"y{term['year']}s{term['semester']}")
            self.assertEqual(int(bar.attrib["height"]), term["units"] * 10)
            self.assertEqual(int(bar.attrib["y"]) + int(bar.attrib["height"]), 344)

    def test_tables_keep_only_official_course_urls_and_ordinal_terms(self):
        facts = usc.verify()
        csv_rows = list(csv.DictReader(io.StringIO(reports.PLANS.read_text("utf-8"))))
        self.assertEqual([(r["year"], r["semester_ordinal"]) for r in csv_rows],
                         [(str(y), str(t)) for y in range(1, 5) for t in (1, 2)])
        self.assertEqual(sum(int(r["semester_units"]) for r in csv_rows), 128)
        self.assertEqual([r["listed_course_url"] for r in csv_rows],
                         [t["course_url"] for t in facts["terms"]])
        pending = list(csv.DictReader(io.StringIO(reports.OPEN.read_text("utf-8"))))
        self.assertEqual({r["program_id"] for r in pending}, decisions.index().keys() - {usc.PID})
        self.assertEqual(len(re.findall(r"^\| [1-4] \|", reports.TABLE.read_text("utf-8"), flags=re.M)), 4)
        for file in coverage.artifacts(self.data):
            self.assertNotIn("?token=", file.read_text("utf-8"))


class FullLedgerTests(unittest.TestCase):
    def test_replay_and_period_query(self):
        self.assertEqual(coverage.replay(coverage.verify()), {"admissions_ids": 4332, "open_ids": 9, "new_claims": 2})
        row, = list(coverage.query("usc.edu", metric=coverage.NAMED, period="current", added_only=True))
        self.assertEqual(row["program_id"], usc.PID)
        self.assertEqual(row["sources"], [usc.URL])
        self.assertEqual(len(row["edition_sources"][0]["ordinal_semesters"]), 8)
        self.assertEqual(list(coverage.query("usc.edu", metric=coverage.FOUR, period="current", added_only=True)), [])
        uncredited, = list(coverage.query("usc.edu", metric=coverage.SAMPLE, added_only=True))
        self.assertEqual(uncredited["sources"], [])
        self.assertEqual(uncredited["edition_sources"], [])
        self.assertEqual(list(coverage.query("usc.edu", period="historical", added_only=True)), [])
        left = list(coverage.query("cmu.edu", reviewed_only=True))
        self.assertEqual(len(left), 3)
        self.assertTrue(all(r["sources"] == [] and r["exclusion"] for r in left))
        prior, = list(coverage.query("usc.edu", title="Dance (BFA)", metric=coverage.FOUR, period="undated"))
        self.assertEqual(prior["review"]["status"], "linked")


if __name__ == "__main__":
    unittest.main()
