"""Publish a checked local HTML file and a matching Markdown entry point."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from .data import HASHES, PATHS, ROOT, build, check


HERE = Path(__file__).resolve().parent
PUBLIC = ROOT.parent / "showcase" / "decisions"
PROJECT = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
BRANCH = "codex/top40-undergrad-scheduling"
DOWNLOAD = PROJECT + "/raw/refs/heads/" + BRANCH + "/showcase/decisions/index.html"
TREE = PROJECT + "/tree/" + BRANCH + "/showcase/decisions"
EMBED = re.compile(r'<script type="application/json" id="records">([^<]+)</script>')


def encode(value):
    return b64encode(value).decode("ascii")


def prepare(data):
    # Escape the JSON for an inert raw-text element. Rendering accepts only the
    # five pinned public archives. The page never loads user-supplied records.
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    for ch in "<>&\u2028\u2029":
        body = body.replace(ch, "\\u%04x" % ord(ch))
    return body


def render(data):
    body = prepare(data)
    script = (HERE / "story.js").read_text("utf8").strip()
    css = (HERE / "paper.css").read_text("utf8").strip()
    logo = (ROOT / "web" / "static" / "mark.svg").read_text("utf8").strip()
    check("</script" not in script.lower() and "</style" not in css.lower(), "Unsafe resource")
    values = dict(SCRIPT=script, STYLE=css, MARK="data:image/svg+xml;base64," + encode(logo.encode()),
                  DIGEST=encode(sha256(script.encode("utf8")).digest()), DATA=body, REPO=TREE,
                  LIMIT="<strong>Campus-wide 95% · Unverified</strong><span>Real demand, eligibility and "
                        "authorized resources are incomplete. The institutional result stays blank.</span>")
    for tag, key in zip("BAVUM", ("berkeley", "austin", "control", "irvine", "mobility"), strict=True):
        directory = PATHS[key].relative_to(ROOT.parent).parent.as_posix()
        values[tag] = f"{PROJECT}/blob/{BRANCH}/{directory}"
    template = (HERE / "page.html").read_text("utf8").strip()
    check(set(re.findall(r"@@(\w+)@@", template)) == set(values), "Template drift")
    page = re.sub(r"@@(\w+)@@", lambda m: values[m[1]], template) + "\n"
    check(EMBED.findall(page) == [body] and "@@" not in page, "Bad archive embedding")
    return page


def note(data):
    b, a, u = (data[k] for k in ("berkeley", "austin", "irvine"))
    plan = next(p for p in b["parents"] if p["id"] == 222)
    trial = {t["code"]: t for t in plan["trials"]}
    original = trial["MW-1020-1110"]
    later = trial["W-1200-1110"]
    both = trial["W-1110-1200"]
    swap = trial["W-1110-1020"]
    outcomes = b["states"]
    totals = a["totals"]
    sample = next(c for c in a["cells"] if (c["edition"], c["rotation"], c["walk"], c["N"], c["q"])
                  == ("syllabus", "calendar_week", 10, 120, 16))
    residual = sample["stages"]["residual"]
    stages = "\n".join(f'| {label} | {r["complete"]} | {r["recovered"]} | {r["first"]} | {r["pending"]} |'
                       for label, r in zip(("Hold for review", "Replace the signature course",
                                            "Reconsider all six slots", "Fill remaining places"),
                                           sample["stages"].values(), strict=True))
    feb, may = u["feb"], u["may"]
    rows = "\n".join(
        f'| {d["date"]} | {d["closed"]} | {d["aligned_max"]} | {d["aligned_repeated_sum"]:,} | '
        f'{d["aligned_once_sum"]:,} | {d["aligned_repeated_sum"] - d["aligned_once_sum"]:,} |'
        for d in u["dates"])
    check(original["transfers"] == 13 and original["gap"] == 10 and
          later["conditional"] == both["conditional"] == plan["before"] and
          totals["worse"] == totals["recovered"] and data["releases"] == HASHES, "Narrative drift")
    return f"""# Three decisions that change a timetable

**Can the instructor get there? Who regains a schedule? How many seats are available?** Try one decision at a time. The figures and conclusions are readable here on GitHub.

[Download the interactive HTML]({DOWNLOAD}) · [Reproduce the comparisons](../../university/showcase/decisions/) · [More scheduling studies](../)

Open the downloaded file in a recent browser. It runs offline, including every comparison and the JSON export. Evidence links open separately online.

**No school in this study has a verified university-wide 95% result.** Berkeley and Austin use simulated enrollments under public constraints. Irvine uses historical records and an explicit hypothetical reservation rule. Real campus demand, eligibility and authorized capacity are incomplete.

## 01 · Berkeley · Five minutes short

On {original['transfers']} Wednesdays, a teaching label appears in ECON 375 in Evans 648 until 17:00 and in ECON 100A in Wheeler 150 from 17:10. If it represents the same instructor and travel takes 15 minutes, the original plan fails. The study keeps all 5,431 lecture requests across six rosters.

![Berkeley scheduling controls showing a ten-minute transfer against a fifteen-minute requirement.](berkeley.png)

**Try plan #{plan['id']}.** Start from {plan['before']:,} complete schedules among {plan['N']:,} simulated people, before enforcing the transfer. Change only Wednesday and leave Monday alone.

| 100A / 140 booking | Wednesday gap | Outcome | Finish later | More long breaks |
| --- | ---: | --- | ---: | ---: |
| 17:00 / 18:30 | {original['gap']} min | Transfer fails | — | — |
| 20:00 / 18:30 | {later['gap']} min | Keeps {later['conditional']:,} conditionally | {later['student']['students_later']} | {later['student']['students_more_long_gaps']} |
| 18:30 / 20:00 | {both['gap']} min | Keeps {both['conditional']:,} conditionally | {both['student']['students_later']} | {both['student']['students_more_long_gaps']} |
| 18:30 / 17:00 | {swap['gap']} min | Short by {swap['match']['deficit']} protected memberships | — | — |

