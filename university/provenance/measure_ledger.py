"""Link retained published sources to a review date or their actual observation window."""
from collections import defaultdict
import json

from .measurements import DATA, audit


def progress_rows():
    data = json.loads(DATA.read_text("utf8"))
    audit(data)
    grouped = defaultdict(list)
    owner = {}
    for item in data["cards"]:
        grouped[item["school_id"]].append(item)
        owner[item["url"]] = item["school_id"]
    def reading(school_id, term, scenario, coverage):
        return dict(school_id=school_id, term=term, scenario_id=scenario,
                    coverage=coverage, run_id=data["schema"], status=data["status"],
                    evidence_type=data["evidence_type"], pass_95=None,
                    N=None, K=None, hard_violations=None, blocker="registration_not_complete_request_record",
                    artifact_path="university/provenance/MEASUREMENTS.md")
    for key, cards in sorted(grouped.items()):
        yield reading(key, "review-"+data["checked"], "request_definition",
                      dict(reviewed=len(cards), units=sorted({sample["unit"] for sample in cards}),
                           access=sorted({sample["access"] for sample in cards})))
    for name, entry in sorted(data["historical"].items()):
        yield reading(owner[entry["url"]], entry["period"], "source_"+name, entry)
