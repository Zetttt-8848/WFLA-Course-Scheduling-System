"""Independent campus reconciliation, workbook checks and adversarial regressions."""
from collections import Counter
from copy import deepcopy
from io import BytesIO
import json
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from . import atlas, atlas_book, registry


def read(filename):
    return json.loads((atlas.HERE / filename).read_text("utf8"))


def altered(raw, path, change):
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as source, ZipFile(out, "w") as target:
        for name in source.namelist():
            data = source.read(name)
            if name == path:
                root = ET.fromstring(data)
                change(root)
                data = ET.tostring(root, encoding="utf-8")
            target.writestr(name, data)
    return out.getvalue()


class SourceReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = atlas.build()
        cls.inventory = registry.build()

    def test_notes_match_independently_read_source_files(self):
        # Keep the observation separate from its URL, even in the repeated LARC case.
        raw = []
        for k, entries in read("sources.json").items():
            for item in entries:
                area = "Access" if item["kind"] == "student" else "Timetables"
                raw.append((k, area, item["url"], item["scope"], item["locator"], item["observed"],
                            item["channel"], item["title"], item["as_of"], item["method"], None, item["checked"]))
        for k, r in read("room_scope.json").items():
            raw.append((k, "Rooms", r["source"], r["unit"], r["locator"], r["rule"],
                        None, None, None, None, r["unresolved"], r["reviewed"]))
        for k, t in read("teaching.json").items():
            raw.append((k, "Instructors", t["url"], t["scope"], t["locator"], t["observation"],
                        t["topic"], None, None, None, t["required"], t["checked"]))
        m = read("measurements.json")
        for x in m["cards"]:
            raw.append((x["school_id"], "Measures", x["url"], x["unit"], x["locator"],
                        x["observation"], x["access"], None, None, None, None, m["checked"]))
        observed = self.report["observations"]
        fields = ("school_id", "area", "url", "scope", "locator", "finding", "tag", "page_title",
                  "as_of", "method", "follow_up", "checked")
        self.assertEqual(Counter(raw), Counter(tuple(x[f] for f in fields) for x in observed))
        actual = {x["source_id"]: x["url"] for x in self.report["sources"]}
        self.assertEqual(len(actual), 202)
        self.assertEqual(set(actual.values()), {x[2] for x in raw})
        for note in observed:
            self.assertEqual(actual[note["source_id"]], note["url"])
        for school in self.inventory["schools"]:
            for item in school["reviewed"]:
                self.assertEqual(actual[item["source_id"]], item["url"])

    def test_coverage_exact_duplicate_and_access_boundaries(self):
        schools, notes = self.report["campuses"], self.report["observations"]
        self.assertEqual([r["school_id"] for r in schools], self.inventory["school_ids"])
        self.assertEqual(len(set(r["unitid"] for r in schools)), 41)
        self.assertEqual(len(notes), 203)
        self.assertFalse(self.report["population"]["direct_list_verified"])
        self.assertEqual([s["url"] for s in self.report["sources"] if "?" in s["url"]], [atlas.WISC])
        repeat = [s for s in self.report["sources"] if len(s["areas"]) > 1]
        self.assertEqual([(s["url"], s["areas"]) for s in repeat], [(atlas.LARC, ["Access", "Measures"])])
        self.assertEqual(sum(s["counts"]["Measures"] > 0 for s in schools), 13)
        for school in schools:
            local = [r for r in notes if r["school_id"] == school["school_id"]]
            self.assertEqual(len(local), school["notes"])
            self.assertEqual(len(set(r["url"] for r in local)), school["sources"])
            for a in atlas.AREAS:
                self.assertEqual(sum(r["area"] == a for r in local), school["counts"][a])
            for field in ("N", "K", "hard_violations", "pass_95"):
                self.assertIsNone(school[field])

    def test_unsafe_unrelated_missing_and_optimistic_entries_are_rejected(self):
        records = [{k: v for k, v in x.items() if k != "source_id"} for x in self.report["observations"]]
        for key, value in [("scope", ""), ("finding", "=1+1"), ("url", records[1]["url"]),
                           ("url", records[0]["url"] + "?token=x"), ("school_id", "yale.edu")]:
            changed = deepcopy(records)
            changed[0][key] = value
            with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                atlas.combine(self.inventory, changed)
        changed = deepcopy(self.inventory)
        changed["schools"][0]["pass_95"] = False
        with self.assertRaises(ValueError):
            atlas.combine(changed, records)
        with self.assertRaises(ValueError):
            atlas.combine(self.inventory, records[:-1])

    def test_freeze_and_directory(self):
        atlas.verify(self.report)
        self.assertEqual(atlas.markdown(self.report), (atlas.HERE / "ATLAS.md").read_text("utf8"))
        for item in self.report["sources"]:
            self.assertIn("](" + item["url"] + ")", atlas.markdown(self.report))
        changed = deepcopy(self.report)
        changed["observations"][0]["scope"] = "Entire university"
        with self.assertRaises(ValueError):
            atlas.verify(changed)


class WorkbookReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = atlas.build()
        cls.raw = atlas_book.RELEASE.read_bytes()

    def test_rebind_and_independently_parse_the_issued_workbook(self):
        rebuilt = atlas_book.replay(self.raw, self.report)
        counts = atlas_book.audit(rebuilt, self.report)
        self.assertEqual(counts["links"], len(self.report["sources"]) + len(self.report["observations"]))
        self.assertEqual(counts["distinct_urls"], 202)
        # Compression metadata can vary by platform.
        self.assertEqual(atlas_book._members(self.raw), atlas_book._members(rebuilt))

    def test_stale_cache_wrong_formula_and_edited_link_fail(self):
        def corrupt(which):
            def change(tree):
                cell = tree.find(".//" + atlas_book.X + "c[@r='C5']")
                cell.find(atlas_book.X + which).text = "202" if which == "f" else "203"
            return change
        for which in ("f", "v"):
            raw = altered(self.raw, "xl/worksheets/sheet1.xml", corrupt(which))
            with self.subTest(changed=which), self.assertRaisesRegex(ValueError, "Campuses"):
                atlas_book.audit(raw, self.report)

        def change_target(root):
            target = next(r for r in root if r.get("TargetMode") == "External")
            target.set("Target", atlas.LARC)
        raw = altered(self.raw, "xl/worksheets/_rels/sheet2.xml.rels", change_target)
        with self.assertRaisesRegex(ValueError, "links"):
            atlas_book.audit(raw, self.report)


if __name__ == "__main__":
    unittest.main()
