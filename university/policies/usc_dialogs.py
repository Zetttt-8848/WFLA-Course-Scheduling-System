"""Join USC Fall 2026 publicly displayed date panels to existing section IDs, with no fallback."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re

from . import _iso, load_profiles, teaching_dates, usc, usc_sessions

BATCHES = {
    "cs": ("CSCI 170", "CSCI 201", "CSCI 270", "CSCI 102", "CSCI 103", "CSCI 104"),
    "core": ("ENGR 102", "MATH 125", "EE 109"),
    "writing": ("WRIT 150", "WRIT 340"),
    "pressure": ("ISE 315", "ISE 370", "ISE 382", "MATH 226", "MATH 229"),
    "biomedical": ("BISC 320", "HBIO 301", "EE 348", "EE 354", "BME 413", "BME 445A"),
    "extras": ("PHYS 152", "EE 457", "CSCI 467", "EE 460", "EE 451"),
}
# Do not add the alias as new supply or infer a separate date panel for it.
ALIASES = {
    "ISE 382": ("TAC 383", ("31628", "31629")),
    "EE 451": ("CSCI 452", ("30408", "30409")),
    "EE 457": ("CSCI 457", ("30567", "31338", "30569", "30605", "31337", "31305", "31285", "31336")),
}
KEYS = ("course", "section", "program", "school", "row")
FIELDS = set(usc_sessions.FIELDS) | {"change_to_pnp"}
ATTRS = {"session", "dates", "calendar_rows", "source", "related", "retrieved",
         "syllabus_status", "syllabus_pdf"} | set(KEYS)


def _target(batch):
    selected = BATCHES[batch]
    found = {}
    for row in usc.sections("campus"):
        if row["course"] not in selected:
            continue
        names = [row["course"]]
        if row["course"] in ALIASES:
            alias, ids = ALIASES[row["course"]]
            if row["section"] not in ids:
                raise ValueError("Review new alias identity")
            names.append(alias)
        if (row["section"] in found or row["listings_for_id"] != len(names) or row["identity_conflict"]
                or row["same_id_courses"] != sorted(names)):
            raise ValueError("Non-unique registration identity")
        found[row["section"]] = row
    if {v["course"] for v in found.values()} != set(selected):
        raise ValueError("Unlisted course")
    return found


def _validate(row, base):
    if set(row) != ATTRS or any(row[k] != base[k] for k in KEYS):
        raise ValueError("Unexpected field or registration identity")
    url = base["source"].replace("/20263/program/", "/20263/catalogue/program/")
    if row["source"] != url or not re.fullmatch(r"[0-9]{3}", row["session"]):
        raise ValueError("Review term or session")
    datetime.strptime(row["retrieved"], "%Y-%m-%dT%H:%M:%S.%fZ")
    if not isinstance(row["related"], list) or any(
            not re.fullmatch(r"[A-Z]+ ?\d+[a-zA-Z]*", code) for code in row["related"]):
        raise ValueError("Unexpected course references")
    if type(row["calendar_rows"]) is not int or row["calendar_rows"] <= 0:
        raise ValueError("Check calendar row count")
    if row["syllabus_status"] not in {"fetch_error", "link_shown", "not_observed"}:
        raise ValueError("Check syllabus retrieval")
    if row["syllabus_pdf"] is not None and not re.fullmatch(
            r"https://[A-Za-z0-9.-]*\.usc\.edu/(?:[A-Za-z0-9_.-]+/)*20263/\d{5}\.pdf", row["syllabus_pdf"]):
        raise ValueError("Check institutional link")
    dates = row["dates"]
    if not {"first", "last"} <= set(dates) <= FIELDS or dates["first"] > dates["last"]:
        raise ValueError("Unexpected date fields or order")
    for day in dates.values():
        _iso(day)
    for stem in ("break_", "finals_"):
        if (stem+"first" in dates) != (stem+"last" in dates) or (
                stem+"first" in dates and dates[stem+"first"] > dates[stem+"last"]):
            raise ValueError("Check range")


def _checked(payload, batch, targets):
    if set(payload) != {"school_id", "term", "batch", "rows"} or (
            payload["school_id"], payload["term"], payload["batch"]) != ("usc.edu", "2026-fall", batch):
        raise ValueError("Check edition")
    found = [r["section"] for r in payload["rows"]]
    if len(set(found)) != len(found) or set(found) != targets.keys():
        raise ValueError("Missing, extra or duplicate panel")
    for row in payload["rows"]:
        _validate(row, targets[row["section"]])
    return payload


def build(folder, batch="cs"):
    """One file for each target. Missing observations do not silently acquire session 001."""
    target = _target(batch)
    rows = [json.loads((Path(folder) / f"{sid}.json").read_text("utf8")) for sid in target]
    return _checked(dict(school_id="usc.edu", term="2026-fall", batch=batch, rows=rows), batch, target)


def _agreement(row, lookup):
    session = lookup.get(row["session"])
    if session is None:
        return "missing_in_pdf", [], []
    comparable = [k for k in usc_sessions.FIELDS if k in row["dates"] and session[k]]
    conflicts = [k for k in comparable if session[k] != row["dates"][k]]
    status = "disagree" if conflicts else ("match" if len(comparable) == len(usc_sessions.FIELDS) else "partial")
    return status, comparable, conflicts


def observations(batch="cs"):
    """Return term rows with session metadata. A date range is not a dated attendance plan."""
    target = _target(batch)
    raw = Path(__file__).with_name(f"usc-dialogs-{batch}.json").read_text("utf8")
    data = _checked(json.loads(raw), batch, target)
    lookup = {r["session"]: r for r in usc_sessions.sessions()}
    for row in data["rows"]:
        status, comparable, conflicts = _agreement(row, lookup)
        dates = row["dates"]
        yield dict(target[row["section"]], session=row["session"], first=dates["first"], last=dates["last"],
                   calendar=dates, date_source=row["source"], dates_retrieved=row["retrieved"],
                   session_reference=usc_sessions.URL, reference_status=status, reference_fields=comparable,
                   reference_conflicts=conflicts, course_links=row["related"], link_logic=None,
                   syllabus_panel_status=row["syllabus_status"], syllabus_link=row["syllabus_pdf"],
                   attendance_dates=None, actual_focus_minutes=None)


def meetings(batch="cs"):
    """Keep every published interval. Only project known, standard session windows."""
    profile = load_profiles()["usc.edu"]
    c = profile["calendar"]
    for row in observations(batch):
        pattern = row.pop("intervals")
        for i, interval in enumerate(pattern, 1):
            projected = None
            if (row["fixed"] and row["session"] == "001" and row["reference_status"] == "match"
                    and (row["first"], row["last"]) == (c["first"], c["last"])):
                projected = list(teaching_dates(profile, **interval))
            yield dict(row, **interval, interval_index=i, intervals_in_section=len(pattern),
                       calendar_dates=projected, calendar_source=profile["sources"][c["source"]]["url"],
                       quiz_use="unverified" if row["component"] == "Quiz" else None)


def summarize(batch="cs"):
    rows = list(observations(batch))
    def dist(k):
        return dict(Counter(r[k] for r in rows))
    return dict(batch=batch, section_ids=len(rows), courses=dist("course"), sessions=dist("session"),
                fixed=sum(r["fixed"] for r in rows), reference_checks=dist("reference_status"),
                syllabus_panels=dist("syllabus_panel_status"), student_attendance=None,
                confirmed_enrollment=None, verified_pairings=None)


def progress_rows(batch="cs"):
    yield dict(school_id="usc.edu", term="2026-fall", scenario_id="usc_section_calendar_"+batch,
               run_id="usc-dialogs-"+batch+"-v1-20261220", evidence_type="real_partial", status="reference_only",
               blocker="section_windows_only_no_attendance_or_registration_guarantee",
               artifact_path="university/policies/USC_DIALOGS.md", coverage=summarize(batch))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", choices=BATCHES, default="cs")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--output", type=Path)
    opts = parser.parse_args()
    if bool(opts.capture) != bool(opts.output):
        parser.error("Use --capture with --output")
    if opts.capture:
        result = build(opts.capture, opts.batch)
        with opts.output.open("x", encoding="utf8") as stream:
            stream.write('{"school_id":"usc.edu","term":"2026-fall","batch":"'+opts.batch+'","rows":[\n')
            stream.write(",\n".join(json.dumps(r, separators=(",", ":")) for r in result["rows"]))
            stream.write("\n]}\n")
    else:
        print(json.dumps(list(progress_rows(opts.batch)), indent=2))
