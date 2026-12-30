"""Match local documents to exactly the registration numbers used by the earlier placements."""

from collections import defaultdict
from pathlib import Path
import json
import os
import unicodedata

from ....policies import austin_documents as p96, austin_neuro, austin_events
from ..events import release
from ..study import INPUT, source_files
from ..rechecked import load as bridge
from . import MISSING, VERSION, require
from .catalog import INDEX, WEB


def match(pages, key):
    def text(i):
        return " ".join(unicodedata.normalize("NFKC", pages[i-1].get_text()).lower().split())
    checks = {
        "17399111": ((3, "e3 retake"), (3, "completely optional")),
        "17370633": ((2, "no cumulative final exam"), (2, "replacement")),
        "17370481": ((5, "no cumulative final exam"), (9, "replacement exams")),
        "17759353": ((5, "instead of the final exam"), (6, "comprehensive final exam"), (7, "replacement midterms")),
        "17399059": ((2, "december 12"),), "17371830": ((6, "12/11"), (10, "december 11")),
        "17375055": ((4, "dec. 14 tba"),), "17415937": ((3, "final exam"),),
        "17371836": ((2, "final exam tba"),), "17384941": ((3, "fr 11 dec"), (3, "sa 12 dec")),
        "17384465": ((4, "saturday, december 12"),), "17364335": ((3, "exams and a final"),),
        "17371846": ((3, "may be dec 10 or 11"),), "17795206": ((9, "45-minute"), (9, "in-class")),
        "17372020": ((1, "september 29th or 30th"), (11, "december 12th, 11:59pm")),
        "17368180": ((2, "university lecture series"), (7, "revised storymap")),
        "17395102": ((12, "no cumulative final exam"), (12, "after dec. 3")),
    }
    equivalent = {"17399112": "17399111", "17399113": "17399111", "17370634": "17370633",
                  "17807389": "17384941", "17807353": "17371846", "17795212": "17795206",
                  "17795224": "17795206", "17795225": "17795206"}
    require(all(value in text(i) for i, value in checks[equivalent.get(key, key)]), "Recheck PDF " + key)


def build(source, prior):
    import pymupdf
    rows, docs = source_files([os.environ.get("WFLA_AUSTIN_"+k) for k in ("PRINT", "NOTES", "HB")])
    raw = {u["unique"]: u["course"] for u in rows if u["course"] in austin_neuro.COUNTS}
    ids = sorted(raw)
    links = {u["unique"]: u for u in docs if u["unique"] in raw}
    require(p96.audit(docs, prior)["baseline_match"] and len(ids) == 703, "Original inputs changed")
    files = [json.loads(line) for line in Path(prior).read_text("utf8").splitlines()]
    old = {row["url"]: row["sha"] for row in files}
    newer = bridge()["receipts"]
    slots = set()
    for panel in release.load():
        for cell in panel["cells"]:
            for count, j in cell["stages"]["residual"]["witness"]["blocks"]:
                if j is not None and count:
                    slots.update(panel["cert"]["routes"][j]["keys"])
    by_link = defaultdict(list)
    prior_events = {r["unique"] for r in [*austin_events.requirements(), *austin_events.review()]}
    for slot in sorted(slots):
        uid = ids[slot]
        ref = links.get(uid)
        key = MISSING if ref is None else ref["url"].rstrip("/").split("/")[-1]
        require(uid not in prior_events and raw[uid] == INDEX[key][0], "Changed subject or earlier P95 flag")
        if ref is None:
            require(uid == "52660", "Unexpected missing section")
        else:
            require(ref["term"] == "2026-fall" and ref["course"] == raw[uid] and
                    (ref["kind"] == "simple_syllabus") == (key in WEB), "Document mislinked")
        by_link[key].append(slot)
    sources = {}
    require(by_link.keys() == INDEX.keys(), "The review must cover every selected link")
    for key, indices in sorted(by_link.items()):
        kind = "missing" if key == MISSING else "web" if key in WEB else "pdf"
        sha = pages = None
        if kind == "pdf":
            path = Path(source) / (key+".pdf")
            with path.open("rb") as data:
                sha = p96._receipt(data)
            url = links[ids[indices[0]]]["url"]
            expected = old[url] if url in old else newer[key]["sha256"]
            require(sha == expected, "PDF differs from earlier or supplemental receipt")
            with pymupdf.open(path) as pdf:
                pages = len(pdf)
                match(pdf, key)
        sources[key] = dict(source_type=kind, sha256=sha, pages=pages, slots=indices,
                            last_update=WEB[key][0] if key in WEB else None)
    return dict(study=VERSION, term="2026-fall", pass_95=None, projections=INPUT,
                review_dates_utc=["2026-12-29", "2026-12-30"], sources=sources)
