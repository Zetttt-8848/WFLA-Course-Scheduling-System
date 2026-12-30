"""Check the fixed Rice report without accessing rosters or calculating acceptance."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require
from . import analysis, independent, source

HERE = Path(__file__).resolve().parent
FROZEN = "9df2c90c4d7778cab2001e4f9fdd79974b77aef03e1da96848fede856afaee8f"


def validate(x):
    require(x["school_id"] == source.SCHOOL and x["term"] == source.TERM
            and x["term_code"] == "202710" and x["source"]["url"] == source.URL
            and x["evidence_type"] == "real_partial" and x["status"] == "reference_only"
            and set(x).isdisjoint(NONE), "Wrong source, scope or evidence type")
    r = x["results"]
    all_rows, timed, other = r["totals"], r["timed"], r["unmeasured"]
    for part in (all_rows, timed, other):
        require(part["rows"] == part["numeric"]+part["blank"]
                and part["levels"]["UG"]+part["levels"]["UP"] == part["ug_up"]
                and part["reported"] >= sum(part["levels"].values())
                and 0 <= part["ug_positive"] <= part["bachelor_positive"] <= part["numeric"],
                "Invalid section counts")
    require(set(all_rows["levels"]) == set(source.LEVELS)
            and sum(all_rows["levels"].values()) == all_rows["reported"], "Level totals disagree")
    for key in ("UG", "UP", "VU"):
        require(timed["levels"][key]+other["levels"][key] == all_rows["levels"][key]
                and r["nominal_minutes"][key] >= 0, "Invalid level partition")
    for key in all_rows.keys()-{"levels"}:
        require(timed[key]+other[key] == all_rows[key], "Incomplete timing partition")
    c = r["capacity"]
    require(c["ungrouped"]+c["grouped"] == all_rows["rows"]
            and c["closed"]+len(c["incomplete"]) == c["group_codes"]
            and c["repeated_total_sum"] >= c["once_per_code"] == all_rows["reported"]
            and c["negative_available_rows"] >= c["negative_available_singles"]
            + c["negative_available_groups"], "Cross-list mismatch")
    q = c["numeric"]
    require(q["groups"]+c["closed_non_numeric"] == c["closed"]
            and q["local_larger"]+q["shared_larger"]+q["local_equal"] == q["groups"]
            and q["local_sum"]-q["excess_if_local_only"] == q["combined_sum"]
            == q["shared_sum"]-q["excess_if_shared_only"], "Wrong joint limits")
    scope = analysis.schedule()[0]
    require(scope == r["historical_schedule"] and timed["rows"] == scope["timed"]
            and all_rows["rows"] == scope["rows"]+sum(r["additional_by_subject"].values()),
            "Historical schedule or comparison scope changed")
    for subject, _, old in analysis.old_cases():
        case = r["cases"][subject]
        require(old == case["historical"] and case["reported"]-old["reported"] == case["difference"]
                and case["same_numeric"]+case["permission_match"] == old["count"]
                and case["numeric_caps"] == old["caps"], "Recheck historical subject totals")
    require(digest(x) == FROZEN, "Aggregate differs from reviewed report")
    return x


def load():
    return validate(read(HERE / "aggregate.json"))


def progress_rows():
    x = load()
    r = x["results"]
    yield dict(school_id=x["school_id"], term=x["term"], scenario_id="rice_section_enrollment_audit",
               run_id=x["schema"], evidence_type=x["evidence_type"], status=x["status"],
               coverage=dict(public_section_rows=r["totals"]["rows"],
                             timed_section_rows=r["timed"]["rows"],
                             ug_up_registration_entries=r["totals"]["ug_up"],
                             closed_numeric_groups=r["capacity"]["numeric"]["groups"],
                             unique_students_observed=False, complete_original_requests=False),
               blocker="section_totals_without_linked_original_requests_eligibility_or_resource_history",
               artifact_path="university/provenance/rice_term/README.md", **NONE)


def compare(x, body):
    """A new public response may differ bytewise even when selected totals agree."""
    current = analysis.summarize(source.parse(body))
    independent.verify(body, current)
    changed = sorted(k for k in current if current[k] != x["results"][k])
    return dict(bytes_identical=sha256(body).hexdigest() == x["source"]["sha256"],
                aggregates_identical=current == x["results"], changed_groups=changed,
                new_aggregates_sha256=digest(current))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true", help="Read only the public CSV report once")
    args = p.parse_args()
    x = load()
    if not args.live:
        print(json.dumps(x["results"], indent=2))
        return
    body, meta = source.fetch()
    result = compare(x, body)
    print(json.dumps(dict(source=meta, comparison=result), indent=2))
    if not result["bytes_identical"] or not result["aggregates_identical"]:
        raise SystemExit("Source changed. Review the new snapshot separately.")


if __name__ == "__main__":
    main()
