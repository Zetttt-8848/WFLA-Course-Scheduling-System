"""P90b. Full CH 104M syllabus-index crosscheck, excluding incomplete public responses."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path

from . import austin_chemistry as lab

# Two transient transport failures on each; no document, no cancellation inference.
UNREAD = frozenset(("52575", "52615", "52760", "52840", "53115"))


def review(rows, docs):
    """P82 + P87 snapshots. Distinguish byte verification from student assignment."""
    profiles = list(lab.profiles(rows, docs))
    index = {r["unique"] for r in profiles if r["indexed"]}
    if len({r["document"] for r in profiles if r["indexed"]}) != 140 or not UNREAD <= index:
        raise ValueError("Check the CH 104M links")
    for r in profiles:
        u = r["unique"]
        verified = u in index - UNREAD
        status = "same_group_a_file" if verified else "incomplete_response" if u in index else "print_only"
        yield dict(r, status=status, calendar_label="A" if verified else None,
                   digest=lab.DIGEST_A if verified else None, section_to_group=None,
                   partner_verified=r["complementary_number"] in index - UNREAD)


def validate(rows, docs, local_metadata=None):
    """Optional local digest JSONL, one record per successful URL (url, sha)."""
    result = list(review(rows, docs))
    verified = {r["document"]: r["digest"] for r in result if r["digest"]}
    if local_metadata:
        urls = {r["document"] for r in result if r["document"]}
        observed = {}
        with Path(local_metadata).open(encoding="utf8") as f:
            for line in f:
                rec = json.loads(line)
                if rec["url"] in urls:
                    if rec["url"] in observed:
                        raise ValueError("Duplicate chemistry document")
                    observed[rec["url"]] = rec["sha"]
        if observed != verified:
            raise ValueError("File evidence or missing-response set changed")
    counts = Counter(r["status"] for r in result)
    paired = sum(bool(r["digest"] and r["partner_verified"]) for r in result)//2
    dry = sum(r["digest"] is not None and r["first_site"] == lab.DRY for r in result)
    observed = dict(status_counts=dict(counts), unique_public_links=140, distinct_verified_files=len(set(verified.values())),
                    pairs_with_both_hashes=paired, both_same_a_calendar=paired, verified_dry_first=dry,
                    verified_wet_first=len(verified)-dry, confirmed_group_assignments=0, verified_b_calendar=None)
    if observed != summary():
        raise ValueError("Audit changed")
    return observed


def summary():
    return dict(status_counts={"same_group_a_file": 135, "incomplete_response": 5, "print_only": 10},
                unique_public_links=140, distinct_verified_files=1, pairs_with_both_hashes=65,
                both_same_a_calendar=65, verified_dry_first=66, verified_wet_first=69,
                confirmed_group_assignments=0, verified_b_calendar=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_lab_calendar_index",
               run_id="austin-lab-index-p90b-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_LAB_INDEX.md", status="reference_only",
               blocker="shared_pdf_not_section_specific_five_incomplete_responses", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
