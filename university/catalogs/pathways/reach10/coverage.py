"""USC business, dramatic arts and music on top of the 41-school reach9 ledger."""
from pathlib import Path

from ..reach9 import coverage as baseline
from ..reach3.ledger import Ledger
from ..marshall import records as marshall
from ..drama import records as drama
from ..thornton import records as thornton

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v10"
NEW = (marshall, drama, thornton)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    layers = []
    for source in NEW:
        if school != source.SCHOOL:
            continue
        observed.update(METRICS)
        for metric, pid, url in source.support():
            add(metric, pid, url)
        layers.append(source.__package__.split(".")[-1])
    return layers


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
