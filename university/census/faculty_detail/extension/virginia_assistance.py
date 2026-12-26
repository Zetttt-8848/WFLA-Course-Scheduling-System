"""Department-specific TA workload guidance, independent of authorized instructor rosters."""
from decimal import Decimal
import re

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "virginia_assistance.json"
URLS = {
    "sociology": "https://sociology.as.virginia.edu/sites/uva-as-sociology/files/2026-10/Sociology_Graduate_Handbook_2026-27_10.05.2026_0.pdf",
    "mesalc": "https://mesalc.as.virginia.edu/appendix-d-teaching-assistants",
    "anthropology": "https://anthropology.as.virginia.edu/sites/anthropology.as.virginia.edu/files/inline-files/Grad%20Handbook%2C%202024-25.pdf",
}
TASKS = {
    "DITA": ["attendance", "discussion", "office", "email", "reading", "section_prep",
             "team", "paper_1", "exams", "exam_review", "training"],
    "WITA": ["attendance", "writing_critique", "email", "reading", "team", "paper_1",
             "paper_2", "paper_3", "grading_meetings", "training"],
    "SCLTA": ["cofacilitation", "office", "email", "reading", "team", "phase_1", "phase_2", "phase_3",
              "grading_meetings", "training"],
}


def _numbers(text, expression):
    m = re.search(expression, text)
    check(m is not None, expression)
    return [float(t) if "." in t else int(t) for t in m.groups()]


def _sociology(pages):
    check("2026–2027" in pages[1] and "Department of Sociology" in pages[1], "Edition")
    check("undergraduate education" in pages[21] and "GTA Job Description" in pages[21], "Scope")
    office, = _numbers(pages[21], r"at least two \((\d+)\) office hours per week")
    t = pages[23]
    weeks, = _numbers(t, r"appointment lasts for (\d+) weeks")
    weekly = _numbers(t, r"three-section GTA appointment is considered to be ([\d.]+) hours a week and a"
                      r" four-section GTA appointment is considered to be ([\d.]+) hours per week")
    total = _numbers(t, r"three section GTAs work (\d+) hours \(and four section GTAs work (\d+) hours")
    busy, = _numbers(t, r"majority of the work occurs during the ([\d.]+) weeks")
    max_week, = _numbers(t, r"full-time students are limited to working a combined maximum of (\d+) hours")
    check("written approval" in t and "GSAS Dean" in t, "Approval is relevant")
    lab = _numbers(t + " " + pages[24], r"workload for a lab instructor will be between (\d+)-(\d+) hours per week")
    return {"edition": "2026-27", "appointment_weeks": weeks, "concentrated_weeks": busy, "sections": [3, 4],
            "weekly_average_hours": weekly, "semester_hours": total, "typical_min_office_hours": office,
            "all_uva_work_full_time_without_approval": max_week, "lab_typical_weekly_hours": lab}


def _mesalc(raw):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw, "html.parser")
    text = " ".join((soup.select_one("main") or soup.body).get_text(" ").split())
    grader = _numbers(text, r"I\. GRADERS Expected Weekly Work Hours: (\d+) to (\d+) on average")
    low, high, contact = _numbers(text, r"II\. TEACHING ASSISTANTS Expected Weekly Work Hours: "
                                 r"(\d+) to (\d+) on average, including (\d+) teaching/contact hours")
    size, = _numbers(text, r"no more than (\d+) students, total, in their discussion sections")
    return {"date": None, "grader_weekly_range": grader, "ta_weekly_range": [low, high],
            "ta_included_contact": contact, "discussion_total_guidance": size}


def _example(part, key):
    tasks = []
    # Read factors and printed results independently. Hours and minutes use integer minutes internally.
    for match in re.finditer(r"(\d+) (meetings|weeks|sessions|papers|exams|assignments?) [xX] "
                             r"(?:(\d+) exams [xX] )?([\d.]+) (hours?|minutes) = (\d+) hours", part):
        n, unit, repeat, duration, measure, printed = match.groups()
        per = Decimal(duration) * (60 if measure.startswith("hour") else 1) * int(repeat or 1)
        check(per == int(per) and int(n)*per == int(printed)*60, "Published task arithmetic")
        tasks.append([int(n), int(per), int(printed), measure == "minutes"])
    training, total = _numbers(part, r"Participation in Trainings (\d+) hours Total (\d+)")
    tasks.append([1, 60*training, training, False])
    check(len(tasks) == len(TASKS[key]), ("Task count", key))
    return {"tasks": dict(zip(TASKS[key], tasks, strict=True)), "published_hours": total}


def _anthropology(pages):
    check("Last Update April 11, 2022" in pages[31], "Use the printed update, not the file name")
    size, = _numbers(pages[30], r"typical discussion section has up to (\d+) students")
    check("one DITA assisting one course is three sections" in pages[30] and
          "no fixed weekly maximum" in pages[31] and "200 hours" in pages[31], "Historical guidance")
    text = (pages[31] + " " + pages[32]).replace(
        "Anthropology Graduate Student Handbook – Last Update April 11, 2022 32 ", "")
    marks = ["Here is an example of a " + key + " class" for key in TASKS]
    start = [text.index(m) for m in marks] + [len(text)]
    examples = {key: _example(text[start[i]:start[i+1]], key) for i, key in enumerate(TASKS)}
    return {"printed_update": "2022-04-11", "dita_typical_discussions": 3,
            "dita_typical_section_size_up_to": size, "examples": examples}


