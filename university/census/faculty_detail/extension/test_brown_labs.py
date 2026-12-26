from itertools import combinations, combinations_with_replacement
from unittest import TestCase

from . import brown_labs as m


class Labs(TestCase):
    def test_linkage(self):
        regular, extended = m.rows()
        self.assertEqual([x["lecture"]["crn"] for x in (regular, extended)], ["13666", "16127"])
        self.assertIsNone(regular["lecture"]["dates"])
        self.assertEqual([x["free_absences"] for x in (regular, extended)], [2, 1])
        self.assertEqual(len(list(m.progress_rows())), 3)
        d = m.read(m.FILE)
        d["facts"][m.REG]["utas_per_lab"] = 2
        with self.assertRaises(ValueError):
            m.validate(d)

    def test_conditionals(self):
        v = m.scenario(50, 40)
        self.assertEqual(v["evidence_type"], "public_simulation")
        self.assertIsNone(v["observed_uta_staffing"])
        self.assertEqual(v["contact_minutes_if_common_week"], 1200)
        self.assertEqual(v["min_utas_if_distinct_pools_and_common_week"], 4)
        regular, extended = (v["courses"][k] for k in (m.REG, m.EXT))
        self.assertIsNone(regular["groups_if_both_endpoints_hard"])
        self.assertEqual(regular["short_of_min_size_at_required_groups"], 4)
        self.assertEqual(extended["groups_if_both_endpoints_hard"], [2, 2])
        self.assertEqual(extended["ta_contact_minutes_if_same_groups_each_week"], 11 * 480)
        self.assertNotIn("weeks_in_lab_calendar", regular)
        self.assertEqual(m.scenario(50, 40, other_minutes=360)["min_utas_if_distinct_pools_and_common_week"], 5)
        self.assertIsNone(m.scenario(0, 40, other_minutes=481)["min_utas_if_distinct_pools_and_common_week"])
        self.assertEqual(m.scenario(0, 0, other_minutes=600)["min_utas_if_distinct_pools_and_common_week"], 0)
        for n in (-1, 0.5, True, None):
            with self.assertRaises(ValueError):
                m.scenario(n, 0)

    def test_bound_small_enumeration(self):
        # Unordered pairs of distinct assistants, no simultaneous teaching in this relaxation.
        for n in range(0, 4):
            for q in range(0, 6):
                exact = None
                for p in range(2 * n + 1):
                    pairs = combinations(range(p), 2)
                    if any(all(sum(i in s for s in shifts) <= q for i in range(p))
                           for shifts in combinations_with_replacement(pairs, n)):
                        exact = p
                        break
                measured = m._lab_week(n * 24, 18, 24, 120, 2, 600, (5 - q)*120)
                self.assertEqual(measured["min_utas_if_free_times_and_all_roles_uta"], exact)
