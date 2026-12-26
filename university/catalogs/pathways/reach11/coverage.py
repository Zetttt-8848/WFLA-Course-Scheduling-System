"""UVA program guidance and degree templates on top of the 41-school reach10 ledger."""
from pathlib import Path

from ..reach10 import coverage as baseline
from ..reach3.ledger import Ledger
from ..uva_education import records as education
from ..uva_engineering import records as engineering
from ..uva_chemical import records as chemical
from ..uva_architecture import records as architecture
from ..uva_math import records as mathematics

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v11"
NEW = (education, engineering, chemical, architecture, mathematics)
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
