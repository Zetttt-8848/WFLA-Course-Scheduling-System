"""Keep linked registrable components distinct from printed program seat labels."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
import re

from ...policies.atlanta import meetings
from ..relocations.review import NONE, digest, official, read, require

HERE = Path(__file__).resolve().parent
CLAIMS = "2d54a05510bd4f9c721846dc71249991ee46e7c2e809055cef53427286d8067c"
LABELS = "7b3bb4ba14769f62b65c8b60b46f9c29346c917799277274805d273a49790ef6"


def load():
    claims = read(HERE / "claims.json")
    labels = read(HERE / "labels.json")
    require(digest(claims) == CLAIMS and digest(labels) == LABELS, "Honors snapshot changed")
    return claims, labels


def sections(rows, x, index):
    """Merge exactly the page break observed in the HTS course block."""
    split = x["specifics"]["hts2016"]
    groups = {}
    refs = set()
    for page, ids, seats, both in rows:
        require(page not in groups and isinstance(ids, list)
                and all(re.fullmatch(r"\d{5}", crn) for crn in ids)
                and not (set(ids) & refs) and len(set(ids)) == len(ids), "Duplicate or invalid CRN")
        refs.update(ids)
        if seats is None:
            pages = split["pages"][index]
            require(pages == [page - 1, page] and ids == [split["ref"]]
                    and groups[page - 1]["ids"] == [] and both is False, "Unexpected page break")
            groups[page - 1]["ids"] = ids
            continue
        require(type(seats) is int and seats > 0 and type(both) is bool, "Invalid seat label")
        groups[page] = {"ids": ids, "seats": seats, "linked": both}
    gt = x["specifics"]["gt2030"]
    gt_page = gt["pages"][index]
    require(groups[gt_page]["seats"] == gt["seats_label"] and
            len(groups[gt_page]["ids"]) == gt["listed_counts"][index], "Review multiple sections")
    unresolved = gt["seats_label"]
    if index == 0:
        inta = x["specifics"]["inta3230"]
        row = groups[inta["pages"][index]]
        require(not row["ids"], "Unexpected initial registration number")
        unresolved += row["seats"]
    elif index == 2:
        ml = x["specifics"]["ml"]
        row = groups[ml["page"]]
        require(row["ids"] == [ml["ref"]] and ml["number_in_title"] is None,
                "Revisit missing course number")
        unresolved += row["seats"]
    pages = set()
    paired = []
    for pair in x["pairs"]:
        page = pair["pages"][index]
        g = groups[page]
        require(g == dict(ids=pair["refs"], seats=pair["guide_seats"], linked=True)
                and len(pair["refs"]) == 2 and page not in pages, "Check companion or printed seat count")
        require(pair["mechanism"] in {"system", "manual", "unspecified"} and
                pair["companion"] in {"studio", "recitation", "lab"}, "Unsupported pair")
        pages.add(page)
        paired.append(g["seats"])
    require(pages == {p for p, g in groups.items() if g["linked"]}, "Missing registration obligation")
    for p, g in groups.items():
        if p not in pages and p != gt_page:
            require(len(g["ids"]) == 1 or (not index and p == x["specifics"]["inta3230"]["pages"][0]),
                    "Review non-pair section count")
    return refs, groups, dict(unique_crns=len(refs), printed_labels=len(groups),
                             label_sum=sum(g["seats"] for g in groups.values()),
                             ambiguous_label_sum=unresolved, paired_labels=len(paired),
                             paired_label_sum=sum(paired), duplicate_if_counted_per_component=sum(paired),
                             multiple_section_rows=len(groups[gt_page]["ids"]))


def crosscheck(claims):
    existing = {r["ref"]: r for r in meetings()}
    clocks = claims["specifics"]["math_clocks"]
    checks = []
    for ref, (days, start, building, room) in clocks.items():
        r = existing[ref]
        require(r["ug_catalog_listed"] and r["section"] in ("HP", "HP1") and r["clock_status"] == "fixed",
                "Revisit MATH Honors role")
        result = {
            "ref": ref, "course": r["course"], "section": r["section"], "guide_days": days,
            "guide_start": start, "department_days": r["days"], "department_start": r["start"],
            "department_end": r["end"], "same_room": (building, room) == (r["building_code"], r["room"]),
            "same_days": r["days"] == days, "same_start": r["start"] == start,
        }
        checks.append(result)
    math = [p for p in claims["pairs"] if p["course"].startswith("MATH ")]
    for p in math:
        require([existing[k]["section"] for k in p["refs"]] == ["HP", "HP1"]
                and all(existing[k]["course"] == p["course"] and existing[k]["type"] == "unresolved"
                        for k in p["refs"]), "Prior MATH snapshot differs")
    return dict(records=checks, course_pairs=len(math), labels_sum=sum(p["guide_seats"] for p in math),
                additional_roles=2 * len(math), prior_unresolved=sum(r["type"] == "unresolved" for r in existing.values()))


def audit(x, data):
    require(all(official(x["school_id"], x[k]) for k in
                ("authority_url", "index_url", "schedule_url", "rights_url")), "Source outside campus")
    editions = data["editions"]
    require(len(editions) == len(x["program_pages"]), "Edition count mismatch")
    out, previous, common, all_seen = [], set(), None, set()
    for i, source in enumerate(editions):
        rows = source["observations"]
        require(official(x["school_id"], source["url"]) and re.fullmatch("[0-9a-f]{64}", source["file_sha256"])
                and datetime.fromisoformat(source["checked"]) > datetime.fromisoformat(source["last_modified"])
                and (not i or source["last_modified"] > editions[i - 1]["last_modified"]),
                "Source version or date order changed")
        require(digest(rows) == source["page_digest"] and [r[0] for r in rows] ==
                list(range(x["program_pages"][i] + 1, source["pages"] + 1)), "Omitted guide page")
        refs, groups, summary = sections(rows, x, i)
        m = x["specifics"]["math4803"]
        require(groups[m["pages"][i]] == dict(ids=[m["ref"]], seats=m["seats_label"], linked=False),
                "Revisit MATH 4803")
        out.append(dict(url=source["url"], last_modified=source["last_modified"],
                        pages=source["pages"], checked=source["checked"], **summary,
                        common_with_previous=len(previous & refs) if i else None,
                        added=sorted(refs - previous) if i else None,
                        dropped=sorted(previous - refs) if i else None))
        common = refs if common is None else common & refs
        all_seen.update(refs)
        previous = refs
    require(set(x["specifics"]["math_clocks"]) <= common, "Missing MATH course")
    return dict(editions=out, common_crns=len(common), distinct_crns=len(all_seen), math=crosscheck(x),
                mechanism_counts=dict(Counter(p["mechanism"] for p in x["pairs"])))


def build():
    x, observations = load()
    return dict(schema="gt_honors_review_v1", claims=x, claims_digest=CLAIMS, labels_digest=LABELS,
                **audit(x, observations), evidence_type="real_partial", status="reference_only",
                holdout_eligible=False, verified_seat_capacity=None, verified_eligibility=None,
                verified_term_demand=None, **NONE)


def progress_rows():
    x = build()
    c = x["claims"]
    yield dict(school_id=c["school_id"], term=c["term"], scenario_id="honors_component_evidence",
               run_id=x["schema"], coverage={"guide_counts": [r["unique_crns"] for r in x["editions"]],
                                             "common_crns": x["common_crns"], "links": x["mechanism_counts"],
                                             "math_companions": x["math"]["course_pairs"]},
               blocker="preliminary_seat_labels_without_eligibility_enrollment_or_demand",
               evidence_type=x["evidence_type"], status=x["status"], **NONE,
               artifact_path="university/provenance/atlanta_honors/README.md")
