"""Small independent report validators; no implicit inclusion in frozen batches."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..common import check, digest

ROOT = Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def progress(data, stats, scenario, archive, blocker):
    for info in stats:
        yield {
            "school_id": data["school_id"], "term": info["term"], "scenario_id": scenario,
            "run_id": "published-institutional-aggregates-v1",
            "evidence_type": "real_partial", "status": "reference_only",
            "coverage": {k: v for k, v in info.items() if k != "term"},
            "blocker": blocker, "artifact_path": "university/census/faculty_detail/extension/" + archive,
        }


def cli(filename, validate, collect):
    p = argparse.ArgumentParser(description="Verify local institutional aggregates or re-read official files")
    p.add_argument("mode", choices=["check", "replay"])
    args = p.parse_args()
    old = read(filename)
    summary = validate(old)
    different = []
    if args.mode == "replay":
        new = collect()
        check(validate(new) == summary, "Coverage changed")
        check(set(old["sources"]) == set(new["sources"]), "File list changed")
        for name, prior in old["sources"].items():
            latest = new["sources"][name]
            check((prior["url"], prior["selected_sha256"]) == (latest["url"], latest["selected_sha256"]),
                  f"Published selection changed: {name}")
            if prior["observed_sha256"] != latest["observed_sha256"]:
                different.append(name)
        values = [digest({k: v for k, v in obj.items() if k != "sources"}) for obj in (old, new)]
        check(values[0] == values[1], "Unexpected changes in report")
    print(json.dumps({"school_id": old["school_id"], "tables": len(summary), "mode": args.mode,
                      "changed_raw_same_selected": different}, ensure_ascii=True))
