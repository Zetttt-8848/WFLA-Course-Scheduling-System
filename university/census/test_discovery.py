import unittest

from .discovery import check_sources
from .source import read


class TestDiscovery(unittest.TestCase):
    def setUp(self):
        self.rows = read("discovery.json")
        self.mapping = read("crosswalk.json")

    def test_both_sources_per_institution(self):
        stats = check_sources(self.rows, self.mapping)
        self.assertEqual(stats["entries"], 2 * len(self.mapping))
        self.assertEqual(stats["schools"], len(self.mapping))

    def test_dropped_institution(self):
        with self.assertRaises(ValueError):
            check_sources(self.rows[:-1], self.mapping)

    def test_similar_domain_and_missing_metadata(self):
        x = self.rows[0]
        x["staff"]["url"] = "https://invalid" + x["school_id"] + "/"
        with self.assertRaises(ValueError):
            check_sources(self.rows, self.mapping)
        x["staff"]["url"] = "https://" + x["school_id"]
        x["enrollment"]["limitation"] = ""
        with self.assertRaises(ValueError):
            check_sources(self.rows, self.mapping)

    def test_preview_is_not_an_original_file(self):
        x = next(r[k] for r in self.rows for k in ("enrollment", "staff")
                 if r[k]["evidence"] == "exa_official_excerpt")
        x["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            check_sources(self.rows, self.mapping)
