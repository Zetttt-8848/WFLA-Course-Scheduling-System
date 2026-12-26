"""Program evidence with Penn, Cornell and Michigan LSA, retaining the original primary directory."""
from pathlib import Path

from ..reach7 import coverage as baseline
from ..reach3.ledger import Ledger
from ..penn import records as penn
from ..cornell import records as cornell
from ..lsa import records as lsa

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v8"
NEW = (penn, cornell, lsa)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    for source in NEW:
        if school != source.SCHOOL:
            continue
        observed.update((EVIDENCE, NAMED) if source is lsa else METRICS)
        for metric, pid, url in source.support():
            add(metric, pid, url)
        return [source.__package__.split(".")[-1]]
    return []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
