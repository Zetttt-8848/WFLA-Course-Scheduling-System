"""Read two public rosters independently of the de-identified enrollment release."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import re

from ...campus.protocol import digest
from ..relocations.review import NONE, official, read, require
from .patterns import ARCHIVED, CATALOG, NOON_ALTERNATIVE, protected
from .roster import HERE, contemporary, historical, manifest, profile, summary


SOURCES = "b68280cb6f67a04a17a17f570b57446183094eaa719afef7f1fc97dbc6f83166"
SNAPSHOT = "63916d5f37625f3a229ee9fb82d4ebcc0f01533246e6b417b1da3d24361d38f0"
INDEX_DIGEST = "de8cd8e37bc947c18c8579097024428445b7aa6b5fcff3380d99ff207c327c1f"


def load():
    d = read(HERE / "sources.json")
    require(digest(d) == SOURCES, "Review rule sources")
    require(all(official("cornell.edu", r["url"]) and r["locator"] and r["edition"]
                for r in d["sources"].values()), "Unofficial reference")
    return d


def crosscheck(rows):
    lectures = {"15539": "aem3249", "16738": "aem4532", "10528": "cs3110",
                "17834": "info3950", "5550": "math2310"}
    groups = {course: set() for course in lectures.values()}
    for r in rows:
        if r[3] in lectures and r[:3] == ("UG", "MAIN", "ITH") and r[4] == "LEC":
            groups[lectures[r[3]]].add(r[10:15])
    for key, clock in (("cs3110", ("TR", "10:10", "11:00")), ("info3950", ("TR", "13:25", "14:40")),
                       ("math2310", ("TR", "10:10", "11:25"))):
        require({r[:3] for r in groups[key]} == {clock}, "Archived lecture clock mismatch")
    a, b = groups["aem3249"], groups["aem4532"]
    require(len(a) == len(b) == 4 and {r[1:3] for r in a} == {("14:55", "16:10")}
            and {r[1:3] for r in b} == {("19:30", "21:55")}, "Split pattern drift")
    require({r[-1] for r in a if r[-2] == r[-1]} == {"2019-11-12", "2019-11-14"}
            and {r[-1] for r in b if r[0] == "T" and r[-2] == r[-1]} == {"2019-12-03"},
            "Single meeting date mismatch")
    return {k: len(v) for k, v in sorted(groups.items())}


def calculate(folder):
    old = list(historical(Path(folder)))
    return {"2019-fall": summary(old, "2019-fall"), "2026-fall": summary(contemporary(), "2026-fall"),
            "historical_sample": crosscheck(old)}


def _overlap(a, b):
    start = max(date.fromisoformat(a[0]), date.fromisoformat(b[0]))
    end = min(date.fromisoformat(a[1]), date.fromisoformat(b[1]))
    return max(0, (end - start).days + 1)


def check_term(x):
    require(x["all_rows"] >= x["ug_rows"] >= x["ithaca_rows"] == x["records"] + x["repeated"],
            "Roster margins disagree")
    require(x["all_clocks"] + x["partial_clocks"] + x["no_clocks"] == x["sections"] <= x["records"],
            "Section clock margins disagree")
    require(x["fixed"] + x["no_fixed_clock"] == x["records"] and x["all_clocks"] <= x["fixed"],
            "Missing scheduled and unscheduled records")
    for k in ("pattern_review", "durations", "weekdays"):
        require(sum(x[k].values()) == x["fixed"], "Clock denominator mismatch")
    for k in ("sessions", "components"):
        for name in ("records", "fixed"):
            require(sum(r[name] for r in x[k].values()) == x[name], "Component or session mismatch")
    for r in x["sessions"].values():
        require(r["modal_records"] <= r["dated_fixed"] <= r["fixed"] <= r["records"], "Date span margin")
    require(all(0 <= n <= x["fixed"] for n in x["flags"].values()), "Invalid overlap signal")
    a, b = x["sessions"]["7W1"], x["sessions"]["7W2"]
    return {k: _overlap(a[k], b[k]) for k in ("session_window", "modal_meeting_span")}


def check_sources(meta):
    require(len(meta) == 183 and meta["_subjects"]["list_count"] == 182, "Historical subject count")
    for name, r in meta.items():
        require(name == "_subjects" or re.fullmatch("[A-Z0-9]{1,10}", name), "Subject mismatch")
        require(r["list_count"] >= 0 and all(re.fullmatch("[0-9a-f]{64}", r[k])
                for k in ("sha256", "raw_sha256")), "Historical source integrity")
        require(datetime.fromisoformat(r["retrieved"]).utcoffset() is not None, "Unknown retrieval time")
    require(digest(meta) == INDEX_DIGEST, "Unreviewed source manifest")


def build():
    refs = load()
    m = read(HERE / "manifest.json")
    check_sources(m)
    d = read(HERE / "clocks.json")
    require(digest(d) == SNAPSHOT, "Frozen clock totals changed")
    data, old = profile()
    intervals = {k: check_term(d[k]) for k in ("2019-fall", "2026-fall")}
    for subterm, k in zip(data["calendar"]["subterms"], ("7W1", "7W2")):
        require([subterm["first"], subterm["last"]] == d["2026-fall"]["sessions"][k]["modal_meeting_span"],
                "Recheck teaching dates")
    return dict(schema=refs["schema"], checked=refs["checked"], school_id=refs["school_id"],
                status="reference_only", evidence_type="real_partial", holdout_eligible=False,
                source_digest=SOURCES, aggregate_digest=SNAPSHOT, index_digest=INDEX_DIGEST,
                historical_subjects=len(m) - 1, archived_clocks=len(ARCHIVED), catalog_patterns=len(CATALOG),
                catalog_patterns_touching_free_time=sum(protected(*p) for p in CATALOG),
                ambiguous_patterns=len(NOON_ALTERNATIVE), profile_patterns=len(old),
                short_session_overlap_days=intervals, observations=d, **NONE)


def replay(folder=None):
    x = build()
    if folder is None:
        require(summary(contemporary(), "2026-fall") == x["observations"]["2026-fall"],
                "Review current roster replay")
    else:
        observed = manifest(Path(folder))
        reference = read(HERE / "manifest.json")
        require(observed.keys() == reference.keys() and
                all(v["sha256"] == reference[k]["sha256"] for k, v in observed.items()),
                "Extracted roster facts changed, check the source before updating")
        require(calculate(folder) == x["observations"], "Roster replay differs")
    return x


def progress_rows():
    x = build()
    for term in ("2019-fall", "2026-fall"):
        d = x["observations"][term]
        c = {k: d[k] for k in ("sections", "records", "fixed", "no_fixed_clock", "pattern_review")}
        c["scope"] = "UG_MAIN_ITH_printed_meeting_records_without_student_links"
        yield dict(school_id=x["school_id"], term=term, scenario_id="cornell_clock_comparison",
                   run_id=x["schema"], coverage=c, evidence_type=x["evidence_type"], status=x["status"],
                   blocker="no_approval_or_population_linkage", **NONE,
                   artifact_path="university/provenance/cornell_clocks/README.md")
