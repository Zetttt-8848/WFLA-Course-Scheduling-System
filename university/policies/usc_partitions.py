"""USC 2026 Fall dates and label-level nominal bounds partitioned by session."""
from collections import defaultdict
from itertools import product
import json

from . import usc_dialogs, usc_sessions

BATCHES = ("biomedical", "extras")
DEN_REFERENCE = "https://viterbigrad.usc.edu/den-petition/"


def observations(batch):
    """Add the registrar's scope without substituting on-campus and online sections."""
    catalog = {r["session"]: r for r in usc_sessions.sessions()}
    for row in usc_dialogs.observations(batch):
        ref = catalog.get(row["session"], {})
        scope = ref.get("scope") if row["reference_status"] == "match" else None
        den = scope == "Viterbi DEN"
        yield dict(row, scope=scope, session_page=ref.get("page"),
                   campus_reference=scope == "General UPC", review_den=den,
                   review_den_source=DEN_REFERENCE if den else None,
                   den_permission=None, confirmed_location=None)


def groups(batch):
    """Mutually exclusive section IDs in this edition. Different pools can still share resources."""
    by_group = defaultdict(list)
    seen = set()
    for row in observations(batch):
        if row["section"] in seen:
            raise ValueError("Duplicate section ID")
        seen.add(row["section"])
        by_group[(row["course"], row["session"])].append(row)
    for (course, session), rows in by_group.items():
        labels, caps = defaultdict(list), defaultdict(int)
        for r in rows:
            kind = r["component"]
            labels[kind].append(r["section"])
            if caps[kind] is not None:
                caps[kind] = (caps[kind]+r["section_max"]) if r["section_max"] is not None else None
        scope, = set(r["scope"] for r in rows)
        yield dict(school_id="usc.edu", term="2026-fall", course=course, session=session,
                   scope=scope, source=rows[0]["date_source"], session_source=rows[0]["session_reference"],
                   checked=sorted({r["dates_retrieved"][:10] for r in rows}),
                   components=dict(labels), public_denominators=dict(caps),
                   label_ceiling=min(caps.values()) if None not in caps.values() else None,
                   actual_seats=None, pair_authorized=None, verified_registration=None)


def within_session(batch, course):
    """Sensitivity scenario only. This does not assert what WebReg pairs are permitted."""
    found = False
    for group in groups(batch):
        if group["course"] != course:
            continue
        found = True
        kinds = group["components"]
        for chosen in product(*kinds.values()):
            yield dict(course=course, session=group["session"], scope=group["scope"],
                       component_choices=dict(zip(kinds, chosen)), authorized=None)
    if not found:
        raise ValueError("No exact course label in batch")


def progress_rows():
    for batch in BATCHES:
        p = next(usc_dialogs.progress_rows(batch))
        yield dict(p, run_id=f"usc-dialogs-{batch}-v1-20261226",
                   artifact_path="university/policies/USC_PARTITIONS.md")


if __name__ == "__main__":
    print(json.dumps(dict(progress=list(progress_rows()), groups=[g for b in BATCHES for g in groups(b)]),
                     indent=2))
