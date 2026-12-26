import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from . import course, examples, proof, records, targets


class PublishedLoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lookup = records.courses()
        cls.rows = list(records.quarters())

    def test_release(self):
        d = records.verify()
        self.assertEqual((d["target_labels"], d["catalog"]["codes"]), (344, 339))
        self.assertEqual(d["catalog"]["formats"], 742)
        self.assertEqual(len(list(records.groups())), 300)
        self.assertEqual(d["columns"]["comparable_positions"], 1000)
        self.assertEqual(d["columns"]["multi_with_both_and_listed"], 51)
        self.assertEqual(d, next(records.progress_rows())["coverage"])
        self.assertEqual(sum(d["columns"]["position_status"].values()), 3416)

    def test_course_and_subject_identity(self):
        self.assertEqual(targets.alias("Life Sciences 7B"), "LIFESCI 7B")
        self.assertIsNone(targets.alias("SRP 99"))
        self.assertIsNone(targets.alias("Math 31A or 31B"))
        self.assertEqual(set(targets.ALIASES.values()), set(targets.SUBJECT_LINES))
        links = list(records.course_links())
        self.assertEqual(Counter(r["match"] for r in links), {"exact_version": 2073, "label_only": 522})
        for item in links:
            self.assertEqual(item["match"] == "exact_version",
                             (item["version"], item["course_url"]) == (item["observed_version"], item["observed_url"]))

    def test_weekly_units_are_not_assignment_minutes(self):
        one = records.workload(["CH ENGR 104B"])
        self.assertEqual(one["units"], [6, 6])
        self.assertEqual(one["contact_minutes"], [720, 720])
        self.assertEqual(one["outside_minutes"], [240, 240])
        self.assertEqual(one["reported_total_minutes"], [960, 960])
        self.assertEqual(one["normative_minutes"], [1080, 1080])
        self.assertEqual(records.workload(["EC ENGR 131A"])["reported_total_minutes"], [900, 900])

    def test_partial_component_data(self):
        pair = records.workload(["MATH 31A", "COM SCI 31"])
        self.assertEqual(pair["component_minutes_when_present"]["Outside study"], [360, 360])
        self.assertEqual(pair["outside_explicit_courses"], 1)
        self.assertIsNone(pair["outside_minutes"])
        self.assertIsNone(pair["reported_total_minutes"])
        self.assertEqual(pair["contact_minutes"], [600, 600])
        self.assertIsNone(records.workload(["COMM 100"])["contact_minutes"])
        self.assertIsNone(records.workload([]))
        with self.assertRaises(KeyError):
            records.workload(["UNKNOWN"])
        with self.assertRaises(ValueError):
            records.workload(["MATH 31A", "MATH 31A"])

    def test_ranges_and_minutes(self):
        self.assertEqual(records.workload(["C&EE 110"])["reported_total_minutes"], [660, 720])
        geology = records.workload(["EPS SCI 103A"])
        self.assertEqual(geology["component_minutes_when_present"]["Lecture"], [120, 180])
        self.assertIsNone(geology["component_minutes_when_present"]["Field trip"])
        self.assertIsNone(geology["contact_minutes"])
        self.assertEqual(records.workload(["EPS SCI 199"])["units"], [2, 8])
        self.assertEqual(records.workload(["LIFESCI 7B"])["contact_minutes"], [260, 260])
        self.assertEqual(records.workload(["NEUROSC 102"])["contact_minutes"], [270, 270])
        self.assertEqual(course.minutes("Hours per week: 1.25 hours"), 75)
        self.assertIsNone(course.minutes("Hours per week: 80 minutes hours"))
        self.assertIsNone(course.minutes("Hours per week: N/A hours"))

    def test_requisite_logic(self):
        def bundles(code, kind):
            r = next(g for g in self.lookup[code]["relationships"] if g["kind"] == kind)
            return set(course.bundles(r["root"]))
        self.assertEqual(bundles("ECON 103", "prerequisite"), {
            ("ECON 11", "ECON 41"), ("ECON 11", "MATH 170E", "MATH 170S"), ("ECON 11", "STATS 100A", "STATS 100B")})
        self.assertEqual(bundles("ECON 103", "corequisite"), {("ECON 103L",)})
        self.assertEqual(bundles("ECON 103L", "corequisite"), {("ECON 103",)})
        self.assertEqual(bundles("CHEM 14CL", "paired"), {("CHEM 14C",)})
        self.assertEqual(self.lookup["COM SCI 32"]["relationships"], [])
        self.assertIn("requisite", self.lookup["COM SCI 32"]["text_flags"])

    def test_three_course_transfer_column(self):
        q, = [r for r in self.rows if (r["template_id"], r["year"], r["season"]) ==
              ("samueli-106-1-regular", 1, "spring")]
        self.assertEqual(q["eligible_codes"], ["COM SCI 111", "COM SCI 180", "EC ENGR 102"])
        self.assertEqual(q["listed_subset_term"], "Spring 2027")
        self.assertIsNone(q["calendar_year"])
        self.assertTrue(q["all_positions_aligned"])
        self.assertTrue(all(i["unit_match"] is None for i in q["items"]))
        self.assertEqual(q["weekly"]["units"], [13, 13])
        self.assertEqual(q["weekly"]["reported_total_minutes"], [2340, 2340])
        self.assertEqual(q["weekly"]["component_minutes_when_present"], {
            "Lecture": [720, 720], "Laboratory": [120, 120], "Discussion": [180, 180], "Outside study": [1320, 1320]})

    def test_families_flags_and_duplicates(self):
        self.assertEqual(Counter(q["family"] for q in self.rows), {"engineering": 168, "transfer": 52, "tassels": 888})
        self.assertEqual(len({q["program_id"] for q in self.rows}), 46)
        self.assertEqual(len({q["template_id"] for q in self.rows}), 83)
        self.assertTrue(all(not q["eligible_codes"] for q in self.rows if q["plan_issue"]))
        self.assertTrue(all(not s["tentatively_listed"] for q in self.rows for s in q["items"]
                            if s["posting_status"] in ("deleted", "ambiguous", "unknown")))
        self.assertEqual(sum(s["issue"] == "unit_mismatch" for q in self.rows for s in q["items"]), 28)
        q = next(examples.templates())
        q["items"] = [deepcopy(q["items"][0]) for _ in range(2)]
        result = examples.join(q, self.lookup, {})
        self.assertEqual([s["issue"] for s in result["items"]], ["duplicate_in_column"] * 2)
        self.assertIsNone(result["listed_subset_term"])

    def test_no_pairs_between_paths(self):
        columns = {(q["template_id"], q["year"], q["season"]): q for q in self.rows}
        pairs = list(records.pairs())
        self.assertEqual(len(pairs), 666)
        self.assertEqual(sum(p["both_listed"] for p in pairs), 96)
        for pair in pairs:
            q = columns[pair["template_id"], pair["year"], pair["season"]]
            self.assertEqual(q["program_id"], pair["program_id"])
            self.assertEqual(len(set(pair["codes"])), 2)
            self.assertTrue(set(pair["codes"]).issubset(q["eligible_codes"]))

    def test_portable_release_and_tamper(self):
        with TemporaryDirectory() as temp:
            other = Path(temp)
            for path in records.RELEASE.iterdir():
                (other / path.name).write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
            self.assertEqual(proof.seal(other / "coverage.json"), records.SEAL)
            self.assertEqual(len(records.courses(other)), 339)
            with (other / "courses-01.jsonl").open("ab") as handle:
                handle.write(b" ")
            with self.assertRaises(ValueError):
                records.verify(other)


if __name__ == "__main__":
    unittest.main()
