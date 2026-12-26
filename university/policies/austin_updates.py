"""P93. Fall 2026 UT Austin math/biology clock and room evidence. Optional, not a replacement feed."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json

from . import austin, austin_neuro, austin_revisions

ROOT = austin_revisions.ROOT
BIO = "BIO 311C"
CALC = "M 408C"
# Course, document, page, P82 component index, exact P87-linked numbers, P82 vs later
# syllabus slots, evidence status. Room-only cases preserve the printed room-use boundary.
FACTS = (
    (BIO, "17364335", 1, 1, ("51335", "51340", "51345", "51350", "51355", "51360"),
     "TR 08:00 09:30 WEL 1.316", "TR 12:30 14:00 WEL 1.308", "discussion_not_reconfirmed"),
    (BIO, "17807384", 1, 1, ("51575", "51580", "51585", "51590"),
     "TR 11:00 12:30 - -", "TR 15:30 17:00 WEL 1.316", "discussion_not_reconfirmed"),
    (BIO, "17371846", 1, 1, ("51365", "51370", "51375", "51380", "51385", "51390"),
     "MWF 09:00 10:00 GSB 2.124", "MW 08:00 09:30 GSB 2.124", "discussion_page_3_matches"),
    (BIO, "17807353", 1, 1, ("51455", "51460", "51465", "51470", "51475", "51480"),
     "MWF 10:00 11:00 GSB 2.124", "MW 09:30 11:00 GSB 2.124", "discussion_page_3_matches"),
    (BIO, "17384463", 1, 1, ("51485", "51490", "51495", "51500", "51505", "51510"),
     "MWF 10:00 11:00 PAI 3.02", "MWF 10:00 11:00 GEA 105", "room_change_contact_end_1050"),
    (BIO, "17376369", 3, 2, ("51770",),
     "R 09:30 10:30 - -", "R 09:30 10:30 ETC 2.132", "discussion_room_identified"),
    (CALC, "17375055", 1, 1, ("58385", "58390"),
     "TR 09:30 11:00 GSB 2.126", "TR 09:30 11:00 PMA 4.102", "lecture_room_change"),
    (CALC, "17415933", 1, 2, ("58400",),
     "MW 14:00 15:00 PMA 6.104", "MW 14:00 15:00 UTC 1.104", "discussion_room_change"),
    (CALC, "17415937", 1, 2, ("58440",),
     "MW 13:00 14:00 UTC 3.102", "MW 13:00 14:00 CPE 2.212", "discussion_room_change"),
    (CALC, "17371830", 1, 2, ("58470",),
     "TR 11:00 12:00 - -", "TR 11:00 12:00 UTC 3.124", "discussion_room_identified"),
    (CALC, "17365981", 1, 1, ("58510", "58515"),
     "MWF 10:00 11:00 GAR 0.102", "MWF 10:00 11:00 ECJ 1.202", "lecture_room_change"),
)
DISCUSSIONS = {
    "51365": "W 11:00 12:00 JES A209A", "51370": "W 12:00 13:00 ECJ 1.308",
    "51375": "W 13:00 14:00 ECJ 1.304", "51380": "R 13:00 14:00 JGB 2.202",
    "51385": "R 14:00 15:00 WAG 208", "51390": "R 15:30 16:30 WAG 208",
    "51455": "R 08:30 09:30 JES A215A", "51460": "R 09:30 10:30 JES A215A",
    "51465": "R 11:00 12:00 JES A215A", "51470": "W 13:00 14:00 JES A218A",
    "51475": "W 14:00 15:00 JES A216A", "51480": "W 15:00 16:00 JES A216A",
}
FIELDS = ("days", "start", "end", "building", "room")


def _fields(slot):
    return dict(zip(FIELDS, (None if x == "-" else x for x in slot.split()), strict=True))


def changes():
    for course, doc, page, component, ids, old, new, status in FACTS:
        for u in ids:
            yield dict(course=course, unique=u, source=ROOT+doc+"/", page=page, component=component,
                       old=_fields(old), new=_fields(new), status=status,
                       time_changed=old.split()[:3] != new.split()[:3],
                       contact_end="10:50" if status.endswith("1050") else None,
                       discussion_check=_fields(DISCUSSIONS[u]) if u in DISCUSSIONS else None,
                       eligible_for_default_overlay=status != "discussion_not_reconfirmed")


def additions():
    """New P87 numbers inside an explicit syllabus range. No associated discussion allocation."""
    for u in ("51593", "51594"):
        yield dict(course=BIO, unique=u, source=ROOT+"17807384/", page=1,
                   lecture=_fields("TR 15:30 17:00 WEL 1.316"), discussion=None,
                   level=None, seats=None, complete=False, enrollment_authorized=None)


def _validate(rows, docs):
    by_id = {r["unique"]: r for r in rows}
    links = {r["unique"]: r for r in docs}
    if len(by_id) != len(rows) or len(links) != len(docs):
        raise ValueError("Duplicate registration identifiers")
    for e in (*changes(), *additions()):
        u = e["unique"]
        r = links.get(u)
        if not r or r["course"] != e["course"] or r["url"] != e["source"] or r["term"] != "2026-fall":
            raise ValueError("Recheck syllabus crosswalk")
        if "old" not in e:
            if u in by_id:
                raise ValueError("Unexpected earlier entry")
            continue
        if u not in by_id or by_id[u]["course"] != e["course"]:
            raise ValueError("Recheck P82 number")
        m = by_id[u]["meetings"][e["component"]-1]
        if m["index"] != e["component"] or any(m[k] != v for k, v in e["old"].items()):
            raise ValueError("Recheck P82 clock and site")
        if e["discussion_check"]:
            d = by_id[u]["meetings"][1]
            if any(d[k] != v for k, v in e["discussion_check"].items()):
                raise ValueError("Recheck BIO discussion mapping")


def overlay(rows, docs, *, retain_unverified_discussions=False):
    """Explicit later-syllabus scenario, preserving P82 staff tags as unconfirmed.

    By default the ten uncertain BIO rows remain unchanged. If requested, put the
    new lecture next to an OLD discussion for contradiction testing, never deleting
    either side. Do not convert an incomplete offering to a selectable class.
    """
    rows = list(rows)
    _validate(rows, list(docs))
    edits = {r["unique"]: r for r in changes()
             if r["eligible_for_default_overlay"] or retain_unverified_discussions}
    result = []
    for original in rows:
        e = edits.get(original["unique"])
        if not e:
            result.append(original)
            continue
        r = deepcopy(original)
        m = r["meetings"][e["component"]-1]
        m.update(e["new"], document=e["source"], document_page=e["page"],
                 staffing_reconfirmed=None, contact_end=e["contact_end"], print_site=e["old"])
        if e["time_changed"]:
            dates = austin.regular_dates(m["days"])
            m.update(dates=dates, date_basis="syllabus_weekly_projection")
            if "candidate_dates" in m:
                m.update(candidate_dates=dates, candidate_basis="syllabus_weekly_projection")
        if e["discussion_check"]:
            r["meetings"][1].update(document=e["source"], document_page=3, staffing_reconfirmed=None)
        if not e["eligible_for_default_overlay"]:
            r["meetings"][1]["basis_warning"] = "printed_discussion_retained_for_sensitivity_only"
        r.update(syllabus_update=e["status"], change_authorized=None,
                 internal_overlap=list(austin_neuro.conflicts(r)),
                 missing_locations=[x["index"] for x in r["meetings"] if not x["room"]])
        result.append(r)
    return result


def review(rows, docs):
    updated = overlay(rows, docs, retain_unverified_discussions=True)
    changes_by_id = {e["unique"]: e for e in changes()}
    for r in updated:
        e = changes_by_id.get(r["unique"])
        if e:
            yield dict(e, mixed_version_overlap=r["internal_overlap"],
                       hypothetical_only=not e["eligible_for_default_overlay"])


def summary():
    items = list(changes())
    return dict(edits_by_course=dict(Counter(r["course"] for r in items)),
                changes=len(items), clock_changes=sum(e["time_changed"] for e in items),
                missing_rooms_with_evidence=sum(e["old"]["room"] is None for e in items),
                direct_scenario=sum(e["eligible_for_default_overlay"] for e in items),
                rechecked_discussions=len(DISCUSSIONS), additions_with_missing_discussions=2,
                mixed_version_overlaps=["51580", "51585"], enrollment_limit=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_bio_math_room_updates",
               run_id="austin-updates-p93-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_UPDATES.md", status="reference_only",
               blocker="unconfirmed_discussion_links_and_new_registration_components", coverage=summary())


if __name__ == "__main__":
    print(json.dumps(summary(), indent=2))
