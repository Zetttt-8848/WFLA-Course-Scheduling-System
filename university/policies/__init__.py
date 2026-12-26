"""Local-clock fall teaching calendars. Policy data never confer enrolment rights."""

from datetime import date, timedelta
from functools import lru_cache
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

DAYS = "MTWRFSU"
DATA = Path(__file__).with_name("profiles.json")


def _iso(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError(f"Expected YYYY-MM-DD, got {value!r}")
    return value


def _range(first, last):
    if _iso(first) > _iso(last):
        raise ValueError("Date range reversed")


def _days(days):
    if (not isinstance(days, str) or not days or set(days) - set(DAYS)
            or len(days) != len(set(days))):
        raise ValueError("Expected unique weekday letters MTWRFSU")
    return days


def _clock(start, end, *, boundary=False):
    def valid(token):
        return isinstance(token, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", token)

    if (not valid(start) or not (valid(end) or (boundary and end == "24:00"))
            or start >= end):
        raise ValueError("Invalid local start or end time")


def _check_citation(item, sources, statuses):
    if item.get("source") not in sources or item.get("status") not in statuses:
        raise ValueError(f"Missing or invalid citation/status: {item!r}")


def validate(profile):
    """Check references, statuses, calendar precedence and extract consistency."""
    sources = profile["sources"]
    if not all(profile[k] for k in ("scope", "school_id", "term", "system", "gaps")):
        raise ValueError("Missing scope, school, term, system, or limitations")
    _iso(profile["version"])
    for source in sources.values():
        url = urlsplit(source["url"])
        if url.scheme not in ("https", "http") or not url.hostname or url.username:
            raise ValueError("Not a public web source")
        if not all(source[k] for k in ("edition", "locator", "method")):
            raise ValueError("Unknown source edition or location")
        _iso(source["extracted"])

    c = profile["calendar"]
    _check_citation(c, sources, {"confirmed", "partial"})
    first, last = c["first"], c["last"]
    _iso(first)
    if last is not None:
        _range(first, last)
    elif c["status"] != "partial":
        raise ValueError("Missing instruction end must be explicit")
    if c.get("last_source", c["source"]) not in sources:
        raise ValueError("Unknown source for instruction end")

    def within(day):
        if _iso(day) < first or (last is not None and day > last):
            raise ValueError("Outside regular teaching bounds")

    stop = None
    for br in sorted(c["breaks"], key=lambda r: r["first"]):
        _check_citation(br, sources, {"confirmed"})
        _range(br["first"], br["last"])
        within(br["first"])
        within(br["last"])
        if stop and br["first"] <= stop:
            raise ValueError("Overlapping breaks")
        stop = br["last"]
    for kind in ("overrides", "windows"):
        seen = set()
        for item in c[kind]:
            _check_citation(item, sources, {"confirmed"})
            day = item["date"]
            within(day)
            if day in seen or any(b["first"] <= day <= b["last"] for b in c["breaks"]):
                raise ValueError("Duplicate date or exception during full closure")
            seen.add(day)
            if kind == "overrides":
                if len(_days(item["follows"])) != 1:
                    raise ValueError("A replacement must select a single weekday")
            else:
                _clock(item["start"], item["end"], boundary=True)
    names = set()
    for term in c["subterms"]:
        _check_citation(term, sources, {"confirmed", "approximate"})
        _range(term["first"], term["last"])
        if term["kind"] not in {"instruction", "session"} or term["name"] in names:
            raise ValueError("Invalid session type or duplicate session name")
        names.add(term["name"])
        if term["kind"] == "instruction":
            within(term["first"])
            within(term["last"])
    for kind, status in (("templates", "template"), ("observed", "observed")):
        for item in profile[kind]:
            _check_citation(item, sources, {status})
            _clock(item["start"], item["end"])
            _days(item["days"])
            if not item["label"]:
                raise ValueError("Missing meeting provenance")
            if item.get("basis") not in {None, "combination", "daily", "maximum",
                                         "historical", "instruction"}:
                raise ValueError("Invalid interpretation of the clock interval")
            if "conditional" in item and (kind != "observed" or type(item["conditional"]) is not bool):
                raise ValueError("Invalid conditional meeting")
    if len({_slot(r) for r in profile["templates"]}) != len(profile["templates"]):
        raise ValueError("Duplicate template")
    for rule in profile["rules"]:
        _check_citation(rule, sources, {"confirmed", "uncertain", "guidance", "historical"})
        if not rule["kind"] or not rule["detail"]:
            raise ValueError("Missing rule description")
        for window in rule.get("windows", []):
            _days(window["days"])
            _clock(window["start"], window["end"], boundary=True)
            if rule["kind"] not in {"reserved", "prime"}:
                raise ValueError("Unknown weekly window type")
        for key in ("changeover_minutes", "delayed_start_minutes", "early_release_minutes",
                    "internal_break_minutes"):
            if key in rule and (type(rule[key]) is not int or rule[key] <= 0):
                raise ValueError("Invalid minute policy")
        for pattern, minutes in rule.get("release_by_pattern", {}).items():
            _days(pattern)
            if type(minutes) is not int or minutes <= 0:
                raise ValueError("Invalid release rule")
        for pair in rule.get("paired_periods", []):
            if set(pair) != {"T", "R"} or sorted(len(v) for v in pair.values()) != [1, 2]:
                raise ValueError("Invalid three-credit TR pairing")
            for periods in pair.values():
                if any(x not in (*range(1, 12), "E1", "E2", "E3") for x in periods):
                    raise ValueError("Invalid TR period")


@lru_cache(maxsize=2)
def _checked_document(raw):
    """Only share the immutable input. A change, even of equal byte length, is revalidated."""
    for school_id, profile in json.loads(raw).items():
        if profile["school_id"] != school_id:
            raise ValueError("Inconsistent school identifier")
        validate(profile)
    return raw


def load_profiles():
    """Return fresh records. IDs are institutional domains, independent of rank."""
    return json.loads(_checked_document(DATA.read_text(encoding="utf-8")))


def teaching_dates(profile, days, first=None, last=None, *, start=None, end=None,
                   exclude=(), session=None):
    """Return ISO dates after full breaks, calendar substitutions and partial days.

    With no clock times, include dates on which at least part of the day can
    be taught. When validating a proposed meeting, pass both start and end.
    Explicit date bounds may supply a missing endpoint; no extrapolation is made.
    """
    c = profile["calendar"]
    _days(days)
    if start is not None or end is not None:
        _clock(start, end)
    if session is not None:
        if first is not None or last is not None:
            raise ValueError("Specify a session or an explicit range, not both")
        term = next((r for r in c["subterms"] if r["name"] == session), None)
        if not term or term["status"] != "confirmed" or term["kind"] != "instruction":
            raise ValueError("Verify section dates; no confirmed teaching bounds for this session")
        first, last = term["first"], term["last"]
    if first is None:
        first = c["first"]
    if last is None:
        last = c["last"]
    _range(first, last)
    if first < c["first"] or (c["last"] and last > c["last"]):
        raise ValueError("Meeting outside published regular teaching term")
    if first[:4] != last[:4] and not c["last"]:
        raise ValueError("Open-ended fall profile cannot span multiple years")
    omitted = {_iso(day) for day in exclude}
    replacements = {r["date"]: r["follows"] for r in c["overrides"]}
    intervals = {r["date"]: r for r in c["windows"]}
    origin = date.fromisoformat(first)
    dates = []
    for offset in range((date.fromisoformat(last) - origin).days + 1):
        day = origin + timedelta(days=offset)
        d = day.isoformat()
        if replacements.get(d, DAYS[day.weekday()]) not in days or d in omitted:
            continue
        if any(b["first"] <= d <= b["last"] for b in c["breaks"]):
            continue
        win = intervals.get(d)
        if win and start is not None:
            if start < win["start"] or end > win["end"]:
                continue
            if win.get("start_exclusive") and start == win["start"]:
                continue
        dates.append(d)
    return tuple(dates)


def _slot(item):
    return frozenset(item["days"]), item["start"], item["end"]


def review_pattern(profile, days, start, end):
    """Compare local clocks, without inferring permission, travel or attendance.

    A weekly policy window touches a meeting only for a positive overlap.
    A combination example, a historical grid, or a match in a different
    school within the institution is not evidence of practical feasibility.
    """
    selected = frozenset(_days(days))
    _clock(start, end)
    examples = profile["templates"]
    exact = [r for r in examples if _slot(r) == (selected, start, end)]
    windows = []
    for rule in profile["rules"]:
        for w in rule.get("windows", []):
            shared = "".join(day for day in DAYS if day in selected and day in w["days"])
            first, last = max(start, w["start"]), min(end, w["end"])
            if shared and first < last:
                windows.append({
                    "days": shared, "start": first, "end": last, "kind": rule["kind"],
                    "source": rule["source"], "status": rule["status"], "detail": rule["detail"],
                })
    return {
        "school_id": profile["school_id"], "term": profile["term"],
        "template_comparison": "exact" if exact else "different" if examples else "unknown",
        "matched_templates": exact, "weekly_overlaps": windows,
        "permitted": None,
    }


def coverage(profile):
    """Counts of records in the extract, not university-wide totals."""
    c = profile["calendar"]
    slots = {_slot(item) for item in profile["templates"]}
    matched = sum(_slot(item) in slots for item in profile["observed"])
    return {
        "calendar_bounds": int(c["first"] is not None) + int(c["last"] is not None),
        "break_ranges": len(c["breaks"]),
        "substitutions": len(c["overrides"]),
        "partial_days": len(c["windows"]),
        "short_sessions": len(c["subterms"]),
        "template_rows": len(profile["templates"]),
        "template_slots": len(slots),
        "observed_rows": len(profile["observed"]),
        "observed_template_matches": matched if slots and profile["observed"] else None,
        "policy_notes": len(profile["rules"]),
        "sources": len(profile["sources"]),
        "official_all_sections": None,
        "sections_evaluated": None,
    }


def progress_rows():
    for school_id, profile in load_profiles().items():
        yield {
            "school_id": school_id, "term": profile["term"], "scenario_id": "calendar_inventory",
            "run_id": profile["version"], "evidence_type": "real_partial",
            "coverage": coverage(profile), "status": "reference_only",
            "blocker": "partial_scheduling_policy_and_resource_coverage",
            "artifact_path": "university/policies/profiles.json",
        }
