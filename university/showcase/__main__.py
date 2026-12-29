"""Publish an offline, reproducible edition of the scheduling study."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from ..coordination.rights_ui.__main__ import embedded, render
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


def companion():
    """Keep the second study available when only the overview has been downloaded."""
    page = (PUBLIC / "rights" / "index.html").read_text(encoding="utf-8")
    data = embedded(page)
    require(page == render(data), "Regenerate the enrollment comparison first")
    case = data["schools"][data["default"]]
    g, = [g for g in case["groups"] if [g["axis"], *g["labels"]] == data["focus"]]
    plan = case["plans"][g["total"]["plan"]]
    k = case["summary"]["old_verified_K"]
    require(k == plan["count"][0] and plan["lost"][0] == plan["gained"][0] > 0 and
            case["school"] == "illinois.edu", "Refresh the enrollment example")
    intro = (f'On the Illinois calendar, two synthetic plans give {k} of {case["summary"]["N"]} students '
             f'a full schedule. Yet {plan["lost"][0]} lose one and {plan["gained"][0]} gain one. '
             f'The 95% target requires {case["summary"]["target"]}.')
    return dict(RIGHTS=encoded(page.encode("utf-8")), IMPACT=intro)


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
                  LABELS=data["example"]["staff_labels"], MISSING=data["example"]["missing"], **companion())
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


def pages(source):
    refs = [f'[{n}](<{source["url"]}#page={n}>)' for n in source.get("pages", [])]
    return (" · Pages " + ", ".join(refs)) if refs else ""


def school_table(scope):
    """Keep the institutional evidence accessible without any interactive client."""
    schools = scope["schools"]
    systems = sum(s["system"] == "quarter" for s in schools)
    suffix = scope["directory"]
    review = scope["atlas"]
    labels = review["topics"]
    period = scope["review_cohort"]
    ranks = scope["ranking"]
    additions = scope["added_program_editions"]
    metrics = scope["directory_counts"]["metrics"]
    covered = sum(s["links"] for s in schools)
    listed = sum(s["entries"] for s in schools)
    require({s["staff_year"] for s in schools} == {2024} == {s["enrollment_year"] for s in schools},
            "IPEDS dates changed")
    header = f"""# Undergraduate scheduling research across {len(schools)} institutions

[Back to the case study](README.md) · [Who keeps a full schedule?](rights/) · [Ranking and ties](../university/provenance/rank_audit/) · [Campus data](../university/census/institutions.json) · [Program coverage](../university/catalogs/pathways/{suffix}/coverage.json)

The {ranks["edition"]} U.S. News National Universities study includes all ties through rank {ranks["threshold"]}. **{len(schools)-ranks["tied"]} schools rank above {ranks["cut"]} and {ranks["tied"]} share that rank.** The next position is {ranks["next"]}. A third published list agreed with the [original two-list comparison](../university/baseline/ranking.json). The publisher’s release confirms the first three positions. Its full table remains unverified.

**Formal verification is pending for all {len(schools)} institutions.** The {scope["unverified"]:,} university and scenario combinations have no verified full-campus denominator. No student-level requests or teaching assignments can be inferred from these counts.

