from unittest import TestCase

from . import records, parse, earth, proof


class CornellTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = records.verify()
        cls.members = {m["program_id"]: m for m in records.programs()}
        cls.pages = {v["title"]: v for v in records.pages()}

    def test_directories(self):
        self.assertEqual((len(self.members), len(self.pages)), (91, 89))
        self.assertEqual(self.stats["ids"], dict(evidence=90, named_list=82, sample=2,
                                                sample_with_year_code=2, sample_with_four_year_codes=2))
        grad, = [p for p in self.members.values() if p["degree"] == "BANA-MS"]
        self.assertEqual(grad["extra"]["degree"], "MS")
        self.assertIsNone(grad["source"])
        self.assertNotIn(grad["program_id"], {pid for _, pid, _ in records.support()})

    def test_single_source(self):
        u = parse.ROOT + "economics-ba/"
        text = f"Economics (BA) | Cornell University ({u})\nmetadata\n## Program Requirements\n"
        row = parse.parse_hit(text + "ECON 1110 | x | 3\n## University Graduation Requirements\n"
                              "PE 1100 | x | 1\n", 1)
        chosen, = proof.chosen([row])
        self.assertEqual(parse.parse(chosen["fields"])["rules"][0]["codes"], ["ECON 1110"])
        self.assertNotIn("PE 1100", str(chosen))
        self.assertFalse(list(proof.chosen([row | {"title": "Economics (BS)"}])))
        self.assertFalse(list(proof.chosen([row | {"url": u.replace("catalog", "unknown")}])))

    def test_menus(self):
        items = self.pages["Computer Science (BA)"]["menus"]
        first = items[0]
        self.assertEqual(first["printed_quantity"], 1)
        self.assertEqual([r["codes"] for r in first["following"]], [["MATH 1110"], ["MATH 1910"]])
        self.assertEqual(first["status"], "visible_prefix_requires_review")
        self.assertEqual(parse.course_count("Select three of these"), 3)
        self.assertIsNone(parse.course_count("Select 3 credits"))

    def test_physics(self):
        plan, = self.pages["Physics (BA)"]["plans"]
        self.assertEqual(plan["years_with_codes"], [1, 2, 3, 4])
        self.assertEqual(plan["cu"], "54-55")
        self.assertEqual(plan["terms"][0]["cu"], "8-9")
        self.assertEqual(plan["terms"][0]["balance"], "exact")
        self.assertEqual(plan["terms"][-1]["cu"], "0")
        self.assertEqual(plan["terms"][-1]["balance"], "unknown")
        self.assertFalse(plan["item_level_check"])
        self.assertEqual([r["title"] for r in records.term_options(1, "fall", item_level_check=True)],
                         ["Architecture (BAR)"])

    def test_architecture(self):
        p, = self.pages["Architecture (BAR)"]["plans"]
        self.assertEqual(len(p["terms"]), 10)
        self.assertEqual(p["academic_credits"] + p["nonacademic_pe"], 156)
        self.assertTrue(p["item_level_check"])
        self.assertEqual(sum(len(t["notes"]) for t in p["terms"]), 2)
        term, = records.term_options(5, "spring")
        self.assertEqual(term["items"][0]["codes"], ["ARCH 5902"])

    def test_matching_earth(self):
        self.assertEqual(self.members[earth.ENGINEERING]["scope"], "department")
        self.assertEqual(self.members[earth.AGRICULTURE]["scope"], "catalog_and_department")
        ba, = [r for r in self.members.values() if r["name"] == "Earth and Climate Sciences (BA)"]
        self.assertEqual(ba["scope"], "catalog")
        self.assertEqual(earth.OVERVIEW["good_standing"]["cumulative_gpa"], ">2.3")
        self.assertEqual(earth.OVERVIEW["affiliation"]["cumulative_gpa"], ">=2.3")
        self.assertEqual(self.stats["earth_screened_subsets"],
                         {"climate": 792, "environment": 1287, "geology": 792, "ocean": 126})
        for t in earth.tracks():
            self.assertEqual(len(t["required"]), 4)
            missing = {c for _, labels, _ in t["held"] for c in labels}
            for seq in earth.menu_options(t["name"]):
                self.assertEqual(len(set(seq)), 5)
                self.assertFalse(missing.intersection(seq))
