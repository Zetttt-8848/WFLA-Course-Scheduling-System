"""Cumulative directory evidence for 41 universities with Michigan Engineering and Tufts."""
from pathlib import Path

from ..reach4 import coverage as baseline
from ..reach3.ledger import Ledger
from ..annarbor import records as annarbor
from ..tufts import records as tufts

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v5"
NEW = (annarbor, tufts)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    for module in NEW:
        if school != module.SCHOOL:
            continue
        observed.update(METRICS)
        for p in module.programs():
            for v in p["variants"]:
                named = tufts.listed(v) if module is tufts else len(v["labels"]) >= 2
                add(NAMED if named else EVIDENCE, p["program_id"], v["url"])
        for p in module.load_paths():
            pid, url = p["program_id"], p["url"]
            add(SAMPLE, pid, url)
            # Michigan sheets are terms 1..8, with no direct year/season statement.
            years = tufts.years(p) if module is tufts else set()
            if years:
                add(YEAR, pid, url)
            if years >= {1, 2, 3, 4}:
                add(FOUR, pid, url)
        return [module.__package__.rsplit(".", 1)[1]]
    return []


class CurrentLedger(Ledger):
    def build(self):
        result = super().build()
        # The previous Tufts evidence was an engineering form index. Only unlinked
        # legacy IDs still count as relying exclusively on that source.
        prior_index = {r["program_id"] for r in baseline.query(tufts.SCHOOL) if r["sources"]}
        current = {p["program_id"] for p in tufts.programs()}
        result["directory"]["mixing_caveats"]["tufts_index_only"] = len(prior_index - current)
        return result


ledger = CurrentLedger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