[Read the campus notes](#campus-notes) to see which requests, rooms and teaching assignments are still missing. The [source atlas](../university/provenance/ATLAS.md) records {review["observations"]} observations from {review["urls"]} official URLs reviewed on {review["checked"]}. One Michigan page serves two purposes. An official request form cannot guarantee access.

The [request review](../university/provenance/request_supply/) on {scope["request_review"]["checked"]} adds a source for every campus. It explains why a choice, a waitlist entry and an accepted place can represent different events. Students who received nothing must still be counted.

## A calendar is only one constraint

{systems} universities use quarters and {len(schools) - systems} use semesters in this study. Select an institution for its IPEDS reporting unit. Follow an instruction date to check the university source. Some sources describe one part of an institution or the nearest calendar boundary. [Calendar notes](../university/policies/profiles.json) retain those qualifications.

Headcounts use 2024 reporting units, while instruction dates are for fall 2026. Instructional staff can teach at multiple levels. A directory entry may describe a major, a concentration or a joint program. A link or sample plan provides evidence of a program, without establishing a student's actual requirements.

The [directory](../university/catalogs/pathways/{suffix}/) links **{covered:,} of {listed:,} admissions entries across multiple editions**. The total for fall 2026 alone is unknown. The other measures were each checked at {metrics["sample"]["checked_schools"]} schools. They include {metrics["named_list"]["program_ids"]:,} entries with course lists, {metrics["sample"]["program_ids"]:,} with sample plans, {metrics["sample_with_year_code"]["program_ids"]:,} with a course code tied to a year and {metrics["sample_with_four_year_codes"]["program_ids"]:,} with codes in all four years of the same sample.

The [initial review](../university/catalogs/pathways/reach14/evidence.md), [follow-up](../university/catalogs/pathways/reach15/evidence.md) and [nine identity checks](../university/catalogs/pathways/{suffix}/review.csv) found direct sources for **{period["linked"]} of {period["reviewed"]} previously unlinked entries** at {period["schools"]} schools. Of those, {period["current"]} have fall 2026 or 2026–27 sources, {period["historical"]} earlier editions, {period["cohort"]} a specific entry cohort, {period["future"]} future programs and {period["undated"]} undated material. These categories overlap for {period["multiple"]} entries.

The latest review adds {additions["status"]["current"]} current Penn link and {additions["status"]["historical"]} historical Carnegie Mellon links. The extra four-year example comes from **2008–10**. The [remaining five IDs](../university/catalogs/pathways/{suffix}/remaining.csv) include four conflicting identities and one graduate program. All stay in the denominator. Open a campus below for the direct sources, earlier leads and selected terms.

**Try one example.** Two classes in a USC architecture plan appear [ten minutes apart on Monday](../university/catalogs/pathways/reach15/fall.md). Room locations and student permissions remain unknown. [Comparing three degrees](../university/catalogs/pathways/reach15/college.md) also uncovers two semesters where the printed units exceed the listed amounts by one.

| Institution · IPEDS | Calendar | Instruction dates | Undergraduates | Instructional staff | Linked / listed entries | Sample plans | Codes in all 4 years |
|---|---|---|---:|---:|---:|---:|---:|"""
    result = [header]
    for school in schools:
        def date_link(field, index):
            date = school[field]
            return f"[{date[5:]}](<{school['calendar'][index]}>)" if date else "Unknown"

        label = f"[{school['name']}](https://nces.ed.gov/collegenavigator/?id={school['unit']})"
        row = (label, school["system"].title(), date_link("first", 0) + " – " + date_link("last", -1),
               f"{school['undergrads']:,}", f"{school['instructors']:,}", f"{school['links']} / {school['entries']}",
               *("Unknown" if school[k] is None else str(school[k]) for k in ("samples", "four_year")))
        require(all("|" not in item for item in row), "Unexpected Markdown delimiter")
        result.append("| " + " | ".join(row) + " |")
    result.append("\nDates use month-day format. Unknown values stay distinct from observed zeros. Counts of sample plans refer to directory entries with sample-plan evidence in the frozen snapshot.")
    result.extend(["", "## Campus notes", "",
                   "Expand a university for its calendar boundary, unresolved questions and official sources. "
                   "These are project summaries of the reviewed pages. Publication dates, levels and access rules vary. "
                   "Some links require university sign-in."])
    for s in schools:
        request, rank = s["request"], s["ranking"]
        result.extend(["", "<details>", f"<summary>{escape(s['name'])}</summary>", "",
                       f'**Rank {rank["rank"]}** · [{rank["kind"]}](<{rank["url"]}>)', "",
                       f'**Registration evidence.** [{request["locator"]}](<{request["url"]}>) · {request["period"]}. '
                       f'{request["signal"]} **Missing records.** {request["required"]}', "",
                       f"**Fall calendar.** {s['timing']}", "", f"**Still unverified.** {s['need']}", ""])
        for page in s["pages"]:
            topics = " and ".join(labels[n["area"]] for n in page["notes"])
            description = " ".join(n["text"] for n in page["notes"])
            result.append(f"- [{topics}](<{page['url']}>) — {description}")
        if s["programs"]:
            result.extend(["", "**Program review** · Previously unlinked entries at this campus", ""])
        for item in s["programs"]:
            title = item["name"].replace("*", r"\*")
            links = [f'[{ref["label"]}](<{ref["url"]}>)' + pages(ref) for ref in item["references"]]
            sources = ", ".join(links) or ("Graduate program excluded" if item["status"] == "excluded"
                                           else "Conflicting program identity")
            result.append(f'- [{title}](<{item["directory"]}>) · {sources}. {item["caption"]}')
            if pending := item.get("candidate"):
                result.append(f'  - [Earlier lead](<{pending["url"]}>) · Kept for comparison and excluded from counts.')
            if check := item.get("recheck"):
                for src in check["checks"]:
                    edition = src["edition"] or "undated"
                    result.append(f'  - [Identity check · {edition}](<{src["url"]}>) · {src["section"]}'+pages(src))
                if check.get("kind") == "load_only":
                    result.append("  - Term loads in course units · " + " → ".join(str(v[2]) for v in check["terms"]))
                if check.get("kind") == "sample":
                    result.append("  - A missing term in the list below means no course code was selected for it.")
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
