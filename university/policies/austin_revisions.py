"""P88. UT Austin print-vs-syllabus disagreement ledger for five flagged registrations.

Only apply in a named sensitivity run. Neither source is overwritten.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from . import austin, austin_hb, austin_neuro

ROOT = "https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/"
DIGESTS = {
    "17364720": "6dcee3af7d9e18a3d147e69ac87015009b8ab582210337236f8c631fe37178fc",
    "17387662": "a9506558251ce4c26cbabe9d6b338019812e3805f9e977782be68e009fad68f9",
    "17373301": "444cd12df6a3e9e521240f1d3d218b3707e32103ded20ea419d33013c7c734bd",
    "17365536": "f6b34383195ce14c875be334c3df7dc48433a09a4f8d304eff630d6603756a16",
}
CONFLICTS = ("15375", "39285", "39290", "51725", "62810")
# Explicit BIO discussion rows on pp. 2–3. No adjacent-number time inference.
BIO = {
    "51395": ("R", "08:30", "09:30", "JES", "A207A"),
    "51400": ("W", "11:00", "12:00", "GDC", "6.202"),
    "51405": ("R", "12:30", "13:30", "MEZ", "1.102"),
    "51410": ("W", "13:00", "14:00", "MEZ", "2.124"),
    "51415": ("W", "14:00", "15:00", "PAR", "208"),
    "51420": ("W", "15:00", "16:00", "PMA", "5.112"),
    "51515": ("W", "12:00", "13:00", "PMA", "5.112"),
    "51520": ("W", "13:00", "14:00", "PMA", "5.112"),
    "51525": ("R", "13:00", "14:00", "MEZ", "1.216"),
    "51530": ("W", "14:00", "15:00", "PMA", "5.122"),
    "51535": ("R", "14:00", "15:00", "JES", "A307A"),
    "51540": ("R", "15:30", "16:30", "JES", "A217A"),
    "51715": ("W", "09:00", "10:00", "JES", "A305A"),
    "51720": ("W", "10:00", "11:00", "GAR", "2.112"),
    "51725": ("W", "16:00", "17:00", "ECJ", "1.222"),
    "51730": ("W", "17:00", "18:00", "ECJ", "1.308"),
    "51735": ("R", "16:30", "17:30", "JES", "A217A"),
    "51740": ("W", "15:00", "16:00", "ECJ", "1.314"),
}


def _meet(role, days, start, end, building, room):
    return dict(role=role, days=days, start=start, end=end, building=building, room=room)


def documents():
    """Typed facts, no syllabus content. 'related' rows are not automatic replacements."""
    for u, slot in BIO.items():
        if u <= "51420":
            main = _meet("lecture", "MWF", "09:00", "10:00", "WEL", "2.122")
        elif u <= "51540":
            main = _meet("lecture", "MWF", "11:00", "12:00", "GEA", "105")
        else:
            main = _meet("lecture", "MWF", "12:00", "13:00", "GEA", "105")
        yield dict(course="BIO 311C", unique=u, doc="17364720", page=2 if u <= "51400" else 3,
                   status="direct" if u >= "51715" else "related",
                   meetings=[main, _meet("discussion", *slot)],
                   midterms=["2026-09-14", "2026-10-09", "2026-11-09"],
                   midterm_basis="in_class_50_minutes", assessment_page=9,
                   final_date_hint="2026-12-10", final_time=None)
    for u, start, end in (("62810", "13:00", "13:50"), ("62815", "14:00", "14:50")):
        yield dict(course="SDS 320E", unique=u, doc="17373301", page=1, status="direct",
                   meetings=[_meet("lecture", "MW", "14:00", "15:15", "UTC", "4.112"),
                             _meet("lab", "T", start, end, "FAC", "101B")])
    yield dict(course="E S 277K", unique="15375", doc="17387662", page=1,
               status="component_count_changed", meetings=[_meet("class", "MW", "08:00", "10:00", "ECJ", "3.122")])
    yield dict(course="GRG 401C", unique="39285", doc="17365536", page=1, status="lab_time_unknown",
               meetings=[_meet("lecture", "MWF", "09:00", "10:00", "ART", "1.110"),
                         _meet("lab", None, None, None, "RLP", "3.102")], lab_minutes=75)
    yield dict(course="GRG 401C", unique="39290", doc=None, page=None, status="no_index_match", meetings=[])


def checks(rows, docs):
    printed = {r["unique"]: r for r in rows}
    links = {(r["unique"], r["course"]): r["url"] for r in docs}
    for s in documents():
        u, code = s["unique"], s["course"]
        prior = printed[u]
        if prior["course"] != code:
            raise ValueError("Mismatched print number")
        url = ROOT+s["doc"]+"/" if s["doc"] else None
        public = links.get((u, code))
        if s["status"] == "related":
            if not public or public == url:
                raise ValueError("Unexpected relationship to companion document")
        elif public != url:
            raise ValueError("Index join differs from reviewed source")
        fields = ("days", "start", "end", "building", "room")
        old = [[m[k] for k in fields] for m in prior["meetings"]]
        new = [[m[k] for k in fields] for m in s["meetings"]]
        yield dict(**s, source=url, indexed_document=public, print_page=prior["page"],
                   original=old, changed=old != new if new else None,
                   original_overlap=list(austin_neuro.conflicts(prior)))


def overlay(rows, *, allow_related=False, allow_component_replacement=False):
    """Optional sensitivity projection. Use original printed contacts for comparison.

    Extra instructor labels are never inferred. For SDS the printed/standard
    occupancy boundary is retained separately from the syllabus teaching end.
    The E S component-count change is quarantined by default.
    """
    overrides = {r["unique"]: r for r in documents() if r["status"] == "direct"
                 or (allow_related and r["status"] == "related")
                 or (allow_component_replacement and r["status"] == "component_count_changed")}
    result = []
    for row in rows:
        s = overrides.get(row["unique"])
        if not s:
            result.append(row)
            continue
        if row["course"] != s["course"]:
            raise ValueError("Wrong print course")
        candidate = deepcopy(row)
        meetings = []
        for i, item in enumerate(s["meetings"]):
            prior = row["meetings"][i]
            dates = austin.regular_dates(item["days"])
            m = dict(prior, **item, dates=dates, date_basis="syllabus_weekly_projection",
                     document=ROOT+s["doc"]+"/", document_page=s["page"], staffing_reconfirmed=None)
            if "candidate_dates" in m:
                m.update(candidate_dates=dates, candidate_basis="syllabus_weekly_projection")
            if s["course"] == "SDS 320E":
                m["room_end"] = ("15:30" if i == 0 else "14:00" if s["unique"] == "62810" else "15:00")
                m["room_end_basis"] = "conservative_interval_scenario"
            meetings.append(m)
        candidate.update(meetings=meetings, syllabus_evidence=s["status"],
                         print_components=len(row["meetings"]), change_authorized=None)
        if "internal_overlap" in candidate:
            candidate["internal_overlap"] = list(austin_neuro.conflicts(candidate))
            candidate["missing_locations"] = [m["index"] for m in meetings if not m["room"]]
        result.append(candidate)
    return result


def verify_files(folder):
    import pymupdf
    for key, expected in DIGESTS.items():
        data = (Path(folder) / (key+".pdf")).read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("Recheck changed syllabus")
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            for item in documents():
                if item["doc"] != key:
                    continue
                text = doc[item["page"]-1].get_text()
                if key != "17365536" and item["unique"] not in text:
                    raise ValueError("Changed syllabus locator")
    return len(DIGESTS)


def summary():
    return dict(audited_numbers=5, source_documents=4, overlap_retimed=["51725", "62810"],
                additional_review=["15375", "39285", "39290"],
                rows_by_status=dict(Counter(s["status"] for s in documents())),
                verified_uniques_with_allocation=None)


def progress_rows():
    yield dict(school_id="utexas.edu", term="2026-fall", scenario_id="ut_print_syllabus_disagreements",
               run_id="austin-revisions-p88-20261226", evidence_type="real_partial",
               artifact_path="university/policies/AUSTIN_REVISIONS.md", status="reference_only",
               blocker="missing_component_authority_lab_time_and_one_unmatched_number", coverage=summary())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir")
    parser.add_argument("--print-file")
    parser.add_argument("--index")
    args = parser.parse_args()
    if args.dir:
        verify_files(args.dir)
    if args.print_file or args.index:
        if not (args.print_file and args.index):
            parser.error("Provide both --print-file and --index")
        for record in checks(austin.sections(args.print_file), austin_hb.sections(args.index)):
            print(json.dumps(record))
    else:
        print(json.dumps(summary(), indent=2))
