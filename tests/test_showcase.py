"""Verify that the downloaded single file is a full synthetic timetable."""
from collections import Counter
import json
from pathlib import Path
import re

from wfla.intake import school_demo
from wfla.schema import active_slots, day_period


def test_published_example_has_no_missing_or_duplicate_student_slots():
    page = (Path(__file__).resolve().parents[1] / "wfla/static/timetable-demo.html").read_text(encoding="utf8")
    raw = re.search(r'<script type="application/json" id="fixture">(.*?)</script>', page, re.S)[1]
    fixture = json.loads(raw)
    data = school_demo(22)
    assert fixture["roster"] == [[s["id"], s["admin_class"], s["grade"]] for s in data["students"]]
    capacities = {r["id"]: r["capacity"] for r in data["rooms"]}
    teachers = {t["id"] for t in data["teachers"]}
    used = set()
    totals = Counter()
    for day, start, length, subject, level, kind, room, teacher, section, students in fixture["lessons"]:
        assert not room or len(students) <= capacities[room]
        assert not teacher or teacher in teachers
        assert start + length <= 5 or start >= 5
        for period in range(start, start + length):
            for category, items in (("room", [room]), ("teacher", [teacher]), ("section", [section]), ("student", students)):
                for key in items:
                    if key == "":
                        continue
                    coordinate = (category, key, day, period)
                    assert coordinate not in used
                    used.add(coordinate)
            totals[kind] += len(students)
    expected = {("student", i, *day_period(data, p))
                for i, s in enumerate(data["students"]) for p in active_slots(data, s["grade"])}
    assert expected == {key for key in used if key[0] == "student"}
    assert totals["待安排"] == 132 and totals["自修"] == 1188
    assert sum(totals.values()) == 10956
