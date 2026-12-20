"""Run with python -m unittest university.catalogs.test_catalogs (offline)."""
import unittest

from . import extract
from .model import BASE, PRIMARY, Inventory, read_json, read_rows
from .verify import check_rows, verify


def school(domain):
    return read_rows(BASE / "programs" / (domain + ".edu.jsonl"))


def sample(key="example.edu/listing"):
    db = Inventory()
    source = dict(source_id=key, school_id=key.split("/")[0], url="https://example.edu/majors/")
    return db, db.source(source)


class SnapshotTests(unittest.TestCase):
    def test_release_integrity(self):
        counts = verify()
        self.assertEqual((counts["schools"], counts["sources"]), (41, 325))
        self.assertEqual(counts["verified_programs"], 4332)
        self.assertEqual(counts["mapped_programs"], 4104)

    def test_joint_and_repeated_names(self):
        names = [x for x in school("princeton") if x["name"] == "Computer Science"]
        self.assertEqual({x["degree"] for x in names}, {"A.B.", "B.S.E."})
        self.assertEqual(len({x["program_id"] for x in names}), 2)
        comp = [x for x in school("mit") if x["code"] == "6-3"]
        self.assertEqual(len(comp), 1)
        self.assertEqual(len(comp[0]["unit_ids"]), 2)
        self.assertTrue(comp[0]["also"])

    def test_status_and_variants(self):
        for listing in school("ucla"):
            self.assertEqual(listing["kind"] == "inactive", listing["note"] != "Active")
            if "Pre-Major" in listing["name"]:
                self.assertNotIn(listing["kind"], PRIMARY)
        self.assertTrue(any(x["kind"] == "outside" for x in school("nyu")))
        self.assertTrue(any(x["kind"] == "joint" and "5-year" in x["name"] for x in school("ucsd")))
        self.assertTrue(any(x["kind"] == "undeclared" for x in school("illinois")))
        self.assertFalse(any("MD/MBA" in x["name"] for x in school("usc")))
        self.assertFalse(any("Doctorate" in x["locator"] for x in school("emory")))
        self.assertEqual(sum(x["kind"] == "major" for x in school("stanford")), 67)

    def test_null_is_not_a_denominator(self):
        metrics = {r["school_id"]: r for r in read_json(BASE / "coverage.json")}
        self.assertIsNone(metrics["stanford.edu"]["official_total"])
        self.assertIsNone(metrics["harvard.edu"]["tested_programs"])
        self.assertIsNone(metrics["mit.edu"]["modeled_programs"])
        self.assertFalse(metrics["ucla.edu"]["comparable"])
        self.assertTrue(metrics["caltech.edu"]["comparable"])
        self.assertEqual(metrics["princeton.edu"]["distinct_titles"], 37)

    def test_duplicate_and_foreign_links(self):
        db, p = sample()
        p.add("Test", units=[p.unit("Department")])
        rows = list(db.programs.values())
        units = list(db.units.values())
        check_rows(rows, units, db.sources)
        with self.assertRaisesRegex(ValueError, "duplicate key"):
            check_rows(rows * 2, units, db.sources)
        rows[0]["unit_ids"] = ["another.edu/u/example"]
        with self.assertRaisesRegex(ValueError, "foreign or missing unit"):
            check_rows(rows, units, db.sources)

    def test_duplicate_school_links_are_sets(self):
        db, p = sample()
        for unit in ["Arts", "Sciences", "Arts"]:
            p.add("Chemistry", "degree", "BS", units=[p.unit(unit)])
        p.add("Chemistry", "degree", "BA")
        p.add("Chemistry", "degree", "BS", campus="Online")
        self.assertEqual(len(db.programs), 3)
        self.assertEqual(len(next(iter(db.programs.values()))["unit_ids"]), 2)


try:
    from bs4 import BeautifulSoup
    import lxml
except ImportError:
    BeautifulSoup = None


@unittest.skipUnless(BeautifulSoup, "optional harvest dependencies are unavailable")
class ExtractorTests(unittest.TestCase):
    def test_usc_excludes_graduate_dual_degrees(self):
        db, p = sample()
        fragment = """<main><ul><li><span class="item-title">Lab Studies (BA)</span>
            <h4>Bachelor's Degree | Laboratory School</h4></li>
            <li><span class="item-title">Law &amp; Business (JD/MBA)</span>
            <h4>Dual Degree | Law</h4></li></ul></main>"""
        extract.usc(p, BeautifulSoup(fragment, "lxml"), {})
        self.assertEqual([r["name"] for r in db.programs.values()], ["Lab Studies (BA)"])

    def test_independent_major_and_concentration(self):
        db, p = sample()
        fragment = """<div class="az_sitemap"><ul>
            <li><a href="/undergraduate/programs/a/">Music, BA: Film</a></li>
            <li><a href="/undergraduate/programs/b/">Music, Minor</a></li>
            </ul></div>"""
        extract.penn(p, BeautifulSoup(fragment, "lxml"), {})
        self.assertEqual({r["kind"] for r in db.programs.values()}, {"degree_track", "minor"})

    def test_undergraduate_column_only(self):
        db, p = sample()
        fragment = """<div id="textcontainer"><table><tbody><tr>
          <td class="column0">Studies</td><td class="column1"></td>
          <td class="column2"><a href="/a">BA</a></td>
          <td class="column3"><a href="/b">MA</a></td></tr></tbody></table></div>"""
        extract.illinois(p, BeautifulSoup(fragment, "lxml"), {})
        row, = db.programs.values()
        self.assertEqual(row["degree"], "BA")
        self.assertEqual(row["unit_ids"], [])


if __name__ == "__main__":
    unittest.main()
