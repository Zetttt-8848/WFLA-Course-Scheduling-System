from unittest import TestCase

from . import ta_guides as m


class Guides(TestCase):
    def test_separate_duties(self):
        d = {r["school_id"]: r for r in m.rows()}
        self.assertEqual(d["wfu.edu"]["economics_major_or_minor"], "preferred")
        self.assertEqual(d["wfu.edu"]["paid_hours_per_week_max"], 4)
        self.assertFalse(d["emory.edu"]["credit_and_payment_same_term"])
        self.assertEqual([c["wording"] for c in d["emory.edu"]["academic_credit"]], ["should", "may"])
        self.assertEqual({r["school_id"] for r in m.progress_rows()}, {"wfu.edu", "emory.edu"})

    def test_reject_paid_and_credit_or_unknowns(self):
        for school, k, new in [("wfu.edu", "number_employed", 0), ("wfu.edu", "period", "Fall 2026"),
                               ("emory.edu", "credit_and_payment_same_term", True)]:
            raw = m.read(m.FILE)
            raw["facts"][school][k] = new
            raw["sources"][school]["selected_sha256"] = m.digest(raw["facts"][school])
            with self.assertRaises(ValueError):
                m.validate(raw)
