import unittest
from copy import deepcopy
if __package__:
    from .replay import example, replay
else:
    from replay import example, replay


class RouteTest(unittest.TestCase):
    def test_bell(self):
        case = example()
        result = replay(case)
        self.assertEqual({''.join(r['order']): r['scores'] for r in result['valid']},
                         {'PQR': [8, 5], 'PRQ': [5, 3], 'QPR': [4, 8]})
        self.assertEqual(result['ties'], [list('PRQ')])
        self.assertEqual(replay(dict(case, delays=[0]))['ties'], [list('QPR')])

    def test_no_route_ties_and_precedence(self):
        case = example()
        self.assertEqual(replay(dict(case, delays=[120]))['status'], 'INFEASIBLE')
        for s in case['stops'].values():
            s['weights'] = [0] * 6
        self.assertEqual(replay(case)['ties'], [list(k) for k in ('PQR', 'PRQ', 'QPR')])
        case['precedence'] = [['Q', 'P']]
        self.assertEqual(replay(case)['ties'], [list('QPR')])

    def test_long_service_and_travel(self):
        case = example()
        case.update(transfer={'P': {'Q': 30}, 'Q': {'P': 60}}, baseline=['P', 'Q'])
        del case['stops']['R']
        case['stops']['P']['service'] = 60
        result = replay(case)
        self.assertEqual(len(result['valid']), 1)
        self.assertEqual(result['valid'][0]['scores'], [5, 1])

    def test_no_backfill(self):
        for key, value in [('delays', []), ('delays', [1]), ('weight_start', 0), ('transfer', -30),
                           ('baseline', list('PPR')), ('delays', [False])]:
            with self.assertRaises(ValueError):
                replay(dict(example(), **{key: value}))
        case = deepcopy(example())
        case['stops']['P']['weights'][1] = None
        with self.assertRaises(ValueError):
            replay(case)
