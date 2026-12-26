"""Cumulative coverage of 41 undergraduate directories with Dornsife sample plans."""

from pathlib import Path

from ..reach5 import coverage as baseline
from ..reach3.ledger import Ledger
from ..dornsife import records as dornsife

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v6"
NEW = (dornsife,)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    if school != dornsife.SCHOOL:
        return []
    # Dornsife is an advising chart series. As with Viterbi, legible labels
    # inside examples do not by themselves constitute a separate degree list.
    observed.update((EVIDENCE, SAMPLE, YEAR, FOUR))
    for p in dornsife.load_paths():
        pid, url = p["program_id"], p["url"]
        add(SAMPLE, pid, url)
        years = dornsife.years(p)
        if years:
            add(YEAR, pid, url)
        if years == {1, 2, 3, 4}:
            add(FOUR, pid, url)
    return ["dornsife"]


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
