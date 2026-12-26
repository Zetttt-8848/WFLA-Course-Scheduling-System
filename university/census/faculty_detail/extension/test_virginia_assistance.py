from unittest import TestCase

from ..common import digest
from . import virginia_assistance as m


class AssistanceTest(TestCase):
    def test_published_examples(self):
        self.assertEqual(len(list(m.progress_rows())), 3)
        for role, minutes in (("DITA", 12000), ("WITA", 12000), ("SCLTA", 12600)):
            case = m.workload(role)
            self.assertEqual(case["total_minutes"], minutes)
            self.assertEqual(case["printed_example_minutes"], 12000)
            self.assertEqual(case["basis"], "published_example")
            self.assertIsNone(case["observed_availability"])
        tasks = m.workload("DITA")["minutes"]
        self.assertEqual((tasks["discussion"], tasks["exams"], tasks["paper_1"]), (42*60, 30*60, 20*60))

    def test_volume_is_hypothetical(self):
        case = m.workload("DITA", 45)
        self.assertEqual(case["basis"], "hypothetical_grading_volume")
        self.assertEqual(case["total_minutes"], 12000 - 15*50)
        self.assertEqual(case["minutes"]["discussion"], 42*60)
        self.assertEqual(case["minutes"]["office"], 14*60)
        for role, volume in (("DITA", True), ("WITA", -1), ("SCLTA", 1.1), ("other", 0), ([], 0)):
            with self.assertRaises(ValueError):
                m.workload(role, volume)

    def test_reject_rewritten_budget(self):
        for key in ("sociology", "mesalc", "anthropology"):
            data = m.read(m.FILE)
            fact = data["facts"][key]
            if key == "sociology":
                fact["semester_hours"][1] = 200
            elif key == "mesalc":
                fact["ta_included_contact"] = 5
            else:
                fact["examples"]["SCLTA"]["published_hours"] = 210
            data["sources"][key]["selected_sha256"] = digest(fact)
            with self.assertRaises(ValueError):
                m.validate(data)
