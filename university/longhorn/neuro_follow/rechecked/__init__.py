"""A mixed-date receipt reconciliation for public P87 syllabus links. Local reading only."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re

from ....campus.protocol import digest
from ....campus.runner import read
from ....policies import austin_documents as p96, austin_chemistry as lab
from ....policies import austin_cs312 as cs, austin_lab_index as p90
from .. import require
from ..study import INPUT

BASE = Path(__file__).resolve().parent
ARCHIVE = BASE / "receipts.json"
SOURCES = p96.INCOMPLETE | p96.SIZE_LIMIT | {p96.TEXT_UNCLEAR}
ORIGINAL = p96.BATCH_HASH
FINGERPRINT = "eabc4f3ce97b26de76595835038853cacc43fee289c46de290df1296e5cc9a78"


def stage(key):
    if key in p96.INCOMPLETE:
        return "transport_incomplete"
    if key in p96.SIZE_LIMIT:
        return "size_limit"
    require(key == p96.TEXT_UNCLEAR, "Unexpected source")
    return "text_unclear"


def coverage(info):
    require(info["earlier_sha256"] == ORIGINAL and info["projection"] == INPUT["P87"] and
            info["term"] == "2026-fall" and info["pass_95"] is None and
            re.fullmatch("[a-f0-9]{64}", info["combined_sha256"]), "Scope or baseline changed")
    records = info["receipts"]
    require(set(records) == SOURCES, "Do not discard earlier gaps")
    total = Counter()
    new = {}
    linked = {}
    for key, row in records.items():
        tag = stage(key)
        require(row["previous"] == tag and type(row["baseline_content"]) is bool and
                re.fullmatch("[a-f0-9]{64}", row["sha256"]) and
                all(type(row[k]) is int and row[k] > 0 for k in ("bytes", "pages", "numbers")),
                "Invalid receipt")
        total[tag] += row["numbers"]
        if row["course"] == "CH 104M":
            require(row["sha256"] == lab.DIGEST_A and row["numbers"] == 1, "Changed lab document")
            linked[key] = row["sha256"]
        if tag == "text_unclear":
            require(row["baseline_content"], "Review new version of flagged document")
        else:
            total["added_urls"] += 1
            total["added_pages"] += row["pages"]
            if not row["baseline_content"]:
                new[row["sha256"]] = row["pages"]
    base = p96.summary()
    require(len(linked) == len(p90.UNREAD) and records["17399111"]["sha256"] == cs.CS_HASH and
            total["transport_incomplete"] == base["missing_by_transport"] and
            total["size_limit"] == base["missing_by_size"] and
            total["text_unclear"] == base["text_extraction_flagged"], "Coverage changed")
    more = total["transport_incomplete"] + total["size_limit"]
    require(base["successfully_linked_numbers"] + more + base["external_numbers"] == base["indexed_numbers"]
            and base["successful_urls"] + total["added_urls"] == base["direct_urls"], "Incomplete crosswalk")
    return dict(indexed_numbers=base["indexed_numbers"], earlier_direct_urls=base["successful_urls"],
                newly_received_urls=total["added_urls"], combined_direct_urls=base["direct_urls"],
                different_pdfs=base["distinct_pdfs"]+len(new), newly_linked_numbers=more,
                combined_direct_numbers=base["successfully_linked_numbers"]+more,
                indirect_numbers_outside_direct_batch=base["external_numbers"],
                pdf_pages_with_repeats=base["pages_before_deduplication"] + total["added_pages"],
                different_pdf_pages=base["distinct_document_pages"] + sum(new.values()),
                unreadable_text_numbers=total["text_unclear"], extra_lab_receipts=len(linked),
                matching_lab_file_links=p90.summary()["status_counts"]["same_group_a_file"] + len(linked),
                official_lab_group_assignments=None, teaching_capacity=None, enrolled_students=None)


def load(path=ARCHIVE):
    info = read(path)
    require(digest(info) == FINGERPRINT, "Receipt snapshot changed")
    coverage(info)
    return info


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", run_id="austin-p96-followup-v1",
               scenario_id="ut_public_index_receipts_reconciled", evidence_type="real_partial",
               pass_95=None, status="reference_only", coverage=coverage(load()),
               blocker="mixed_date_public_documents_no_registration_inventory",
               artifact_path="university/longhorn/neuro_follow/rechecked/README.md")
