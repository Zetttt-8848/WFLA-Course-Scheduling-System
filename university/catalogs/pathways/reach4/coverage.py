"""Cumulative views of 41 undergraduate program directories, including Duke and Virginia."""
from pathlib import Path

from ..reach3 import coverage as baseline
from ..reach3.ledger import Ledger
from ..duke import records as duke
from ..virginia import records as virginia

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v4"
NEW = (duke, virginia)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    for module in NEW:
        if school != module.SCHOOL:
            continue
        observed.update(METRICS)
        for p in module.programs():
            for v in p["variants"]:
                add(NAMED if module.listed(v) else EVIDENCE, p["program_id"], v["url"])
        for p in module.load_paths():
            # No borrowing codes from another chart, another degree, a partner ID or a term with unknown year.
            years = module.years(p)
            pid, url = p["program_id"], p["url"]
            add(SAMPLE, pid, url)
            if years:
                add(YEAR, pid, url)
            if years >= {1, 2, 3, 4}:
                add(FOUR, pid, url)
        return [module.__package__.rsplit(".", 1)[1]]
    return []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
