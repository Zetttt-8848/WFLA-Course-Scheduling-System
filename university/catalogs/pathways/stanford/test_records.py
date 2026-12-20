from importlib.util import find_spec
from unittest import TestCase, skipUnless

from .parse import predicate, group
from .records import RELEASE, read_pages, validate, verify


class BulletinTest(TestCase):
    def test_snapshot(self):
        info = verify()
        self.assertEqual((info["pages"], info["programs_with_subplans"], info["subplan_roots"]), (67, 25, 125))
        self.assertEqual(info["fixed_units"] + info["variable_units"] + info["no_units"], 18885)
        self.assertEqual(info["joint_bounds"], 10)
        self.assertEqual(info["issues"]["placeholder"], 1)

    def test_separate_program_and_university(self):
        p = next(p for p in read_pages(RELEASE) if "/computer-science/" in p["url"])
        self.assertEqual(p["minimum_units"], {"program": 93, "university": 180})
        subplans = [s for s in p["sections"] if s["area"] == "Subplans" and s["parent"] is None]
        self.assertEqual(len(subplans), 10)
        self.assertIn("Visual Computing Subplan", [s["name"] for s in subplans])
        p["sections"][0]["parent"] = 2
        with self.assertRaisesRegex(ValueError, "parent"):
            validate(p)

    def test_quotas_distinguish_units_and_courses(self):
        sel = predicate("Complete 1 - 2 courses and earn at least 5 units in the following course(s):")
        self.assertEqual(sel["courses"], [1, 2])
        self.assertEqual(sel["units"], [5, None])
        self.assertNotIn("courses", predicate("Complete any of the following course(s):"))
        self.assertEqual(predicate("Complete any of the following program(s):")["type"], "program")
        with self.assertRaises(ValueError):
            predicate("Choose some of the following:")

    @skipUnless(find_spec("lxml"), "optional HTML parser")
    def test_pool_is_not_a_conjunction(self):
        from collections import Counter
        from lxml import html
        def row(code):
            return f'<div><div><div><h5><a href="/course/xz-{code}">XZ {code}</a></h5></div></div><div>2-4 Units</div></div>'
        d = html.fromstring('<div><div>Complete all of the following course(s):</div><div><div>' +
                            row("10") + row("20") + '</div><div>' + row("30") +
                            '<img src="/images/or-arrow.svg"/>' + row("40") + '</div></div></div>')
        r = group(d[1], 1, Counter())
        self.assertEqual([m[0] for m in r["children"]], ["pool", "or"])
        self.assertEqual(r["children"][1][1][0], ["XZ 30", [2, 4]])
