"""With Harvard 2026–27 concentration requirements and Illinois 2026–27 catalog sheets."""
from pathlib import Path

from ..reach6 import coverage as baseline
from ..reach3.ledger import Ledger
from ..harvard import records as harvard
from ..illinois import records as illinois

prior = baseline.prior
SNAPSHOT = Path(__file__).with_name("coverage.json")
METRICS = baseline.METRICS
EVIDENCE, NAMED, SAMPLE, YEAR, FOUR = METRICS
GT, EMORY = baseline.GT, baseline.EMORY
VERSION = "program-reach-41-v7"
NEW = (harvard, illinois)
SOURCES = baseline.SOURCES + NEW


def additions(school, add, observed):
    if school == harvard.SCHOOL:
        observed.update((EVIDENCE, NAMED))
        for p in harvard.programs():
            if p["program_id"]:
                add(NAMED if len(p["labels"]) >= 2 else EVIDENCE, p["program_id"], p["groups"][0]["url"])
        return ["harvard"]
    if school == illinois.SCHOOL:
        observed.update(METRICS)
        for p in illinois.programs():
            for v in p["variants"]:
                add(EVIDENCE, p["program_id"], v["url"])
                if v["named"]:
                    add(NAMED, p["program_id"], v["rules_url"])
        for plan in illinois.load_paths():
            for pid in plan["program_ids"]:
                add(SAMPLE, pid, plan["url"])
                if plan["years_with_codes"]:
                    add(YEAR, pid, plan["url"])
                if {1, 2, 3, 4} <= set(plan["years_with_codes"]):
                    add(FOUR, pid, plan["url"])
        return ["illinois"]
    return []


ledger = Ledger(baseline, NEW, VERSION, SNAPSHOT, additions)
build, verify, provenance = ledger.build, ledger.verify, ledger.provenance
school_rows, query, progress_rows = ledger.school_rows, ledger.query, ledger.progress_rows

if __name__ == "__main__":
    ledger.cli(__doc__)
