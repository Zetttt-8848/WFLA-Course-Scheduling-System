import unittest
from datetime import date
if __package__:
    from .timetable import Bundle, Meeting, choose, minute
    from .plan import plan
else:
    from timetable import Bundle, Meeting, choose, minute
    from plan import plan

def block(days="MW",start="09:00",end="10:00",first="2026-08-24",last="2026-12-07",omit=()):
    return Meeting.read(dict(days=days,start=start,end=end,first=first,last=last,omit=omit))

class TimetableTests(unittest.TestCase):
    def test_request_file(self):
        from pathlib import Path
        import json
        data=json.loads(Path(__file__).with_name("sample.json").read_text("utf8"))
        self.assertEqual(plan(data)["selected"],{"CS 307":"77586","ECON 102":"46770","MATH 101":"69244"})
        data["requests"][1]["options"].pop()
        self.assertEqual(plan(data)["conflict_group"],["ECON 102","MATH 101"])
        data["requests"].append(data["requests"][0])
        with self.assertRaises(ValueError):plan(data)

    def test_required_discussion(self):
        a=Bundle("101",(block("MW"),block("R")))
        b=Bundle("102",(block("MW"),block("F")))
        c=Bundle("201",(block("R"),))
        self.assertEqual(choose({"math":[a,b],"cs":[c]}),{"math":"102","cs":"201"})
        self.assertIsNone(choose({"math":[a],"cs":[c]}))

    def test_adjacent_and_travel(self):
        x,y=block(),block("M","10:00","11:15")
        self.assertFalse(x.conflicts(y))
        self.assertTrue(x.conflicts(y,1))
        self.assertIsNone(choose({"x":[Bundle("1",(x,))]},[y],gap=5))

    def test_partial_terms(self):
        a,b=block(last="2026-10-09"),block(first="2026-10-14")
        self.assertFalse(a.conflicts(b))
        self.assertTrue(b.conflicts(block(last="2026-10-14")))

    def test_intersect_dates_but_not_weekday(self):
        self.assertFalse(block("M",last="2026-10-09").conflicts(block("M",first="2026-10-08")))
        self.assertFalse(block("R").conflicts(block("T")))

    def test_exception_and_special_meeting(self):
        # Monday holiday removed. A makeup meeting can be added to a bundle separately.
        x=block("M",omit=["2026-09-07"])
        self.assertFalse(x.conflicts(block("M",first="2026-09-07",last="2026-09-07")))
        self.assertTrue(x.conflicts(block("M",first="2026-09-14",last="2026-09-14")))

    def test_reject_unknown(self):
        with self.assertRaises(ValueError):choose({"x":[]})
        with self.assertRaises(ValueError):Bundle("x",())
        with self.assertRaises(ValueError):block("Th")
        with self.assertRaises(ValueError):minute("24:00")
        with self.assertRaises(ValueError):block("R",first="2026-09-07",last="2026-09-07")
        with self.assertRaises(ValueError):choose({})
        with self.assertRaises(ValueError):choose({"x":[Bundle("a",(block(),))]},gap=-1)

    def test_cannot_duplicate_or_drop(self):
        a,b=Bundle("a",(block("W"),)),Bundle("a",(block("R"),))
        self.assertIsNone(choose({"x":[a],"y":[b]}))
        self.assertIsNone(choose({"x":[Bundle("overlap",(block("M"),block("MW")))]}))

    def test_backtracking(self):
        opt=lambda id,days: Bundle(id,(block(days),))
        sol=choose({"x":[opt("a","MW"),opt("b","TR")],"y":[opt("c","M"),opt("d","W")]})
        self.assertEqual(sol,{"x":"b","y":"c"})

if __name__=="__main__":
    unittest.main()
