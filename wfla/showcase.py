"""Build a portable, read-only browser for the bundled synthetic fixture only."""
import argparse
import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from .audit import audit
from .intake import school_demo
from .io import timetable_rows


def build(result):
    # Never accept a roster, room labels, teacher names or free text for this demo.
    data = school_demo(22)
    if result.get("status") not in ("FEASIBLE", "OPTIMAL") or audit(data, result):
        raise ValueError("需要通过 264 人内置演示数据审计的结果")
    students = {s["id"]: i for i, s in enumerate(data["students"])}
    teachers = {t["id"] for t in data["teachers"]} | {""}
    rooms = {r["id"] for r in data["rooms"]} | {""}
    sections = ({s["id"] for s in data["sections"]}
                | {"COMMON:" + a["id"] for a in data["activities"]} | {""})
    lessons = []
    for row in timetable_rows(data, result):
        if row["教师"] not in teachers or row["教室"] not in rooms or row["教学班"] not in sections:
            raise ValueError("样例出现未知资源")
        lessons.append([row["星期"], row["起始节"], row["节数"], row["课程"], row["层级"],
                        row["课型"], row["教室"], row["教师"], row["教学班"],
                        [students[s] for s in row["学生"].split(";") if s]])
    roster = [[s["id"], s["admin_class"], s["grade"]] for s in data["students"]]
    days = {g: [r["periods"] for r in sorted(data["calendar"], key=lambda row: row["day"]) if r["grade"] == g]
            for g in (11, 12)}
    engine = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"), autoescape=True)
    engine.policies["json.dumps_kwargs"] = {"ensure_ascii": False, "separators": (",", ":")}
    return engine.get_template("lab/showcase.html").render(payload=dict(roster=roster, lessons=lessons, days=days))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    page = build(json.loads(args.result.read_text(encoding="utf-8-sig")))
    with args.html.open("x", encoding="utf-8", newline="\n") as f:
        f.write(page)
