"""Offline release checks and deliberately invalid alternatives."""

from copy import deepcopy
import unittest

from . import progress_rows, read
from .audit import arithmetic, check_labels, verify
from .extract import bytes_for, crosscheck, overlap


class TeachingEvidence(unittest.TestCase):
    def setUp(self):
        self.data = read("facts.json")
        self.sources = read("sources.json")

    def rejects(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            arithmetic(self.data, self.sources)

    def test_observations_and_controls(self):
        result = verify(self.data)
        expected = {
            ("utexas.edu", "2021-spring"): (41, 549, None),
            ("utexas.edu", "2021-fall"): (41, 609, None),
            ("unc.edu", "2021-spring"): (59, 1024, -21),
            ("unc.edu", "2021-fall"): (71, 1158, -23),
            ("ufl.edu", "2024-fall"): (128, 1558, None),
            ("ufl.edu", "2025-spring"): (145, 1783, None),
        }
        actual = {k: (v["numeric_cells"], v["sum_of_visible_entries"], v["visible_minus_reported"])
                  for k, v in result.items() if "numeric_cells" in v}
        self.assertEqual(actual, expected)
        self.assertEqual(result["unc.edu", "2021-fall"]["numeric_without_section_id"], 2)
        self.assertEqual(result["ufl.edu", "2024-fall"]["inconsistent_repeated_sizes"], 3)
        self.assertEqual(result["ufl.edu", "2025-spring"]["inconsistent_repeated_sizes"], 1)
        self.assertEqual(result["utexas.edu", "2021-fall"]["explicitly_full_reduction"], 3)

    def test_no_inference_from_report(self):
        rows = list(progress_rows())
        self.assertEqual(len({(r["school_id"], r["term"]) for r in rows}), len(rows))
        self.assertEqual({r["status"] for r in rows}, {"reference_only"})
        self.assertEqual({r["evidence_type"] for r in rows}, {"real_partial"})
        for row in rows:
            for name in ("N", "K", "pass_95", "verified_assignable_hours", "available_seats"):
                self.assertIsNone(row.get(name))
                self.assertIsNone(row["coverage"].get(name))
                self.assertIsNone(self.data["missing"][row["school_id"]][name])

    def test_unc_populations_must_stay_apart(self):
        ratios = [row for row in self.data["program_faculty"] if row["source"] == "unc"]
        part_one = next(row for row in self.data["majors"] if row["source"] == "unc")
        self.assertEqual(sum(row["majors"] for row in ratios), 1009)
        self.assertEqual(part_one["reported"], 1003)
        self.assertEqual(part_one["programs"]["Pre-major"], 250)
        self.assertNotEqual(round(ratios[1]["majors"] / ratios[1]["faculty"]),
                            ratios[1]["stated_students_per_faculty"])

    def test_unknown_input_cannot_be_zero(self):
        self.data["missing"]["ufl.edu"]["verified_assignable_hours"] = 0
        self.rejects("missing inputs")

    def test_drop_unassigned_track(self):
        del self.data["majors"][-1]["tracks"]["Media Production, Management, and Technology"]["No Track"]
        self.rejects("track total")

    def test_change_rank_preserving_total(self):
        ranks = self.data["faculty"][0]["ranks"]
        ranks["Professor"] -= 1
        ranks["Associate Professor"] += 1
        with self.assertRaisesRegex(ValueError, "release differs"):
            verify(self.data)

    def test_impossible_reduction(self):
        self.data["faculty"][0]["flagged_full_reduction"]["Professor"] = 16
        self.rejects("course reductions")

    def test_norm_assigned_as_capacity(self):
        self.data["norms"]["groups"][0]["observed_assignments"] = 88
        self.rejects("norms cannot produce")

    def test_dashes_as_zero(self):
        self.data["skills"][2]["groups"][0]["sizes"]["0"] = 6
        self.rejects("plus dashes")

    def test_hide_discrepancy(self):
        self.data["skills"][3]["residual"] = 0
        self.rejects("skills residual")

    def test_duplicate_as_one(self):
        self.data["skills"][4]["repeated"].pop()
        self.rejects("keys minus missing")

    def test_invent_section_size(self):
        self.data["skills"][4]["repeated"][0]["occurrences"][1][2] = 99
        self.rejects("outside page histogram")

    def test_missing_identifier_assigned_to_numeric_entry(self):
        self.data["skills"][2]["groups"][0]["sized_missing_key"] = 2
        self.rejects("missing section identifier")

    def test_invent_rounded_numerator(self):
        self.data["shares"][2]["compatible_if_integer"] = [50]
        self.rejects("single-step rounding")

    def test_string_multiplicity_and_order(self):
        labels = [["A, B", "a, b*"], ["B, A"], ["A, B"]]
        self.assertEqual(overlap(labels)["union"], 2)
        self.assertEqual(overlap(labels, reorder=True)["union"], 1)
        self.assertEqual(overlap(labels, reorder=True)["triple"], 1)
        bad = deepcopy(overlap(labels))
        bad["triple"] = 1
        with self.assertRaisesRegex(ValueError, "inconsistent label overlaps"):
            check_labels(bad, [2, 1, 1])

    def test_combined_terms_cannot_inflate(self):
        self.data["adjunct"][3]["combined_as_reported"] *= 3
        self.rejects("combined adjunct report")

    def test_column_order(self):
        class Fake:
            def words(self, page):
                return [(500, 25, "18"), (500, 15, "-"), (550, 740, "4")]

        crosscheck(Fake(), 4, ["-", "18"], 495, 505)
        with self.assertRaisesRegex(ValueError, "column"):
            crosscheck(Fake(), 4, ["18", "-"], 495, 505)

    def test_source_integrity_before_parsing(self):
        class Fake:
            def __truediv__(self, key):
                return self

            def read_bytes(self):
                return b"unexpected replacement"

        with self.assertRaisesRegex(ValueError, "Source bytes changed"):
            bytes_for("tx", self.sources["tx"], Fake())


if __name__ == "__main__":
    unittest.main()
