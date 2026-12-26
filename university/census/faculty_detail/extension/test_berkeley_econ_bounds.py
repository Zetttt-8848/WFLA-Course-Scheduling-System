"""Count-only oracles, deliberate witness mutations and frozen playback."""
import itertools
import unittest

from . import berkeley_econ_bounds as m


def _enumerate(origins, limits, lecture, closed, protect):
    live = [key for key in limits if key != closed]
    options = [live + [None] if not protect or i == closed else [i] for i in origins]
    best = (0, 0)
    for dests in itertools.product(*options):
        present = len(origins)-dests.count(None)
        if not protect and present > lecture:
            continue
        if any(dests.count(key) > (max(limits[key], origins.count(key)) if protect else limits[key])
               for key in live):
            continue
        best = max(best, (present, sum(a == b for a, b in zip(origins, dests))))
    return best


class Bounds(unittest.TestCase):
    def test_exhaustive_tiny(self):
        for origins in ([], ["A"], ["A", "A"], ["A", "B"], ["A", "A", "C"], ["A", "B", "C"]):
            en = {i: origins.count(i) for i in "ABC"}
            for caps in itertools.product(range(3), repeat=3):
                limits = dict(zip("ABC", caps))
                for lecture in range(4):
                    for closed in (None, "A", "B", "C"):
                        for protect in ([False, True] if closed else [False]):
                            got = m._plan(en, limits, lecture, closed, protect)
                            self.assertEqual((got["retained"], got["unchanged"]),
                                             _enumerate(origins, limits, lecture, closed, protect))
                            m._verify_plan(got, en, limits, lecture, closed, protect)

    def test_frozen(self):
        d = m.read(m.FILE)
        result = m.validate(d)[0]
        self.assertEqual(m.digest(m.collect()), m.digest(d))
        self.assertEqual([result[k] for k in ("joint_limit", "strict_open_retained", "strict_open_moved",
                                              "strict_all_kept_cases", "strict_sum_of_case_added_deficits",
                                              "protected_sum_of_case_deficits", "unknown_discussion_dates")],
                         [5763, 5428, 3, 30, 3015, 2992, 170])
        self.assertEqual(list(m.progress_rows())[0]["evidence_type"], "public_simulation")
        self.assertEqual([len(m.course_rows()), len(m.cases())], [27, 173])
        self.assertEqual([c["course"] for c in d["courses"] if c["deficit"]], ["ECON C3"])

    def test_tampering(self):
        d = m.read(m.FILE)
        d["outages"][-1] = d["outages"][0]
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        r = next(r for r in d["outages"] if r["protect_existing"]["moves"])
        r["protect_existing"]["moves"][0][1] = r["closed_ccn"]
        with self.assertRaises(ValueError):
            m.validate(d)
        d = m.read(m.FILE)
        d["courses"][0]["discussion_dates_unknown"] = []
        with self.assertRaises(ValueError):
            m.validate(d)

    def test_reject_non_integral_and_feasible_but_inferior_flow(self):
        limits = {"a": 2, "b": 2}
        en = {"a": 1, "b": 1}
        bogus = {"retained": 2, "unchanged": 0, "moved": 2, "deficit": 0,
                 "moves": [["a", "b", 1], ["b", "a", 1]], "unplaced": {}}
        with self.assertRaises(ValueError):
            m._verify_plan(bogus, en, limits, 2)
        for value in (1.0, True, -1):
            r = m._plan(en, limits, 2, "a")
            r["moves"][0][2] = value
            with self.assertRaises(ValueError):
                m._verify_plan(r, en, limits, 2, "a")
