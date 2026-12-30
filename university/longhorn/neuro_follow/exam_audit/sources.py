"""Local-only replay of the course crosswalk and checks of the seven original PDF copies."""

from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import unicodedata

from ....policies import austin_neuro
from ..study import INPUT, source_files
from . import PAGES, completed, doc, p92, p99, policies, require

FIELD = ("days", "start", "end")


def paper(path, key):
    # Only the optional local source replay needs PyMuPDF.
    import pymupdf
    body = (Path(path) / (key + ".pdf")).read_bytes()
    require(body.startswith(b"%PDF-"), "A PDF response is required")
    with pymupdf.open(stream=body, filetype="pdf") as pdf:
        def page(number):
            raw = unicodedata.normalize("NFKC", pdf[number-1].get_text())
            return " ".join(raw.replace("–", "-").lower().split())
        if key.startswith("174"):
            require("friday, december 12, 3:30 pm - 5:30 pm" in page(4)
                    and "fall 2025" in page(6) and "fall 2026" in page(6),
                    "Review conflicting year and day")
        elif key == "17365981":
            require("final (exam 6)" in page(2) and "tentative dates" in page(2)
                    and "exam 6 (dec 10)" in page(2) and "dec 10" in page(3), "Review tentative date")
        elif key == "17363246":
            require("monday, december 14th at 8 am" in page(3)
                    and "monday, december 14th, 8am" in page(7), "Review stated start")
        else:
            require(all("uniform final exam" in page(j) and "dec 10" in page(j) and "tba" in page(j)
                        for j in (9, 10)) and "2 hours" in page(9), "Review uniform exam clock")
        return dict(pages=len(pdf), checked_pages=list(PAGES[key]), sha256=sha256(body).hexdigest())


def build(folder):
    paths = [os.environ.get("WFLA_AUSTIN_" + label) for label in ("PRINT", "NOTES", "HB")]
    rows, docs = source_files(paths)
    numbered = [r for r in rows if r["course"] in austin_neuro.COUNTS]
    by_id = {r["unique"]: r for r in numbered}
    ids = sorted(by_id)
    related = [r for r in docs if r["unique"] in by_id]
    links = {r["unique"]: r for r in related}
    require(len(ids) == len(numbered) == 703 and len(links) == len(related),
            "Unexpected key domain or duplicate")
    require(len(list(p92.compare(rows, docs))) == 48 and p99.verify(rows, docs),
            "Known reference clocks changed")
    papers = {}
    for key, f in policies().items():
        meetings = set()
        for number in f["numbers"]:
            section, link = by_id[number], links[number]
            require(section["course"] == f["course"] == link["course"] and link["term"] == "2026-fall"
                    and link["url"] == f["source"], "Section or term mismatch")
            meetings.add(tuple(section["meetings"][0][k] for k in FIELD))
        require(len(meetings) == 1, "Multiple lecture clocks for one record")
        papers[key] = dict(**paper(folder, key), indices=[ids.index(u) for u in f["numbers"]],
                           first_meeting=list(next(iter(meetings))))
    clocks = {doc(f): [ids.index(u) for u in f["numbers"]] for _, f in completed()}
    return dict(term="2026-fall", checked_utc="2026-12-29", registration_domain=len(ids), projections=INPUT,
                papers=papers, known=clocks, registrar_assignment=None, pass_95=None)
