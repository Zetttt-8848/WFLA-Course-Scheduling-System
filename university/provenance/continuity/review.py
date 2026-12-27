"""Check public aggregate descriptions with separate populations and time semantics."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
import re

from ...campus.protocol import digest
from ..disruptions import review as previous
from ..relocations.review import NONE, official, read, require


HERE = Path(__file__).resolve().parent
FROZEN = "bda6ed755728830767b7fbf923026395f4758a0b6e9fc702618701b83d082ad3"
KINDS = {"visitors", "transition", "delivery", "readiness", "closure", "scope", "survey"}
QUALIFIERS = {"planned", "below", "scheduled", "subset", "minimum", "about", "reported", "nearly", "above"}
EXTRA_HOSTS = {"unc.edu": "northcarolina.edu", "wustl.edu": "washu.edu"}


def load():
    return read(HERE / "evidence.json")


def check(data):
    prior = previous.build()
    schools = {r["school_id"]: r["school"] for r in prior["matrix"]}
    old = {r["school_id"] for r in prior["matrix"] if r["contexts"] or r["room_movement_evidence"]}
    urls = {}
    current = set()
    for key, case in data["cases"].items():
        sid = case["school_id"]
        require(sid in schools and sid not in old and case["kind"] in KINDS, "Unexpected cohort")
        current.add(sid)
        require(re.fullmatch("[a-z_]+", key) and re.fullmatch(r"\d{4}-(winter|spring|fall)", case["term"]),
                "Unknown case or term")
        require(case["sources"] and case["scope"] and case["limits"] and case["metrics"],
                "Missing scope or evidence")
        for s in case["sources"]:
            url = s["url"]
            require((official(sid, url) or official(EXTRA_HOSTS.get(sid, sid), url))
                    and s["locator"] and s["edition"], "Check publisher")
            require(urls.setdefault(url, sid) == sid, "Unexpected cross-campus link")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s["edition"]):
                require(date.fromisoformat(s["edition"]).isoformat() <= data["checked"], "Bad source date")
        keys = set()
        for row in case["metrics"]:
            v, unit, src, label = row["value"], row["unit"], row["source"], row["measure"]
            require(type(src) is int and 0 <= src < len(case["sources"]), "Missing source")
            require(label in QUALIFIERS and unit and row["field"] not in keys, "Duplicate or unqualified field")
            keys.add(row["field"])
            if unit in ("date", "local time", "month"):
                fmt = {"date": "%Y-%m-%d", "local time": "%Y-%m-%dT%H:%M", "month": "%Y-%m"}[unit]
                stamp = datetime.strptime(v, fmt)
                require(stamp.strftime(fmt) == v and v[:4] == case["term"][:4]
                        and label in {"scheduled", "reported"}, "Bad observation date")
            else:
                require(type(v) is int and v > 0 and (v <= 100 or not unit.startswith("percent")),
                        "Invalid measure")
    require(current | old == schools.keys(), "Missing prior or additional school")
    require(digest(data) == FROZEN, "Evidence changed, re-review required")
    return schools, old, urls


def rounded_count(n, percent):
    """Possible counts if a common denominator and nearest whole percent (half up) apply."""
    require(type(n) is int and n > 0 and type(percent) is int and 0 <= percent <= 100, "Invalid percentage")
    lo = max(0, ((2 * percent - 1) * n + 199) // 200)
    hi = min(n, ((2 * percent + 1) * n - 1) // 200)
    require(lo <= hi, "No integer count rounds to this percentage")
    return lo, hi


def rounded_total(count, percent):
    """Invert the same convention for a known positive count and rounded percentage."""
    require(type(count) is int and count > 0 and type(percent) is int and 1 <= percent <= 100,
            "Invalid count or percentage")
    lo = max(count, 200 * count // (2 * percent + 1) + 1)
    hi = 200 * count // (2 * percent - 1)
    require(lo <= hi, "No integer denominator rounds to this percentage")
    return lo, hi


def contrasts(cases):
    def val(k, f, unit, measure="reported"):
        row, = [m for m in cases[k]["metrics"] if m["field"] == f]
        require(row["unit"] == unit and row["measure"] == measure, "Unexpected basis")
        return row["value"]

    classes = val("dartmouth", "offered", "classes")
    subset = val("dartmouth", "offered_in_arts_sciences", "classes", "subset")
    require(subset <= classes, "Dartmouth subset exceeds total")
    percent = val("dartmouth", "offered_as_planned", "percent of scheduled classes")
    low, high = rounded_total(classes, percent)
    n = val("bu_survey", "student_completions", "undergraduate survey respondents")
    a, b = [rounded_count(n, val("bu_survey", f, "percent of undergraduate respondents"))
            for f in ("synchronous_remote_attendance", "in_person_option")]
    staff = val("bu_survey", "faculty_survey_invited", "teaching and support staff")
    completed = val("bu_survey", "faculty_survey_complete", "teaching and support staff", "subset")
    teaching = val("bu_survey", "teaching_currently", "instructor respondents", "subset")
    hybrid = val("bu_survey", "teaching_hybrid", "instructor respondents", "subset")
    require(0 < hybrid <= teaching <= completed <= staff, "Inconsistent survey scope")
    mode_totals = {}
    for k in ("washu_fall", "washu_followup"):
        total = val(k, "total", "courses")
        parts = [m["value"] for m in cases[k]["metrics"] if m["measure"] == "subset" and m["unit"] == "courses"]
        require(sum(parts) == total, "Course mode totals do not reconcile")
        mode_totals[cases[k]["term"]] = {"separate_modes": len(parts), "courses": total}
    require(sum(val("washu_followup", f, "percent of undergraduate students")
                for f in ("one_or_more_in_person", "exclusively_remote")) == 100, "Student share mismatch")
    start = datetime.fromisoformat(val("northwestern", "closure_start", "local time", "scheduled"))
    end = datetime.fromisoformat(val("northwestern", "closure_end", "local time", "scheduled"))
    actual = datetime.fromisoformat(val("northwestern", "reopened", "local time"))
    require(start.weekday() == 1 and end.weekday() == 3 and start < end == actual, "Check reopening")
    notice = date.fromisoformat(val("emory", "notice", "date"))
    planned = date.fromisoformat(val("emory", "planned_restart", "date", "scheduled"))
    require(notice < planned, "Check planned restart")
    return {
        "northwestern_scheduled_closure_hours": (end - start) // timedelta(hours=1),
        "emory_notice_to_planned_restart_days": (planned - notice).days,
        "washu_checked_mode_totals": mode_totals,
        "conditional_dartmouth": {"original_classes": [low, high],
                                  "outside_offered_group": [low - classes, high - classes]},
        "conditional_bu": {"respondents": n, "synchronous": list(a), "opportunity": list(b),
                           "both": [max(0, a[0] + b[0] - n), min(a[1], b[1])]},
    }


def build():
    data = load()
    schools, prior, urls = check(data)
    items = [dict(case_id=k, school=schools[c["school_id"]], **c, **NONE) for k, c in data["cases"].items()]
    return dict(schema=data["schema"], checked=data["checked"], source_digest=FROZEN,
                evidence_type="real_partial", status="reference_only", holdout_eligible=False,
                cases=items, previous_campuses=len(prior), reviewed_campuses=len(schools),
                additional_campuses=len({r["school_id"] for r in items}), distinct_sources=len(urls),
                measurements=sum(len(r["metrics"]) for r in items),
                kinds=dict(Counter(r["kind"] for r in items)), comparisons=contrasts(data["cases"]))


def progress_rows():
    x = build()
    for c in x["cases"]:
        yield dict(school_id=c["school_id"], term=c["term"], scenario_id="continuity_" + c["case_id"],
                   run_id=x["schema"], coverage={"scope": c["scope"], "kind": c["kind"],
                   "sources": len(c["sources"]), "observations": len(c["metrics"])},
                   evidence_type=x["evidence_type"], status=x["status"], **NONE,
                   blocker="no_linked_before_loss_reassignment_and_induced_loss_counts",
                   artifact_path="university/provenance/continuity/README.md")
