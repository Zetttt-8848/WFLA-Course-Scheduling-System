"""Michigan SMTD, USC media and USC Price atop the immutable reach11 program ledger."""
from pathlib import Path

from ..reach11 import coverage as baseline
from ..reach3.ledger import Ledger
from ..smtd import records as smtd
from ..usc_media import records as media
from ..usc_price import records as price

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v12"
NEW = (smtd, media, price)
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
