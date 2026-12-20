"""Reconstruct gaps in published Fall 2026 FIG times, without changing the frozen source."""
from __future__ import annotations

from collections import Counter
import json

from . import wisconsin_figs as figs
from ..common import check

PUBLIC = "https://public.enroll.wisc.edu/search"
REGISTER = "https://registrar.wisc.edu/course-search-enroll/"
OFFICE = "https://kb.wisc.edu/registrar/15259"
REPORT = "https://search.data.wisc.edu/specifications/30486"


def gaps(groups):
    ambiguities, timed = [], set()
    for group in groups:
        for slot in group["slots"]:
            if not slot["required"]:
                continue
            for option in slot["alternatives"]:
                for c in option["components"]:
                    key = (slot["course"], c["kind"], c["section"])
                    if c["status"] == "optional_discussion":
                        continue
                    if c["status"] == "timed":
                        timed.add(key)
                        continue
                    check(c["status"] in ("meridian_missing", "online_time_unknown"), "Unknown clock condition")
                    ambiguities.append((key, {
                        "school_id": group["school_id"], "campus_scope": "UW–Madison FIG",
                        "term": group["term"], "fig": group["fig"], "course": slot["course"],
                        "registration_number": slot["class_number"], "component": c["kind"],
                        "section": c["section"], "days": c.get("days"), "status": c["status"],
                        "published_slot": slot["meetings"], "confirmed_start": None, "confirmed_end": None,
                        "published_source": figs.URLS["detail"], "second_timetable": None,
                    }))
    counts = Counter(k for k, _ in ambiguities)
    for key, row in ambiguities:
        row["same_key_occurrences"] = counts[key]
        row["timed_same_key_in_fig"] = key in timed
        yield row


def pending_rows():
    yield from gaps(figs.templates())


def summary(rows):
    return {
        "affected_figs": len({r["fig"] for r in rows}),
        "registration_numbers": len({r["registration_number"] for r in rows}),
        "missing_count": len(rows),
        "timed_same_key": sum(r["timed_same_key_in_fig"] for r in rows),
        "statuses": {
            status: {"slots": sum(r["status"] == status for r in rows),
                     "distinct_keys": len({(r["course"], r["component"], r["section"])
                                           for r in rows if r["status"] == status})}
            for status in ("meridian_missing", "online_time_unknown")
        },
    }


if __name__ == "__main__":
    data = list(pending_rows())
    print(json.dumps({"summary": summary(data), "rows": data}, ensure_ascii=True, indent=2))
