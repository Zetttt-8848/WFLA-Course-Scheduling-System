"""Observed institutional staffing aggregates, independent of simulation inputs."""
from importlib import import_module

from .common import HERE, check, digest, read


def schools():
    return sorted(p.name.removesuffix(".json") for p in HERE.glob("*.edu.json"))


def verifier(key):
    if key not in schools():
        raise ValueError("Unknown institution")
    return import_module("." + key.split(".")[0], __name__)


def inspect(key, *, replay=False):
    module = verifier(key)
    data = read(key + ".json")
    coverage = module.validate(data)
    changed = []
    if replay:
        if not getattr(module, "DIRECT_REPLAY", True):
            return {"school_id": key, "tables": coverage, "replay": False,
                    "manual_recheck": f"python -B -m {module.__name__} <folder>"}
        current = module.collect()
        check(module.validate(current) == coverage, "Coverage changed")
        old = data.get("sources") or {"source": data["source"]}
        new = current.get("sources") or {"source": current["source"]}
        check(set(old) == set(new), "Source set changed")
        for name, prior in old.items():
            latest = new[name]
            check((prior["url"], prior["selected_sha256"]) ==
                  (latest["url"], latest["selected_sha256"]), f"{key} changed source coordinates")
            if prior["observed_sha256"] != latest["observed_sha256"]:
                changed.append(name)
        for obj in (data, current):
            obj.pop("source", None)
            obj.pop("sources", None)
        check(digest(data) == digest(current), "New aggregate differs from the archived evidence")
    return {"school_id": key, "tables": coverage, "replay": replay,
            "changed_raw_same_selected": changed}


def progress_rows():
    for key in schools():
        for stat in inspect(key)["tables"]:
            yield dict(
                school_id=key, term=stat["term"], scenario_id="faculty_detail",
                run_id="institutional-staffing-v1", evidence_type="real_partial",
                status="reference_only", coverage={k: v for k, v in stat.items() if k != "term"},
                blocker="no_verified_undergraduate_teaching_load",
                artifact_path=f"university/census/faculty_detail/{key}.json",
            )
