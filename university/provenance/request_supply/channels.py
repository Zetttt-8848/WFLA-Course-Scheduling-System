"""Audit public campus guidance and identifiers without student data."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, urlopen

from ...baseline.replay import population
from ...campus.protocol import digest
from ..registry import allowed_url
from ..relocations.review import NONE, read, require
from .irvine_websoc import tablet

HERE = Path(__file__).resolve().parent
DAY = "2026-12-29"
ID = "request-supply-channels-v1"
CHECKSUM = "04a337a0f7a92d1af224ef00ed7b90b55e0c84f50ac8dfa5282b52e8148c6040"
STAGES = {"request", "queue", "eligibility", "decision", "capacity", "section"}
KINDS = {"guide", "interface", "directory", "dictionary", "example"}
FIELDS = {"kind", "stage", "locator", "period", "url", "signal", "required", "origin",
          "headings", "distinct"}
TABLES = {
    "em_student_subject_choices": {"TERM_CODE", "STUDENT_REQUEST_ID", "PUT_ON_WAITLIST_CHECK",
                                   "ELIGIBLE_TO_PREREGISTER"} | {
        f"{which}_{col}" for which in ("PRIMARY", "ALT1", "ALT2")
        for col in ("SUBJECT_ID", "SECTION", "STATUS")
    },
    "em_student_waitlist_hist": {"TERM_CODE", "MASTER_SUBJ_ID", "SECTION", "CHANGE_STATUS_DATE",
                                 "WAITLIST_REQUEST_ID", "WAITLIST_REQUEST_HIST_ID", "WAITLIST_STATUS"},
    "em_enrollment_caps_snapshot": {"TERM_CODE", "SNAPSHOT_NAME", "SUBJECT_ID", "SECTION", "CAP",
                                    "PRIMARY_INSTRUCTOR_ID", "SECONDARY_INSTRUCTOR_ID"},
    "wtw_subject_section": {"TERM_CODE", "SUBJECT_ID", "MASTER_SUBJECT_ID", "SECTION_ID",
                            "SECTION_FORMAT", "MEET_PLACE", "MEET_TIME"},
}
BASE = "https://web.mit.edu/warehouse/metadata/fields/"


def _safe(value):
    return (type(value) is str and value == value.strip() and len(value) > 0 and value[0] not in "=+@"
            and not any(c in value for c in "[]|<>\\" + chr(96)) and value.isprintable())


def validate(data):
    keys = {s["domain"] for s in population()}
    require(set(data) == {"as_of", "retrieval", "evidence_type", "status", "batches", "campuses", "mit"}
            and data["as_of"] == DAY and data["retrieval"] == "official_text"
            and data["evidence_type"] == "real_partial" and data["status"] == "reference_only",
            "Unexpected review claim")
    require(bool(keys) and keys == set(data["campuses"]), "Missing school or extra campus")
    require([len(g) for g in data["batches"]] == [3, 3, 2], "Unexpected discovery design")
    for group in data["batches"]:
        for template in group:
            require(_safe(template) and template.startswith("site:{school} ")
                    and template.count("{") == template.count("}") == 1,
                    "Queries need one literal school placeholder")
    seen = set()
    for key, item in data["campuses"].items():
        require(set(item) == FIELDS and all(_safe(item[f]) for f in FIELDS - {"headings", "distinct"}),
                f"Unexpected fields or text for {key}")
        require(item["kind"] in KINDS and item["stage"] in STAGES
                and item["origin"] in {"batch", "followup"}, f"Invalid source kind for {key}")
        base, mark, anchor = item["url"].partition("#")
        require(base not in seen and allowed_url(key, base)
                and (not mark or (base.lower().endswith(".pdf") and re.fullmatch(r"page=[1-9][0-9]*", anchor))),
                f"Source not attributable to {key}")
        seen.add(base)
        hits, distinct = item["headings"], item["distinct"]
        require(type(hits) is list and len(hits) == len(data["batches"])
                and all(type(h) is int and 0 <= h <= 13 for h in hits)
                and type(distinct) is int and max(hits) <= distinct <= sum(hits)
                and (distinct > 0 or item["origin"] == "followup"), f"Implausible search totals for {key}")
    mit = data["mit"]
    require(set(mit) == {"selector", "offers", "access", "dictionary"}
            and all(allowed_url("mit.edu", mit[k]) for k in ("selector", "offers", "access")),
            "Unexpected selector documentation")
    require(set(mit["dictionary"]) == set(TABLES), "Missing primary dictionary")
    for key, schema in mit["dictionary"].items():
        require(set(schema) == {"url", "fields"} and schema["url"] == BASE + key + ".html"
                and set(schema["fields"]) == TABLES[key]
                and all(re.fullmatch(r"DATE|(?:VARCHAR2|NUMBER)\([1-9][0-9]*\)", v)
                        for v in schema["fields"].values()), f"Invalid {key} declaration")
    require(data["campuses"]["mit.edu"]["url"] == mit["dictionary"]["em_student_subject_choices"]["url"],
            "Selector dictionary mismatch")
    return data


def load():
    data = validate(read(HERE / "channels.json"))
    require(digest(data) == CHECKSUM, "Reviewed channels changed")
    return data


def query_groups(data, key):
    require(key in data["campuses"], "Unknown school")
    return [[q.format(school=key) for q in group] for group in data["batches"]]


def heading_summary(groups, url):
    """Only count distinct HTTPS result headings within each batch. Ignore body links."""
    require(len(groups) == 3, "Expected three batches")
    selected = []
    for group in groups:
        require(all(x.startswith("https://") and not any(c.isspace() for c in x) for x in group),
                "Expected HTTPS heading URLs without surrounding text")
        selected.append(set(group))
    combined = set.union(*selected)
    from_search = url.partition("#")[0] in {h.partition("#")[0] for h in combined}
    return {"headings": [len(s) for s in selected], "distinct": len(combined),
            "origin": "batch" if from_search else "followup"}


def verify_headings(path):
    data = load()
    local = read(path.resolve())
    require(set(local) == set(data["campuses"]), "Missing search group")
    for key, groups in local.items():
        record = data["campuses"][key]
        got = heading_summary(groups, record["url"])
        require(got == {k: record[k] for k in got}, f"Review changed headings for {key}")


def selected_types(html, expected):
    found = {}
    for row in tablet(html):
        cells = [c.strip() for c in row.split("|")]
        code = cells[0]
        if code not in expected:
            continue
        require(len(cells) == 4 and code not in found, "Unexpected dictionary shape")
        _, _, datatype, width = cells
        found[code] = f"{datatype}({width})" if width else datatype
    require(found == expected, "Field definitions changed")
    return found


def verify_dictionary():
    """Only request the four allowlisted, public column definitions. No warehouse queries."""
    for key, table in load()["mit"]["dictionary"].items():
        req = Request(table["url"], headers={"User-Agent": "WFLA-public-dictionary-review/1.0"})
        with urlopen(req, timeout=25) as response:
            require(response.geturl() == table["url"], "Unexpected dictionary redirect")
            html = response.read(1_000_000).decode("utf8")
        found = selected_types(html, table["fields"])
        print(key, len(found))
        sleep(1)


def progress_rows():
    data = load()
    for key, src in data["campuses"].items():
        yield dict(school_id=key, term="review-" + DAY, scenario_id="request_supply_interfaces",
                   run_id=ID, status=data["status"], evidence_type=data["evidence_type"], **NONE,
                   coverage=dict(source_kind=src["kind"], stage=src["stage"], batch_count=len(src["headings"]),
                                 distinct_headings=src["distinct"], source_in_batch=src["origin"] == "batch",
                                 complete_request_archive_verified=False),
                   blocker="missing_authorized_complete_request_and_resource_join",
                   artifact_path="university/provenance/request_supply/README.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", choices=[s["domain"] for s in population()] + ["all"])
    parser.add_argument("--headings", type=Path)
    parser.add_argument("--dictionary", action="store_true")
    args = parser.parse_args()
    review = load()
    if args.queries:
        for campus in review["campuses"]:
            if args.queries in ("all", campus):
                for n, batch in enumerate(query_groups(review, campus), 1):
                    for query in batch:
                        print(campus, n, query, sep="\t")
    if args.headings:
        verify_headings(args.headings)
    if args.dictionary:
        verify_dictionary()
    if not args.queries:
        print(ID, len(list(progress_rows())), CHECKSUM)
