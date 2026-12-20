from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from .records import GT, EMORY, compare, directory, read_json, RELEASE, progress_rows, verify
from .tracks import application_review, registration, rotations


def terms(sequence):
    result = []
    for index, state in enumerate(sequence):
        t = ("fall", "spring", "summer")[index % 3]
        if state == "W":
            result.append(dict(term=t, kind="work", weeks=8 if t == "summer" else 14,
                               hours=36, paid=True, major_related=True, placement_form=True, employer_key="A"))
        else:
            result.append(dict(term=t, kind="study"))
    return result


class CrosswalkTests(TestCase):
    def test_independently_reconciled(self):
        result = verify()
        self.assertEqual(result["matrix_check"]["equal_markers"], {"recommended": 3, "required": 114, "unmarked": 26})
        self.assertEqual(result["matrix_check"]["marker_differences"], [])
        self.assertEqual(result["participation_missing_ids"], [directory(GT)["Computer Engineering (Dual BS)"]])
        self.assertEqual(result["schools"][GT]["co_op_yes"], 13)
        self.assertFalse(result["schools"][EMORY]["independent_major"])
        self.assertEqual({r["school_id"] for r in progress_rows()}, {EMORY, GT})

    def test_missing_marker_not_negative(self):
        d = read_json(RELEASE)
        em, gt = d["emory_matrix"], d["tech_matrix"]
        self.assertEqual(gt["CHEM 1310"]["roles"]["ENVR"], "chem_choice")
        self.assertIsNone(em["CHEM 1211K"]["roles"]["ENVR"])
        self.assertEqual(em["MATH 2602"]["roles"]["ISYE"], "recommended")
        em["CHEM 1211K"]["roles"]["ENVR"] = "required"
        self.assertEqual(compare(em, gt)["marker_differences"], [["CHEM 1211K", "ENVR", "required", None]])

    def test_windows_checkout(self):
        data = RELEASE.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "crosswalk.json"
            path.write_bytes(data)
            self.assertEqual(verify(path), verify())
            path.write_bytes(data.replace(b"3.3", b"3.0"))
            with self.assertRaises(ValueError):
                verify(path)


class FragmentTests(TestCase):
    def test_application_is_not_admission(self):
        observed = application_review("AE", overall=3.3, math_lab=3.299, in_progress=3)
        self.assertTrue(observed["overall"])
        self.assertFalse(observed["math_lab"])
        self.assertIsNone(observed["admission"])
        self.assertEqual(observed["within_pending_counts"], {"handbook": False, "advising": False, "gt": True})
        other = application_review("CE", overall=None, math_lab=3, in_progress=None)
        self.assertTrue(other["math_lab"])
        self.assertIsNone(other["overall"])
        self.assertTrue(all(x is None for x in other["within_pending_counts"].values()))
        with self.assertRaises(ValueError):
            application_review("ZZ", overall=4, math_lab=4, in_progress=1)

    def test_all_five_term_windows(self):
        possible = set()
        for tail in product("SW", repeat=3):
            shape = "W" + "".join(tail) + "W"
            result = rotations(terms(shape))
            if result["checks"] == "rotation_shape_only":
                self.assertEqual(result["audit_hours"], 36)
                self.assertEqual(result["credits"], 0)
                possible.add(shape)
        self.assertEqual(possible, {"WSWSW"})

    def test_short_term_and_employer(self):
        rows = terms("WSWSW")
        rows[2]["weeks"] = 7
        rows[2]["hours"] = 35
        rows[2]["paid"] = False
        rows[4]["employer_key"] = "B"
        rows[4]["placement_form"] = None
        result = rotations(rows)
        self.assertEqual(result["issues"], ["2.hours", "2.paid", "2.weeks", "employer_changed"])
        self.assertEqual(result["missing"], ["3.placement_form"])
        self.assertIsNone(result["audit_hours"])
        rows = terms("WSWSW")
        del rows[0]["hours"]
        self.assertEqual(rotations(rows)["checks"], "unverified")
        with self.assertRaises(ValueError):
            rotations(rows[:1] + rows[2:])

    def test_registration_exception(self):
        p = dict(term="fall", first_year=True, transfer=False, gpa=4, good_standing=True, approval=False)
        self.assertEqual(registration(**p), "first_year_block")
        self.assertEqual(registration(**{**p, "term": "summer"}), "published_gate_only")
        self.assertEqual(registration(**{**p, "transfer": True}), "approval_needed")
        self.assertEqual(registration(**{**p, "transfer": True, "approval": True}), "advisor_exception_only")
        self.assertEqual(registration(**{**p, "first_year": False, "gpa": 1.99}), "approval_needed")
        self.assertEqual(registration(**{**p, "first_year": False, "gpa": None}), "unverified")
