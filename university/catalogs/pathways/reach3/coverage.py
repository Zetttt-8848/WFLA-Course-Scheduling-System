"""Read-only cumulative update to program reach, including three university supplements."""
from pathlib import Path

from ..expanded import coverage as baseline
from ..tassels import records as tassels
from ..vanderbilt import records as vand
from ..viterbi26 import records as viterbi26
from .ledger import Ledger

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v3"
NEW = (tassels, viterbi26, vand)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    def sample(p, link="url", course="labels"):
        pid, src = p["program_id"], p[link]
        observed.update([SAMPLE, YEAR, FOUR])
        add(SAMPLE, pid, src)
        # Never pool different example tables or count slots without year/term.
        years = {t["year"] for t in p["terms"] if any(i.get(course) for i in t["items"])}
        if years:
            add(YEAR, pid, src)
        if years >= {1, 2, 3, 4}:
            add(FOUR, pid, src)

    if school == tassels.SCHOOL:
        for p in tassels.load_paths():
            sample(p)
        return ["tassels"]
    if school == viterbi26.SCHOOL:
        for p in viterbi26.load_paths():
            sample(p, link="source", course="codes")
        return ["viterbi26"]
    if school == vand.SCHOOL:
        for p in vand.programs():
            add(NAMED if vand.listed(p) else EVIDENCE, p["program_id"], p["url"])
        for p in vand.load_paths():
            sample(p)
        return ["vanderbilt"]
    return []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
