"""Public DOI metadata searches only. Never fetch associated record files."""
from __future__ import annotations
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import time

QUERIES = {
    "original": ("course requests", "course registration", "registration attempts"),
    "seats": ("course waitlists", "course waitlist", "course shutouts", "course rationing", "course scarcity"),
    "allocation": ("course allocation", "course bidding", "class allocation", "course lottery"),
    "pref": ("course preferences", "course preference", "pre-registration", "course choice"),
    "assign": ("student sectioning", "course assignment", "section assignment", "student timetabling"),
    "enroll": ("co-enrollment", "coenrollment", "course enrollments", "course enrollment data", "enrollment network"),
    "unmet": ("unmet course", "unmet demand for courses", "course availability", "classes fill up", "course demand"),
    "petition": ("class registration", "university course enrollment", "course scheduling", "registration logs"),
    "ranked": ("course preferences", "course preference", "course choice", "preregistration choices"),
    "denied": ("course denial", "registration denial", "course rejection", "closed sections", "course rationing", "course lottery"),
    "lists": ("course waiting list", "course wait list", "class waitlist", "class wait list", "waitlisted students"),
    "choices": ("student course selection", "course selections", "course requests", "registrar records", "enrollment requests"),
    "events": ("enrollment attempts", "enrollment transactions", "add/drop data", "registration transactions", "student enrollment records"),
    "facilities": ("university course timetabling", "university course scheduling", "student class allocation", "course matching"),
    "pairs": ("co-enrollment network", "co-enrolment network", "co-registration network", "class enrollment data", "student course enrollments"),
    "conflicts": ("course scheduling conflicts", "course conflicts", "course timetabling", "student schedules", "course conflict matrix"),
    "distribution": ("course demand estimation", "course-level enrollment", "course level enrollment", "seat allocation", "course choice data"),
    "bundles": ("course bundles", "class preferences", "course registration data", "student-course assignments", "section preferences"),
}
MAX_PAGES = 30


def url(phrases, page=1):
    names = " OR ".join(f'"{x}"' for x in phrases)
    query = f'(titles.title:({names}) OR descriptions.description:({names}))'
    params = {"query": query, "page[size]": 100, "page[number]": page,
              "resource-type-id": "dataset", "fields[dois]": "doi,titles,types,publicationYear,descriptions"}
    return "https://api.datacite.org/dois?" + urlencode(params)


def inspect(phrases, page=1):
    loc = url(phrases, page)
    req = Request(loc, headers={"User-Agent": "WFLA-public-metadata-review/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=55) as response:
        data = json.load(response)
    total = data["meta"]["total"]
    rows = []
    for item in data["data"]:
        a = item["attributes"]
        rows.append({"id": item["id"], "title": [t["title"] for t in a["titles"]],
                     "description": [t.get("description", "") or "" for t in (a.get("descriptions") or [])],
                     "year": a["publicationYear"], "kind": a["types"]["resourceTypeGeneral"]})
    return dict(when=datetime.now(timezone.utc).isoformat(), source=loc, reported=total, rows=rows)


def gather(folder, keys):
    folder.mkdir(exist_ok=True, parents=True)
    for tag in keys:
        for page in range(1, MAX_PAGES + 1):
            path = folder / f"{tag}-{page}.json"
            if path.exists():
                result = json.loads(path.read_text(encoding="utf8"))
                if result["source"] != url(QUERIES[tag], page):
                    raise ValueError("Use a fresh location for a different search")
            else:
                try:
                    result = inspect(QUERIES[tag], page)
                except (TimeoutError, OSError, ValueError, KeyError) as exc:
                    print(tag, page, type(exc).__name__, str(exc)[:60], flush=True)
                    break
                with path.open("x", encoding="utf8", newline="\n") as out:
                    json.dump(result, out, ensure_ascii=False)
                time.sleep(1.2)
            print(tag, page, result["reported"], len(result["rows"]), flush=True)
            if page * 100 >= result["reported"] or not result["rows"]:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", choices=QUERIES)
    args = parser.parse_args()
    gather(args.out, [args.only] if args.only else list(QUERIES))
