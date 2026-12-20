"""Harvard, Duke, Princeton and Virginia. Specific program rules, sample grids and offerings."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import re

from ...model import BASE, digest, packed, read_json, write_json
from ...plans.collect import candidates
from ...plans.parse import text
from ...verify import require
from ..fetch import CACHE, fetch, file, load
from ..records import provenance
from .rules import D, H, P, V, RULES

VERSION = "departments-partial-paths-v1"
RELEASE = BASE / "pathways/departments/data.json"
SEAL = "cc016afef8c20af8252f8e7f68a3e08fdfbf9f074f09f8f2ea01c227de30af3c"
URL = {
    H: {
        "requirements": "https://csadvising.seas.harvard.edu/concentration/requirements/",
        "samples": "https://csadvising.seas.harvard.edu/concentration/courses/sample-schedule/",
    },
    D: {
        "bs": "https://cs.duke.edu/undergraduate/degrees/BS",
        "ab": "https://cs.duke.edu/undergraduate/degrees/BA",
        "legacy_bs": "https://cs.duke.edu/undergraduate/degrees/archived_BS",
        "legacy_ab": "https://cs.duke.edu/undergraduate/degrees/archived_BA",
        "numbering": "https://registrar.duke.edu/registration/overview/",
        "sections": "https://cs.duke.edu/classes/2026-fall",
    },
    P: {
        "requirements": "https://www.cs.princeton.edu/ugrad/undergraduate-degrees-requirements",
        "iw": "https://www.cs.princeton.edu/ugrad/getting-started",
        "offerings": "https://www.cs.princeton.edu/ugrad/planned-course-offerings-2026-27",
    },
    V: {
        "major": "https://economics.virginia.edu/overview-major",
        "calculus": "https://economics.virginia.edu/calculus-requirement",
        "concentrations": "https://economics.virginia.edu/concentrations",
    },
}
EDITIONS = {
    H: {"requirements": None, "samples": "Fall 2021 requirements"},
    D: {"bs": "from Fall 2026", "ab": "from Fall 2026", "legacy_bs": "2019 to pre-Fall 2026",
        "legacy_ab": "2019 to pre-Fall 2026", "numbering": None, "sections": "Fall 2026"},
    P: {"requirements": "class of 2025 onward", "iw": "class of 2026, 2027, 2028 onward",
        "offerings": "Fall 2026 and Spring 2027"},
    V: {"major": None, "calculus": "from 2024-08-01", "concentrations": None},
}
ROOMS = {"Biological Sciences 111", "Bryan Center Griffith Theater", "FITZPATRICK SCHICIANO B 1466",
         "French Science 2231", "French Science 4233", "Gross Hall 103", "Gross Hall 107",
         "Hock Plaza 10089", "Hudson Hall 207", "Hudson Hall 212", "Hudson Hall 216",
         "LSRC A155", "LSRC A156", "LSRC A247", "LSRC D106", "LSRC D243", "Nanaline Duke 147",
         "Old Chemistry 119", "Old Chemistry 201", "Perkins 217", "Perkins LINK 060 (Classroom 1)",
         "Perkins LINK 071 (Classroom 5)", "Physics 130", "Physics 205", "Social Sciences 139",
         "Teer 203", "Wilkinson 126", "Wilkinson 130", "Wilkinson Auditorium 021"}


def programs(school):
    name = "Economics" if school == V else "Computer Science"
    return [{"program_id": x["program_id"], "name": name, "degree": x["degree"], "unit_ids": x["unit_ids"]}
            for x in candidates(school) if x["name"] == name]


def parse_harvard(doc):
    result = []
    titles = {"Basic Plan": "basic", "Honors Plan": "honors", "Joint Concentrator": "joint",
              "Mind, Brain, Behavior Program": "MBB"}
    for index, table in enumerate(doc.xpath("//table"), 1):
        heading = text(table.xpath("preceding::*[self::h2 or self::h3 or self::h4][1]")[0])
        terms = []
        for i, tr in enumerate(table.xpath(".//tr"), 1):
            if not tr.xpath("./td"):
                continue
            code, first, second, advanced, ordinal, term, note = (text(c) for c in tr.xpath("./td"))
            options = code.split(" or ")
            require(all(re.fullmatch(r"(?:CS|Math|Neuro|AM|PSY|MBB|Stat|ES) (?:\d+[a-z]?|M[ab])", c)
                        for c in options), "new course pattern")
            label, season = term.lower().rsplit(" ", 1)
            year = ["first year", "sophomore", "junior", "senior"].index(label) + 1
            require(int(ordinal) == 2 * year - 1 + ["fall", "spring"].index(season), "year conflict")
            require(advanced in {"", "Advanced Computer Science"}, "advanced code")
            require(note in {"", "P/F OK", "P/F or Sat/Unsat OK", "Sat/Unsat or P/F OK",
                             "Sat/Unsat or P/F for CS50 OK"}, "new grading note")
            terms.append({"row": i, "year": year, "season": season, "semester": int(ordinal),
                          "one_of": options, "requirements": [first or None, second or None],
                          "advanced": bool(advanced), "grading_note": note or None})
        result.append({"table": index, "track": titles[heading], "rows": terms})
    return result


def parse_princeton(doc):
    paragraphs = [text(p) for p in doc.xpath("//article//p")]
    out = []
    for pos, term in ((3, "Fall 2026"), (5, "Spring 2027")):
        require(term in paragraphs[pos - 2], "term mismatch")
        groups = re.fullmatch(r"Undergraduate\s*:\s*(.*?)\s+Graduate:\s*(.*)", paragraphs[pos - 1])
        require(groups, "missing audience")
        for audience, tokens in zip(("undergraduate", "graduate"), groups.groups()):
            for j, token in enumerate(re.split(r",\s*", tokens), 1):
                require(re.fullmatch(r"\d{3}[AB]?\*?", token), "offering code")
                out.append({"paragraph": pos, "term": term, "audience": audience, "position": j,
                            "code": "COS " + token.rstrip("*"), "independent_or_thesis": token.endswith("*")})
    return out


def clock(value):
    match = re.fullmatch(r"([1-9]|1[0-2]):([0-5]\d)(AM|PM)", value)
    require(match, "unknown time")
    hour = int(match[1]) % 12 + 12 * (match[3] == "PM")
    return f"{hour:02}:{match[2]}"


def duke_schedule(line):
    if line == "Schedule:":
        return None
    m = re.fullmatch(r"Schedule: (TTH|MWF|MW|WF|F|T) (\S+) - (\S+) (.+)", line)
    require(m and m[4] in ROOMS, "unreviewed meeting or room")
    start, end = clock(m[2]), clock(m[3])
    require(end > start, "invalid time")
    return {"days": "TR" if m[1] == "TTH" else m[1], "start": start, "end": end, "room": m[4]}


def duke_type(number):
    return ("special_0_99" if number < 100 else "undergraduate" if number < 500 else
            "graduate_open_advanced" if number < 700 else "graduate_only")


def parse_duke(doc):
    require("2026 Fall Term Classes" in text(doc.xpath("//h1")[0]), "Duke term")
    for position, p in enumerate(doc.xpath("//article//p"), 1):
        key = text(p.xpath("./strong")[0]).split()[0]
        m = re.fullmatch(r"(\d{2,3})([A-Z]{0,2})\.(\d{2,3})", key)
        require(m and m[2] in {"", *RULES[D]["numbering"]["suffixes"]}, "section")
        sched, = [text(v) for v in p.xpath("./sup") if text(v).startswith("Schedule:")]
        yield {"paragraph": position, "code": "COMPSCI " + m[1] + m[2], "section": m[3],
               "term": "Fall 2026", "suffix": m[2] or None, "numbering": duke_type(int(m[1])),
               "meeting": duke_schedule(sched)}


def report(school, data):
    stats = {"directory": len(candidates(school)), "linked_directory_ids": len(programs(school)),
             "modeled_programs": None, "tested_programs": None}
    if school == H:
        rows = [r for plan in data["samples"] for r in plan["rows"]]
        stats.update(grids=len(data["samples"]), course_slots=len(rows),
                     distinct_codes=len({c for r in rows for c in r["one_of"]}),
                     explicit_alternatives=sum(len(r["one_of"]) > 1 for r in rows),
                     plans_all_four_years=sum(len({r["year"] for r in p["rows"]}) == 4 for p in data["samples"]))
    elif school == P:
        out = {}
        for term in ("Fall 2026", "Spring 2027"):
            rows = [item for item in data["offerings"] if item["term"] == term]
            ug = [r for r in rows if r["audience"] == "undergraduate"]
            out[term] = {"undergraduate": len(ug), "graduate": len(rows) - len(ug),
                         "independent_or_thesis_ug": sum(r["independent_or_thesis"] for r in ug)}
        stats["planned"] = out
    elif school == D:
        rows = data["sections"]
        stats.update(sections=len(rows), timed=sum(r["meeting"] is not None for r in rows),
                     numbering=dict(Counter(r["numbering"] for r in rows)),
                     timed_undergraduate=sum(bool(r["meeting"]) and r["numbering"] == "undergraduate" for r in rows),
                     away_suffix=sum(r["suffix"] == "A" for r in rows),
                     lab_or_discussion_suffix=sum(r["suffix"] in ("L", "D") for r in rows))
    elif school == V:
        choices = data["rules"]["concentrations"]
        stats.update(optional_concentrations=len(choices), general_menu_items=sum(len(m["options"])
                                                                               for m in choices.values()))
    return stats


def build(cache, path, refresh=False):
    from lxml import html
    require(not path.exists(), "new file required")
    if refresh:
        fetch([u for school in URL.values() for u in school.values()], cache)
    previous = read_json(RELEASE)["schools"] if RELEASE.exists() else {}
    result = {}
    for school, urls in URL.items():
        sources = {}
        for k, u in urls.items():
            old = previous.get(school, {}).get("sources", {}).get(k)
            s = provenance(u, load(cache, u), file(cache, u), old)
            s["edition"] = EDITIONS[school][k]
            require(not old or s == old, "new source version requires review")
            sources[k] = s
        data = {"sources": sources, "programs": programs(school), "rules": RULES[school]}
        if school == H:
            data["samples"] = parse_harvard(html.fromstring(load(cache, urls["samples"]).decode("utf-8")))
        if school == P:
            data["offerings"] = parse_princeton(html.fromstring(load(cache, urls["offerings"]).decode("utf-8")))
        if school == D:
            data["sections"] = list(parse_duke(html.fromstring(load(cache, urls["sections"]).decode("utf-8"))))
        data["summary"] = report(school, data)
        result[school] = data
    path.parent.mkdir(exist_ok=True, parents=True)
    write_json(path, {"schema": VERSION, "schools": result})


def load_profiles(path=RELEASE):
    require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "snapshot changed")
    return read_json(path)["schools"]


def verify(path=RELEASE):
    schools = load_profiles(path)
    require(read_json(path)["schema"] == VERSION and set(schools) == set(URL), "school scope")
    for school, data in schools.items():
        require(data["programs"] == programs(school) and data["rules"] == RULES[school], "directory or rule")
        require(set(data["sources"]) == set(URL[school]), "source keys")
        for k, src in data["sources"].items():
            date.fromisoformat(src["accessed"])
            require(src["url"] == URL[school][k] and src["edition"] == EDITIONS[school][k] and
                    re.fullmatch("[0-9a-f]{64}", src["sha256"]), "source review")
        require(data["summary"] == report(school, data), "counts")
    for row in schools[D]["sections"]:
        number = int(re.match(r"COMPSCI (\d+)", row["code"])[1])
        require(row["numbering"] == duke_type(number), "level")
        if (m := row["meeting"]):
            require(m["room"] in ROOMS and m["start"] < m["end"], "meeting")
    for school, key, columns in [(D, "sections", ("code", "section")),
                                  (P, "offerings", ("term", "audience", "code"))]:
        items = schools[school][key]
        require(len({tuple(r[k] for k in columns) for r in items}) == len(items), "duplicate")
    for sample in schools[H]["samples"]:
        for row in sample["rows"]:
            require((row["semester"] + 1) // 2 == row["year"], "sample mismatch")
    return {school: profile["summary"] for school, profile in schools.items()}


def progress_rows():
    for school, period in [(H, "Fall 2021 requirements"), (D, "Fall 2026"), (P, "2026-27 planned"),
                           (V, "undated_and_2024-08-01")]:
        yield {"school_id": school, "term": period, "scenario_id": "department_curriculum_evidence",
               "run_id": VERSION, "status": "reference_only", "evidence_type": "real_partial",
               "coverage": load_profiles()[school]["summary"],
               "blocker": "cohort_specific_partial_rules_no_live_enrollment_or_approval",
               "artifact_path": "university/catalogs/pathways/departments/data.json"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.out:
        build(args.cache, args.out, args.fetch)
    elif args.fetch:
        parser.error("--out required")
    print(packed(verify(args.out or RELEASE)))
