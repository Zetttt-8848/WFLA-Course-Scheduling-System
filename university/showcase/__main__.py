"""Publish an offline, reproducible edition of the scheduling study."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from .data import HIGHLIGHT, ROOT, build, pick, require
from .figures import recovery, week

PUBLIC = ROOT.parent / "showcase"
SOURCES = PUBLIC / "src"
BRANCH = "codex/top40-undergrad-scheduling"
REPO = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
VERSION = REPO + "/tree/" + BRANCH
MARK = ROOT / "web" / "static" / "mark.svg"


def text(path):
    return path.read_text(encoding="utf-8").strip()


def encoded(value):
    return b64encode(value).decode("ascii")


def script_hash(script):
    return "'sha256-" + encoded(sha256(script.encode("utf-8")).digest()) + "'"


def literal(data):
    packed = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return packed.replace("&", r"\u0026").replace("<", r"\u003c").replace(">", r"\u003e")


def publish(data):
    js = text(SOURCES / "study.js")
    css = text(SOURCES / "study.css")
    raw = literal(data)
    js_hash = script_hash("\n" + js + "\n")
    policy = ("default-src 'none'; base-uri 'none'; form-action 'none'; img-src data:; "
              "style-src 'unsafe-inline'; script-src " + js_hash + " " + script_hash(raw))
    panel, row = pick(data["matrix"], HIGHLIGHT)
    k, n = panel["complete"] - row["affected"] + row["r95"], panel["n"]
    fields = dict(SECURITY=policy, MARK="data:image/svg+xml;base64," + encoded(text(MARK).encode("utf-8")),
                  CSS=css, JS=js, REPO=VERSION, DATA=raw,
                  CORE_K=f"{k:,}", CORE_N=f"{n:,}", CORE_PCT=f"{100 * k / n:.1f}%",
                  EVENTS=f"{data['matrix']['events']:,}", SECTIONS=len(data["matrix"]["sections"]),
                  PANELS=len(data["matrix"]["panels"]), EMPTY=data["totals"]["empty"],
                  EXPOSED=f"{data['totals']['exposed']:,}", SCHOOLS=len(data["scope"]["schools"]),
                  CELLS=f"{data['scope']['unverified']:,}", SNAPSHOT=data["scope"]["directory"],
                  PAGES=data["scope"]["atlas"]["urls"], NOTES=data["scope"]["atlas"]["observations"],
                  CHECKED=data["scope"]["atlas"]["checked"],
                  LABELS=data["example"]["staff_labels"], MISSING=data["example"]["missing"])
    template = text(SOURCES / "page.html")
    slot = r"@@([A-Z_]+)@@"
    require(set(re.findall(slot, template)) == set(fields), "Template fields changed")
    for href in re.findall(r'href="@@REPO@@/([^"]*)"', template):
        href = href.replace("@@SNAPSHOT@@", fields["SNAPSHOT"])
        require((ROOT.parent / href).exists(), "Unknown project reference " + href)
    template = re.sub(r'@@REPO@@(/[^"]+\.(?:py|md|json))"', REPO + "/blob/" + BRANCH + r'\1"', template)
    page = re.sub(slot, lambda m: str(fields[m[1]]), template)
    require("</script" not in js.lower() and "</style" not in css.lower(), "Unsafe inline source")
    require("<script>\n" + js + "\n</script>" in page, "CSP and template disagree")
    return page + "\n"


def artifacts(data):
    return {"index.html": publish(data), "week.svg": week(data),
            "recovery.svg": recovery(data), "schools.md": school_table(data["scope"])}


def school_table(scope):
    """Keep the institutional evidence accessible without any interactive client."""
    schools = scope["schools"]
    systems = sum(s["system"] == "quarter" for s in schools)
    suffix = scope["directory"]
    review = scope["atlas"]
    labels = review["topics"]
    period = scope["review_cohort"]
    covered = sum(s["links"] for s in schools)
    listed = sum(s["entries"] for s in schools)
    require({s["staff_year"] for s in schools} == {2024} == {s["enrollment_year"] for s in schools},
            "IPEDS dates changed")
    header = f"""# Undergraduate scheduling research across {len(schools)} institutions

[Back to the case study](README.md) · [Ranking and ties](../university/baseline/ranking.json) · [Campus data](../university/census/institutions.json) · [Program coverage](../university/catalogs/pathways/{suffix}/coverage.json)

The study includes all ties through 40th place in a working reconstruction of the 2027 U.S. News National Universities list. Two secondary sources agreed. Direct verification of the full original list remains open.

**Formal verification is pending for all {len(schools)} institutions.** The {scope["unverified"]:,} university and scenario combinations have no verified full-campus denominator. No student-level requests or teaching assignments can be inferred from these counts.

