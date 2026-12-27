"""Join compact English annotations to every reviewed URL and observation, without fetching pages."""
from collections import Counter, defaultdict
import json
from pathlib import Path

from ..provenance import atlas

NOTES = Path(__file__).with_name("source_notes.json")
AREAS = {"Access": "Student records", "Timetables": "Class listings", "Rooms": "Room assignments",
         "Instructors": "Teaching roles", "Measures": "Registration data"}
FORMAL = ("N", "K", "hard_violations", "pass_95")


def _sentence(text):
    if (not isinstance(text, str) or not text.strip() or len(text) > 300 or
            any(c in text for c in "\n\r<>[]|") or "://" in text):
        raise ValueError("Invalid campus annotation")
    return text


def project(report, captions, citation):
    """One address per school and page, including pages that answer several questions."""
    atlas.verify(report)
    if (captions["atlas"] != atlas.FROZEN or report["evidence_type"] != "real_partial"
            or report["status"] != "reference_only" or set(AREAS) != set(atlas.AREAS)):
        raise ValueError("Review the English captions for the new source edition")
    campuses = {x["school_id"]: x for x in report["campuses"]}
    if campuses.keys() != captions["schools"].keys():
        raise ValueError("Missing campus captions")
    grouped = {school: {} for school in campuses}
    observed = defaultdict(set)
    seen_urls = set()
    for row in report["sources"]:
        school, key, url = row["school_id"], row["source_id"], citation(row["url"])
        if url in seen_urls or key in grouped[school] or any(c.isspace() or c in '<>"|' for c in url):
            raise ValueError("Invalid or repeated campus page")
        seen_urls.add(url)
        grouped[school][key] = {"source_id": key, "url": url, "notes": []}
    for note in report["observations"]:
        school, key, area = note["school_id"], note["source_id"], note["area"]
        entry = grouped[school][key]
        lookup = key + "/" + area
        if entry["url"] != note["url"] or lookup in observed[school] or area not in AREAS:
            raise ValueError("Observation lost its source or topic")
        observed[school].add(lookup)
        caption = captions["schools"][school]["notes"].get(lookup)
        entry["notes"].append({"area": area, "text": _sentence(caption)})
    results = {}
    for school, item in campuses.items():
        pages = list(grouped[school].values())
        text = captions["schools"][school]
        counts = Counter(n["area"] for p in pages for n in p["notes"])
        if (observed[school] != text["notes"].keys() or len(pages) != item["sources"]
                or len(observed[school]) != item["notes"] or any(not p["notes"] for p in pages)
                or any(counts[k] != item["counts"][k] for k in AREAS)
                or any(item[field] is not None for field in FORMAL)):
            raise ValueError("Campus evidence scope changed")
        results[school] = dict(unit=str(item["unitid"]), pages=pages,
                               timing=_sentence(text["calendar"]), need=_sentence(text["need"]),
                               formal={key: item[key] for key in FORMAL})
    overview = {"checked": report["checked"], "term": report["review_term"], "edition": report["schema"],
                "evidence_type": report["evidence_type"], "status": report["status"],
                "urls": len(seen_urls), "observations": len(report["observations"]),
                "topics": AREAS, "source_digest": atlas.FROZEN}
    return results, overview


def build(citation):
    return project(atlas.build(), json.loads(NOTES.read_text(encoding="utf-8")), citation)
