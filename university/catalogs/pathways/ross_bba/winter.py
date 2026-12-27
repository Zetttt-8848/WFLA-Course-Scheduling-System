"""Winter 2027 undergraduate teaching templates and selected Ross final-exam windows."""
from __future__ import annotations

from datetime import date, timedelta

from ...verify import require

CALENDAR = "https://rossweb.bus.umich.edu/academics/wp-content/uploads/sites/2/2026/07/bba-7.21.26.pdf"
MEETINGS = "https://rossweb.bus.umich.edu/academics/wp-content/uploads/sites/2/2026/12/bba-meet-numbers-winter-2027-11.19.26.pdf"
FINALS = "https://rossweb.bus.umich.edu/academics/wp-content/uploads/sites/2/2026/12/winter-bba-final-examinations-12.14.26.pdf"
# Month * 100 + day. The full and seven-week lists were read separately.
PUBLISHED = {
    "full_MW": [113, 120, 125, 127, 201, 203, 208, 210, 215, 217, 222, 224, 301, 303, 315, 317, 322, 324, 329, 331, 405, 407, 412, 414, 419, 421, 426],
    "full_TR": [114, 119, 121, 126, 128, 202, 204, 209, 211, 216, 218, 223, 225, 302, 304, 316, 318, 323, 325, 330, 401, 406, 408, 413, 415, 420, 422, 427],
    "first_MW": [113, 120, 125, 127, 201, 203, 208, 210, 215, 217, 222, 224, 301, 303],
    "first_TR": [114, 119, 121, 126, 128, 202, 204, 209, 211, 216, 218, 223, 225, 302, 304],
    "second_MW": [315, 317, 322, 324, 329, 331, 405, 407, 412, 414, 419, 421, 426],
    "second_TR": [316, 318, 323, 325, 330, 401, 406, 408, 413, 415, 420, 422, 427],
}

# Course, date, primary start/end and separate conflict start/end in local time.
# The source covers Winter B and full term. No figures are assigned to Winter A.
SPECIAL = (
    ("ACC 300","2027-04-29","16:00","18:00","13:30","15:30"),
    ("ACC 301","2027-05-04","08:00","10:00","10:30","12:30"),
    ("BA 102", "2027-04-29","13:30","15:30","10:30","12:30"),
    ("BE 300", "2027-05-03","16:00","18:00","13:30","15:30"),
    ("FIN 300","2027-05-05","13:30","15:30","10:30","12:30"),
    ("MKT 300","2027-04-29","08:00","10:00","10:30","12:30"),
    ("TO 300", "2027-05-06","08:00","10:00","10:30","12:30"),
)


def templates():
    """Only the two published daytime patterns. Never create section dates."""
    first, last = date(2027,1,13), date(2027,4,27)
    days = [first + timedelta(days=i) for i in range((last-first).days+1)]
    terms = {"full": (113,427), "first": (113,304), "second": (315,427)}
    output = []
    for label,(lo,hi) in terms.items():
        for pattern,weekdays in (("MW",(0,2)),("TR",(1,3))):
            valid = [d for d in days if d.weekday() in weekdays and lo <= d.month*100+d.day <= hi
                     and d != date(2027,1,18) and not date(2027,3,6) <= d <= date(2027,3,14)]
            expected = PUBLISHED[label+"_"+pattern]
            require([d.month*100+d.day for d in valid] == expected, "Meeting list differs from academic calendar")
            for n,d in enumerate(valid,1):
                output.append(dict(period=label,pattern=pattern,number=n,meeting_date=d.isoformat(),
                                   assigned_section=None,confirmed_meeting=None))
    return output


def special(inputs):
    expected = {k for k,v in inputs.listings.items() if v["scope"] in ("floating","transfer")}
    expected.update(("ACC 300","ACC 301"))
    require({r[0] for r in SPECIAL} == expected, "Special period inventory changed")
    out = []
    for course,day,start,end,other_start,other_end in SPECIAL:
        valid = [t for t in inputs.listings[course]["offered"].split() if t in ("W27","W27(B)")]
        require(len(valid) == 1 and (end <= other_start or other_end <= start), "Review final period mapping")
        dt = date.fromisoformat(day)
        require(dt.year == 2027 and dt.weekday() == {429:3, 503:0, 504:1, 505:2, 506:3}[dt.month*100+dt.day],
                "Exam date and weekday differ")
        out.append(dict(course=course,possible_label=valid[0],day=day,start=start,end=end,
                        conflict_start=other_start,conflict_end=other_end,
                        actual_assignment=None,permission_to_change=None))
    return out


def notes():
    return dict(academic_calendar=CALENDAR, meeting_lists=MEETINGS, final_exam_source=FINALS,
                winter_a_exam_date="2027-03-05", early_january_holiday="2027-01-18",
                dated_daytime_template_lengths={k:len(v) for k,v in PUBLISHED.items()},
                discretionary_first_half_evening_days=["Wednesday","Thursday"],
                excluded_regular_rows=["invalid_MW_0900_end", "TR_1130_weekday_date_mismatch",
                                       "MW_1410_group_invalid_month"],
                actual_section_dates=None, confirmed_exams=None)