def collect():
    import pymupdf

    facts, sources = {}, {}
    for k, url in URLS.items():
        raw = get(url)
        if k == "mesalc":
            fact = _mesalc(raw)
        else:
            indices = [1, 21, 23, 24] if k == "sociology" else [30, 31, 32]
            with pymupdf.open(stream=raw, filetype="pdf") as f:
                pages = {i: " ".join(f[i-1].get_text().split()) for i in indices}
            fact = _sociology(pages) if k == "sociology" else _anthropology(pages)
        facts[k] = fact
        sources[k] = source_record(url, raw, fact)
    return {"school_id": "virginia.edu", "facts": facts, "sources": sources}


def validate(data):
    check(data["school_id"] == "virginia.edu" and set(data["facts"]) == set(data["sources"]) == set(URLS),
          "Scope")
    for key, url in URLS.items():
        src = data["sources"][key]
        check(src["url"] == url and src["selected_sha256"] == digest(data["facts"][key]), key)
    soc, mes, ant = [data["facts"][key] for key in URLS]
    check(soc["edition"] == "2026-27" and soc["sections"] == [3, 4] and
          soc["appointment_weeks"] == 20 and soc["concentrated_weeks"] == 15.5 and
          [Decimal(str(h))*soc["appointment_weeks"] for h in soc["weekly_average_hours"]] ==
          soc["semester_hours"] == [200, 266], "Appointment period, not classroom weeks")
    check(soc["lab_typical_weekly_hours"] == [3, 5] and soc["typical_min_office_hours"] == 2 and
          soc["all_uva_work_full_time_without_approval"] == 20, "Separate lab, office and aggregate obligations")
    check(mes == {"date": None, "grader_weekly_range": [7, 10], "ta_weekly_range": [10, 12],
                  "ta_included_contact": 3, "discussion_total_guidance": 60}, "MESALC")
    check(ant["printed_update"] == "2022-04-11" and ant["dita_typical_discussions"] == 3 and
          ant["dita_typical_section_size_up_to"] == 20 and set(ant["examples"]) == set(TASKS),
          "Historical Anthropology examples")
    differences = {}
    for key, example in ant["examples"].items():
        tasks = example["tasks"]
        check(set(tasks) == set(TASKS[key]), "Task labels")
        for name, (quantity, minutes, reported, grading) in tasks.items():
            check(all(type(x) is int and x > 0 for x in (quantity, minutes, reported)) and
                  quantity * minutes == reported * 60, (key, name))
            check(grading is name.startswith(("paper_", "phase_", "exams"))
                  and (not grading or quantity == 60), (key, "Sample grading count"))
        check(example["published_hours"] == 200, "Retain stated totals")
        differences[key] = sum(t[2] for t in tasks.values()) - example["published_hours"]
    check(differences == {"DITA": 0, "WITA": 0, "SCLTA": 10}, "Do not normalize inconsistent budgets")
    return [{"term": "AY 2026-27", "unit": "Sociology", "expected_3_section_hours": soc["semester_hours"][0],
             "expected_4_section_hours": soc["semester_hours"][1], "appointment_weeks": soc["appointment_weeks"]},
            {"term": "undated", "unit": "MESALC", "discussion_students_guidance": mes["discussion_total_guidance"],
             "included_contact_hours": mes["ta_included_contact"]},
            {"term": "Handbook 2022-04-11", "unit": "Anthropology", "illustrative_budgets": len(differences),
             "sclta_component_excess_hours": differences["SCLTA"]}]


def workload(role, papers_per_assignment=None):
    """Reconstruct a historical example. Any change in grading volume is an explicit simulation."""
    data = read(FILE)
    validate(data)
    check(isinstance(role, str) and role in TASKS, "Unsupported role")
    check(papers_per_assignment is None or (type(papers_per_assignment) is int and papers_per_assignment >= 0),
          "A nonnegative integer quantity is required")
    example = data["facts"]["anthropology"]["examples"][role]
    detail = {k: (papers_per_assignment if grading and papers_per_assignment is not None else qty) * minutes
              for k, (qty, minutes, _, grading) in example["tasks"].items()}
    return {"unit": "Anthropology", "role": role, "example_updated": "2022-04-11",
            "modified_grading_volume": papers_per_assignment, "minutes": detail,
            "total_minutes": sum(detail.values()), "printed_example_minutes": 60*example["published_hours"],
            "observed_availability": None,
            "basis": "published_example" if papers_per_assignment is None else "hypothetical_grading_volume"}


def progress_rows():
    data = read(FILE)
    yield from progress(data, validate(data), "uva_department_assistance_guidance", FILE,
                        "department_norms_and_examples_only_no_individual_assignment_or_spare_hours")


if __name__ == "__main__":
    cli(FILE, validate, collect)
