from unittest import TestCase

from .degree import checksum, condition
from .maps import tokens
from .records import RELEASE, read_pages, read_rows, verify


class BerkeleyTest(TestCase):
    def test_map_scope(self):
        info = verify()
        self.assertEqual((info["directory_entries"], info["map_pages"], info["entries_with_map_link"]),
                         (109, 104, 108))
        rows = read_rows(RELEASE / "links.jsonl")
        self.assertEqual(len([r for r in rows if not r["maps"]]), 1)
        maps = read_pages(RELEASE, "maps")
        self.assertTrue(all(not m["timelines"] for m in maps if m["status"] == "coming_soon"))
        business = next(m for m in maps if m["label"] == "Business Administration")
        self.assertEqual(len(business["timelines"]), 4)
        self.assertEqual(len(business["program_ids"]), 2)

    def test_degree_scope(self):
        info = verify()
        self.assertEqual(info["degree_urls"], 44)
        self.assertEqual(info["plan_pages"], 14)
        self.assertEqual(info["plan_tables"], 16)
        self.assertEqual(info["table_checks"], {"equal": 13, "difference": 2, "unavailable": 1})
        self.assertEqual(info["empty_dynamic_course_containers"], 781)

    def test_native_offset_and_incomplete_grid(self):
        degrees = {d["code"]: d for d in read_pages(RELEASE, "degrees")}
        cs = degrees["A5201U"]["plan"]["tables"][0]
        self.assertEqual(cs["periods"][0]["cells"][0][:4], [3, 2, "4", ["COMPSCI 10"]])
        self.assertEqual(cs["periods"][1]["cells"][0][:4], [3, 4, "4", ["COMPSCI 61A"]])
        self.assertIsNone(degrees["25429U"]["plan"]["tables"][0]["total"])
        self.assertEqual(degrees["25974U"]["plan"]["tables"], [])

    def test_quotas_and_truncated_tokens(self):
        self.assertEqual(condition("Earn at least 12 credits from the following:"), ["min_credits", 12])
        self.assertIsNone(condition(""))
        self.assertEqual(condition("Complete ANY of the following Courses:"), ["any_courses", None])
        self.assertEqual(tokens("COG SCI 1 and MATH 51 or 52"), ["COG SCI 1", "MATH 51"])
        self.assertEqual(checksum("10-12", ["6", "4-6"]), "equal")
        self.assertEqual(checksum("10-12", ["6", None]), "unavailable")
