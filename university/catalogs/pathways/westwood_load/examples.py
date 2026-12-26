"""Join weekly catalog characteristics to published curricular examples, one source column at a time."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
import re

from ...verify import require
from ..tassels import records as tassels
from . import targets

QUARTERS = ("fall", "winter", "spring", "summer")
YEARS = ("Freshman Year", "Sophomore Year", "Junior Year", "Senior Year")
TRANSFER = ("FIRST YEAR", "SECOND YEAR", "THIRD YEAR")
NOMINAL = targets.POLICY["units"]["nominal_hours_per_unit"] * 60


def _slot(position, labels, units, code, reason, *, notes=None, mapping="printed"):
    return {"position": position, "labels": labels, "template_units": units, "code": code, "issue": reason,
            "notes": notes or [], "mapping": mapping}


def _engineering(page, term):
    slots = []
    for n, value, labels, flags, notes in term["cells"]:
        scalar = int(value) if re.fullmatch("[0-9]+", value) else None
        reason = ("open" if not labels else "ambiguous" if len(labels) != 1 or flags or "/" in labels[0]
                  else "uncertain_units" if scalar is None else None)
        slots.append(_slot(n, labels, scalar if scalar is not None else value, labels[0] if not reason else None,
                           reason, notes=notes))
    yield {"template_id": f"samueli-{page['at']}", "family": "engineering", "program_id": page["program_id"],
           "locator": {"page_position": page["at"], "heading_row": term["heading"]},
           "url": page["url"], "template_period": page["label"], "plan_issue": None,
           "source_load_check": page["check"], "year": YEARS.index(term["year"]) + 1,
           "season": QUARTERS[("1st Quarter", "2nd Quarter", "3rd Quarter").index(term["quarter"])],
           "season_origin": "relative_position", "items": slots}


def _transfer(page, track, term):
    tag = "summer" if track["with_summer"] else "regular"
    slots = [_slot(n, [c] if c else [], None, c, None if c else "open", notes=[note] if note else [])
             for n, c, note in term["cells"]]
    yield {"template_id": f"samueli-{page['at']}-{track['variant']}-{tag}", "family": "transfer",
           "program_id": page["program_id"], "locator": {"page_position": page["at"], "column": term["column"]},
           "url": page["url"], "template_period": page["label"], "plan_issue": None,
           "source_load_check": "no_template_units", "year": TRANSFER.index(term["year"]) + 1,
           "season": term["term"].lower(), "season_origin": "printed", "items": slots}


def _tassels(index, page, term, issue):
    slots = []
    for item in term["items"]:
        labels = item.get("labels", [])
        code = targets.alias(labels[0]) if len(labels) == 1 and not item.get("links") else None
        reason = ("open" if not labels else "ambiguous" if len(labels) != 1 or item.get("links") else
                  "unresolved_prefix" if not code else None)
        slots.append(_slot(item["line"], labels, item["units"], code, reason,
                           notes=[item["footnote"]] if "footnote" in item else [],
                           mapping="printed" if labels == [code] else "alias" if code else None))
    yield {"template_id": f"tassels-{index}", "family": "tassels", "program_id": page["program_id"],
           "locator": {"page": page["page"], "band": term["band"], "column": term["column"]},
           "url": page["url"], "template_period": "Fall 2024", "plan_issue": issue,
           "source_load_check": "flagged" if issue else "unflagged", "year": term["year"],
           "season": term["season"], "season_origin": term["season_origin"], "items": slots}


def templates():
    for page in targets.samueli():
        if page["role"] == "quarter_plan":
            for term in page["blocks"]:
                yield from _engineering(page, term)
        elif page["role"] == "transfer":
            for track in page["tracks"]:
                for term in track["periods"]:
                    yield from _transfer(page, track, term)
    for i, page in enumerate(tassels.load_paths(), 1):
        flags = sorted({flag for flag, *_ in tassels.problems(page)})
        for term in page["terms"]:
            yield from _tassels(i, page, term, flags or None)


def offering_index():
    """Preserve original bulletin markers (including deletions). A planned quarter is not an enrollment."""
    index = defaultdict(list)
    for page in targets.samueli():
        if page["role"] != "tentative":
            continue
        for n, code, flags in page["rows"]:
            for season, state in zip(QUARTERS[:3], flags, strict=True):
                index[code, season].append({"source": page["url"], "row": n, "marker": state,
                                            "term": season.title() + (" 2026" if season == "fall" else " 2027")})
    return index


def _amounts(activities):
    if not activities or any(v["min_minutes"] is None or v["max_minutes"] is None for v in activities):
        return None
    return [sum(v["min_minutes"] for v in activities), sum(v["max_minutes"] for v in activities)]


def workload(records):
    """A sum for a selected set of codes only. Missing explicit outside study stays unknown."""
    if not records:
        return None
    require(len({v["code"] for v in records}) == len(records), "duplicate selected code")
    rows = [a for r in records for a in r["activities"]]
    formats = defaultdict(list)
    for a in rows:
        formats[a["activity"]].append(a)
    explicit = [r for r in records if any(a["activity"] == "Outside study" for a in r["activities"])]
    direct = [a for a in rows if a["activity"] != "Outside study"]
    contacts_present = all(any(a["activity"] != "Outside study" for a in r["activities"]) for r in records)
    contact = _amounts(direct) if contacts_present else None
    outside = _amounts(formats.get("Outside study", [])) if len(explicit) == len(records) else None
    credit = [sum(r["units"][i] for r in records) for i in (0, 1)] if all(r["units"] for r in records) else None
    result = {"courses": len(records), "units": credit, "contact_minutes": contact,
              "outside_minutes": outside, "outside_explicit_courses": len(explicit),
              "component_minutes_when_present": {k: _amounts(v) for k, v in sorted(formats.items())},
              "reported_total_minutes": _amounts(rows) if contact is not None and outside is not None else None,
              "normative_minutes": [NOMINAL * v for v in credit] if credit else None}
    return result


def join(quarter, lookup, offerings):
    """Eligibility here refers only to analytical comparison of course labels and credit amounts."""
    counts = Counter(s["code"] for s in quarter["items"] if s["code"])
    items, chosen = [], []
    for row in quarter["items"]:
        code = row["code"]
        reason = row["issue"]
        course = lookup.get(code)
        unit_match = None
        posting = offerings.get((code, quarter["season"]), [])
        if course and isinstance(row["template_units"], int):
            unit_match = course["units"] == [row["template_units"]] * 2
        if not reason:
            if counts[code] > 1:
                reason = "duplicate_in_column"
            elif quarter["plan_issue"]:
                reason = "flagged_plan"
            elif not course:
                reason = "course_not_observed"
            elif not course["units"] or course["units"][0] != course["units"][1]:
                reason = "no_single_catalog_units"
            elif unit_match is False:
                reason = "unit_mismatch"
        if reason is None:
            chosen.append(course)
        posting_status = ("unknown" if not posting else "ambiguous" if len(posting) != 1 else posting[0]["marker"])
        items.append({**row, "issue": reason, "unit_match": unit_match,
                      "catalog_units": course["units"] if course else None,
                      "course_url": course["url"] if course else None,
                      "nominal_comparison": posting,
                      "posting_status": posting_status, "tentatively_listed": posting_status == "listed"})
    comparisons = [r for r in items if r["issue"] is None]
    listed = {r["nominal_comparison"][0]["term"] for r in comparisons if r["tentatively_listed"]}
    shared = len(listed) == 1 and all(r["tentatively_listed"] for r in comparisons)
    return {**quarter, "items": items, "eligible_codes": [r["code"] for r in chosen],
            "all_positions_aligned": bool(items) and len(items) == len(chosen),
            "weekly": workload(chosen), "calendar_year": None,
            "listed_subset_term": next(iter(listed)) if shared else None}


def quarters(lookup):
    offerings = offering_index()
    seen = set()
    for q in templates():
        key = q["template_id"], q["year"], q["season"]
        require(q["season"] in QUARTERS and key not in seen, "unknown or duplicate template period")
        seen.add(key)
        yield join(q, lookup, offerings)


def pairs(lookup):
    """Positional comparisons, no inferred demand or guaranteed co-registration."""
    for q in quarters(lookup):
        selected = [s for s in q["items"] if s["issue"] is None]
        for a, b in combinations(selected, 2):
            codes = [a["code"], b["code"]]
            yield {k: q[k] for k in ("template_id", "program_id", "family", "url", "locator", "year", "season")} | {
                "codes": codes, "positions": [a["position"], b["position"]],
                "both_listed": a["tentatively_listed"] and b["tentatively_listed"],
                "weekly": workload([lookup[c] for c in codes])}