[Read the campus notes](#campus-notes) to see which requests, rooms and teaching assignments are still missing. The [source atlas](../university/provenance/ATLAS.md) records {review["observations"]} observations from {review["urls"]} official URLs reviewed on {review["checked"]}. One Michigan page serves two purposes. An official request form cannot guarantee access.

## A calendar is only one constraint

{systems} universities use quarters and {len(schools) - systems} use semesters in this study. Select an institution for its IPEDS reporting unit. Follow an instruction date to check the university source. Some sources describe one part of an institution or the nearest calendar boundary. [Calendar notes](../university/policies/profiles.json) retain those qualifications.

Headcounts use 2024 reporting units, while instruction dates are for fall 2026. Instructional staff can teach at multiple levels. A directory entry may describe a major, a concentration or a joint program. A link or sample plan provides evidence of a program, without establishing a student's actual requirements.

The [current directory](../university/catalogs/pathways/{suffix}/) links **{covered:,} of {listed:,} entries** to material spanning several editions. The [initial review](../university/catalogs/pathways/reach14/evidence.md) and [follow-up](../university/catalogs/pathways/{suffix}/evidence.md) found direct sources for {period["linked"]} of {period["reviewed"]} previously unlinked entries. Of those, {period["current"]} have fall 2026 or 2026–27 evidence and {period["future"]} describe future programs. Open a campus below to see the sources and unresolved cases.

**Try one example.** Two classes in a USC architecture plan appear [ten minutes apart on Monday](../university/catalogs/pathways/{suffix}/fall.md). Room locations and student permissions remain unknown. [Comparing three degrees](../university/catalogs/pathways/{suffix}/college.md) also uncovers two semesters where the printed units exceed the listed amounts by one.

| Institution · IPEDS | Calendar | Instruction dates | Undergraduates | Instructional staff | Linked / listed entries | Sample plans |
|---|---|---|---:|---:|---:|---:|"""
    result = [header]
    for school in schools:
        def date_link(field, index):
            date = school[field]
            return f"[{date[5:]}](<{school['calendar'][index]}>)" if date else "Unknown"

        label = f"[{school['name']}](https://nces.ed.gov/collegenavigator/?id={school['unit']})"
        row = (label, school["system"].title(), date_link("first", 0) + " – " + date_link("last", -1),
               f"{school['undergrads']:,}", f"{school['instructors']:,}", f"{school['links']} / {school['entries']}",
               "Unknown" if school["samples"] is None else str(school["samples"]))
        require(all("|" not in item for item in row), "Unexpected Markdown delimiter")
        result.append("| " + " | ".join(row) + " |")
    result.append("\nDates use month-day format. Unknown values stay distinct from observed zeros. Counts of sample plans refer to directory entries with sample-plan evidence in the frozen snapshot.")
    result.extend(["", "## Campus notes", "",
                   "Expand a university for its calendar boundary, unresolved questions and official sources. "
                   "These are project summaries of the reviewed pages. Publication dates, levels and access rules vary. "
                   "Some links require university sign-in."])
    for s in schools:
        result.extend(["", "<details>", f"<summary>{escape(s['name'])}</summary>", "",
                       f"**Fall calendar.** {s['timing']}", "", f"**Still unverified.** {s['need']}", ""])
        for page in s["pages"]:
            topics = " and ".join(labels[n["area"]] for n in page["notes"])
            description = " ".join(n["text"] for n in page["notes"])
            result.append(f"- [{topics}](<{page['url']}>) — {description}")
        if s["programs"]:
            result.extend(["", "**Program review** · Previously unlinked entries at this campus", ""])
        for item in s["programs"]:
            title = item["name"].replace("*", r"\*")
            links = [f'[{ref["label"]}](<{ref["url"]}>)' for ref in item["references"]]
            sources = ", ".join(links) or "No direct link confirmed"
            result.append(f'- [{title}](<{item["directory"]}>) · {sources}. {item["caption"]}')
            if pending := item.get("candidate"):
                result.append(f'  - [Candidate source](<{pending["url"]}>) · Excluded from evidence counts. '
                              'Indexed documents may have moved or expired.')
            if plan := item.get("semester_check"):
                result.append(f'  - [Separate {plan["edition"]} unit comparison](<{plan["source"]}>) · '
                              f'{len(plan["terms"])} numbered semesters, {plan["units"]} printed units. '
                              'The school uses ordinal labels. No seasons were assigned.')
            for ref in item["references"]:
                if ref["sample"]:
                    cells = [f"Year {year} {term} · {code}" for year, term, code in ref["sample"]]
                    result.append("  - Selected courses (" + ref["label"] + ") · " + " → ".join(cells))
        result.extend(["", "</details>"])
    return "\n".join(result) + "\n"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if published files differ")
    args = parser.parse_args()
    for name, body in artifacts(build()).items():
        output = PUBLIC / name
        if args.check:
            require(output.read_text(encoding="utf-8") == body, "Regenerate showcase/" + name)
        else:
            output.write_bytes(body.encode("utf-8"))
        print(f"showcase/{name}  {len(body.encode('utf-8')):,} bytes  {sha256(body.encode('utf-8')).hexdigest()}")


if __name__ == "__main__":
    main()