A dash means the student outcome was unavailable. Both conditional moves add {later['staff_long_gap_change']} long staff breaks of at least 90 minutes. The {plan['N']-plan['before']:,} previously unserved remain in the denominator. Nine request groups still fall below the descriptive 95% line.

The explorer retains {len(b['parents'])} plans × {len(plan['trials'])} choices = **{b['count']:,} comparisons**. In order of first finding, {outcomes['room_overlap']} have room overlaps, {outcomes['teaching_conflict']} fail the transfer, {outcomes['outside_eligibility_unknown']} require unresolved external permissions and {outcomes['membership_shortfall']} cannot retain earlier recipients. The remaining {outcomes['conditional_only']} keep earlier recipients conditionally across {b['with_option']} plans. No permissions have been established.

[Berkeley v3c study](../../university/berkeley/transfer_followup/) · [Source records and design](../../university/berkeley/transfer_followup/DESIGN.md) · [Independent review](../../university/berkeley/transfer_followup/review.py)

## 02 · Austin · Who came back?

A 17-credit Neuroscience and Computer Science schedule faces new event and calendar obligations. Try the syllabus edition with calendar-week labs, {sample['walk']} extra transfer minutes, {sample['N']} applicants and a hypothetical net quota of {sample['q']} per CS pool. All {sample['affected']} previously complete positions go on hold.

| Rule | Complete | Recovered | First schedule | Still on hold |
| --- | ---: | ---: | ---: | ---: |
{stages}

![The Austin sample separates recovered applicants, first schedules and people still waiting.](austin.png)

**{residual['complete']} complete schedules include only {residual['recovered']} recoveries.** The other {residual['first']} go to previously unserved positions. The study keeps unaffected placements and teaching periods fixed. A separate four-event ticket test grants no admissions.

Across {len(a['cells'])} overlapping samples, {totals['N']:,} simulated positions include {totals['before']:,} previously complete schedules. The stricter screen affects {totals['affected']:,}. **{totals['recovered']:,} recover and {totals['pending']:,} remain on hold.** The {totals['first']:,} first schedules are reported separately. Stage four reaches the initial arithmetic ceiling in {totals['tight']} samples.

**Could switching sections help?** The other {len(a['cells'])-totals['tight']} samples appear to have room for {totals['first_limit']-totals['first']} more placements. A [later check](../../university/longhorn/neuro_follow/mobility/RESULTS.md) lets every recipient switch while keeping all eight personal protections. Two CS pools and a biology room interval each allow q people. The two returning groups already use at least 2q and q units. Each extra person needs at least one more, so the verified additional capacity is **zero**.

All {totals['recovered']:,} returning positions have more long breaks than in the original plan (v1), even though every one meets the previous plan’s eight protections (v1b). The classroom measures cannot establish actual wellbeing or academic difficulty.

[Austin v1c results](../../university/longhorn/neuro_follow/events/RESULTS.md) · [Earlier workload controls](../../university/longhorn/neuro_follow/RESULTS.md) · [Independent review](../../university/longhorn/neuro_follow/events/review.py)

## 03 · Irvine · One class, many codes

The same quarter appears in four snapshots totaling {sum(d['codes'] for d in u['dates']):,} printed class records. A closed group has reciprocal same-class notices. Only groups with an agreeing maximum enter the sums below. Both sums describe printed limits. Neither establishes free seats.

| Spring 2014 snapshot | Closed groups | Equal limits | Per code | Per group | Difference |
| --- | ---: | ---: | ---: | ---: | ---: |
{rows}

**Try the February 28 seminar reserve.** Twelve University Studies 7 seminars list {feb['max_sum']} places and {feb['enrollments']} enrollments. The subtraction gives {feb['max_sum']-feb['enrollments']}. Three seminars admit new students only. The other nine have 54 enrollments and reserve ten places each.

![The February 28 reservation experiment shows how the result changes with the unknown mix of new students.](irvine.png)

Let *x* be the number of new students already enrolled in those nine sections. If each counts toward the minimum and no other restriction applies, the remaining reserve is 90 − *x*. That leaves **180 − 54 − (90 − *x*) = {u['lo']} + *x*** potential continuing places. All {u['hi']-u['lo']+1} integer outcomes from {u['lo']} to {u['hi']} are possible under the rule. The actual mix and authority to offer places remain unknown.

The same twelve listings on May 2 show {may['enrollments']} enrollments against {may['max_sum']} printed places, with {may['above_max']} sections above their listed maximum. The cause remains unknown. May waitlist counts are unavailable.

[Irvine study](../../university/provenance/irvine_term/) · [Archive methodology](../../university/provenance/irvine_term/METHOD.md) · [Independent review](../../university/provenance/irvine_term/independent.py)
"""


def publish(check_only):
    data = build()
    files = {"index.html": render(data), "README.md": note(data)}
    if check_only:
        for filename, expected in files.items():
            check((PUBLIC / filename).read_text("utf8") == expected, "Stale " + filename)
    else:
        PUBLIC.mkdir(parents=True, exist_ok=True)
        for filename, text in files.items():
            (PUBLIC / filename).write_text(text, encoding="utf8", newline="\n")
    print(f"{'Verified' if check_only else 'Built'} {len(files)} files from {len(PATHS)} public archives.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="Compare tracked text files without writing.")
    publish(cli.parse_args().check)
