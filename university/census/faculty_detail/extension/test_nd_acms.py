from unittest import TestCase

from . import nd_acms as m


class Acms(TestCase):
    def test_staff(self):
        table = {r["number"]: r for r in m.rows()}
        self.assertEqual(len(table), 15)
        self.assertEqual(sum(r["per_ta"] is not None for r in table.values()), 2)
        self.assertEqual(sum(r["role_mentioned"] == "grader" for r in table.values()), 8)
        self.assertEqual(table["30440"]["college_filter"], "engineering")
        self.assertIsNone(table["10140"]["verified_staff_count"])
        self.assertTrue(all(r["assigned_room"] is None for r in table.values()))
        self.assertEqual(len(list(m.progress_rows())), 2)

    def test_pairing_and_prerequisites(self):
        packs = {b["main"]["number"]: b for b in m.bundles()}
        self.assertEqual(len(packs), 10)
        self.assertEqual(sum(b["attached"] is not None for b in packs.values()), 5)
        self.assertIsNone(packs["20620"]["attached"])
        course = packs["20220"]
        self.assertEqual(course["attached"]["number"], "21220")
        self.assertIsNone(course["attached"]["role_mentioned"])
        self.assertEqual(course["half_credit_units"], 7)
        options = course["main"]["prerequisites_any"]
        self.assertEqual([p["course"] for p in options if not p["concurrent_explicitly_allowed"]],
                         ["MATH 10092"])

    def test_one_direction_or_time_change(self):
        for key in ("catalog", "assignment"):
            d = m.read(m.FILE)
            facts = d["facts"][key]
            if key == "catalog":
                facts["courses"]["31600"]["corequisite"] = "10140"
            else:
                facts["per_ta"]["minutes"] = 150
            d["sources"][key]["selected_sha256"] = m.digest(facts)
            with self.assertRaises(ValueError):
                m.validate(d)
