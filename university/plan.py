"""Read a single campus's alternative section bundles from a JSON document."""
import argparse
import json
from pathlib import Path
if __package__:
    from .timetable import Meeting, Bundle, choose
else:
    from timetable import Meeting, Bundle, choose


def plan(doc):
    def text(x):
        if not isinstance(x, str) or not x.strip():
            raise ValueError("Nonempty text required for campus, term, course and bundle IDs")
        return x.strip()

    def array(x):
        if not isinstance(x, list):
            raise ValueError("Expected an array of records")
        return x

    def meeting(m):
        return Meeting.read({**{k:doc[k] for k in ("first","last") if k in doc}, **m})

    common = dict(campus=text(doc["campus"]), term=text(doc["term"]), scope="time_only")
    blocked = tuple(meeting(x) for x in array(doc.get("blocked", [])))
    gap = doc.get("gap_minutes", 0)
    if type(gap) is not int or gap < 0:
        raise ValueError("Expected nonnegative integer gap_minutes")
    requests = {}
    for x in array(doc["requests"]):
        key = text(x["course"])
        if key in requests:
            raise ValueError("Duplicate demand for " + key)
        requests[key] = [
            Bundle(text(b["ref"]), tuple(meeting(m) for m in array(b["meetings"])))
            for b in array(x["options"])
        ]
    result = choose(requests, blocked, gap)
    if result is not None:
        return dict(**common, status="fits", selected=result)
    # Irreducible conflict for these options, not necessarily smallest cardinality.
    core = requests.copy()
    for course in requests:
        rest = {k:v for k,v in core.items() if k != course}
        if rest and choose(rest, blocked, gap) is None:
            core = rest
    return dict(**common, status="conflict", conflict_group=list(core))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        answer = plan(json.loads(args.file.read_text(encoding="utf-8-sig")))
    except (TypeError, AttributeError, ValueError, KeyError, OSError) as exc:
        parser.error(f"Review input: {exc}")
    print(json.dumps(answer, ensure_ascii=False, indent=2))
