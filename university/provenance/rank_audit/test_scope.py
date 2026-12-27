import unittest
from copy import deepcopy

from ...baseline.replay import population
from .review import HERE, check_ties, local_table, progress_rows, review
from .__main__ import report


class RankingScope(unittest.TestCase):
    def test_scope_and_exclusions(self):
        data = review()
        self.assertEqual(report(data), (HERE / "README.md").read_text("utf8"))
        self.assertEqual(data["target"], len(population()))
        self.assertEqual(sum(r["rank"] == 34 for r in data["rows"]), 8)
        self.assertEqual([r["rank"] for r in data["rows"] if not r["included"]], [42,42])
        self.assertEqual(data["levels"], dict(publisher=3,institution=21,student_press=8,press=9))
        self.assertIsNone(data["source_byte_match"])
        self.assertFalse(data["notes"]["publisher_table_verified"])
        self.assertEqual(len(list(progress_rows())), data["target"])
        self.assertTrue(all(row["pass_95"] is row["N"] is row["K"] is None for row in progress_rows()))

    def test_missing_identity_and_wrong_skip(self):
        self.assertEqual(check_ties({"a":1,"b":2,"c":2,"d":4}, 3), 4)
        for v in ({"a":1,"c":2,"d":4}, {"a":1,"c":1,"d":2}, {"a":True}, {"a":1}):
            with self.assertRaises(ValueError):
                check_ties(v,3)

    def test_local_tab_order_and_edition(self):
        data = review()
        # Build only a local parser fixture. Permute every source row, including the final tie.
        ns = deepcopy(data["notes"])
        ns["comparison"]["rows_examined"] = len(data["rows"])
        header = "<tr><th>Institution</th><th>Rank (2027)</th><th>Rank (2026)</th><th>Change</th></tr>"
        rows = "".join(f"<tr><td>{r['school']}</td><td>{r['rank']}</td><td>8</td><td></td></tr>"
                       for r in reversed(data["rows"]))
        source = ("<button role=tab>Liberal Arts Colleges</button>"
                  "<button role=tab>National Universities</button><div role=tabpanel></div>"
                  "<div role=tabpanel><table>" + header + rows + "</table></div>")
        found, literal = local_table(source.encode(), population(), ns, data["threshold"])
        self.assertEqual(found, {r["school_id"]:r["rank"] for r in data["rows"]})
        self.assertFalse(literal)
        for old,new in (("2027","2025"), ("Villanova University","UCLA"),
                        (">34<",">33<"), ("National Universities","Public Schools"),
                        ("University of Florida","New York University")):
            with self.assertRaises(ValueError):
                local_table(source.replace(old,new,1).encode(), population(), ns, data["threshold"])
