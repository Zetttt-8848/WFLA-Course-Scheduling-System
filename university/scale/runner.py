"""Seal before solving. Rebuild each full anonymous assignment ledger on verification."""
from __future__ import annotations

from base64 import b64decode, b64encode
from collections import Counter
from datetime import datetime, timezone
import gzip
from importlib.metadata import version
import io
import json
import os
from pathlib import Path
import platform
from time import monotonic

from ..campus.protocol import digest
from ..campus.runner import peak_mib
from .audit import audit, limits
from .model import HERE, SPEC, SCENARIOS, build, manifest, read, schools, source
from .solver import solve


def _unique(items):
    out = dict(items)
    if len(out) != len(items):
        raise ValueError("Duplicate object key")
    return out


def _load(path):
    return json.loads(path.read_text("utf8"), object_pairs_hook=_unique)


def _pack(obj):
    return gzip.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False,
                                    allow_nan=False).encode("utf8"), compresslevel=6, mtime=0)


def _unpack(data):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
        raw = f.read(16_000_001)
    if len(raw) > 16_000_000:
        raise ValueError("Unexpected archive size")
    return json.loads(raw, object_pairs_hook=_unique)


def write(path, body):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(body, bytes):
        with path.open("xb") as f:
            f.write(body)
    else:
        with path.open("x", encoding="utf8", newline="\n") as f:
            json.dump(body, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")


def code_hash():
    paths = [HERE / (stem + ".py") for stem in ("model", "solver", "audit", "runner")]
    paths.append(HERE.parent / "policies" / "__init__.py")
    return digest({p.relative_to(HERE.parent).as_posix(): p.read_text("utf8") for p in paths})


def _entry(src):
    return dict(source_hash=digest(src), split=src["split"], N=src["N"],
                labels=len(src["labels"]), legacy_paths=len(src["legacy_paths_only"]),
                unitid=src["ipeds"]["unitid"], end_assumed=src["end_assumed"])


def registration():
    """Source-level seal only. No enrollment generation or search on held-out schools."""
    return dict(study=SPEC["id"], design_hash=digest(SPEC), code_hash=code_hash(),
                sources={key: _entry(source(key)) for key in schools()})


def checked(key, scenario):
    registry = read("registry.json")
    if registry["design_hash"] != digest(SPEC) or registry["code_hash"] != code_hash():
        raise ValueError("Specification or implementation differs from registration")
    if key not in registry["sources"] or registry["sources"][key] != _entry(source(key)):
        raise ValueError("Source differs from registration")
    return build(key, scenario)


def _report(doc, result, log, perf):
    n = len(doc["students"])
    valid = result["valid"]
    k = result["K"]
    bound = limits(doc)
    cap = SPEC["limits"]
    on_time = 0 < perf["total_s"] <= cap["total_seconds"]
    memory = perf["peak_mib"]
    resources_ok = memory is not None and 0 < memory <= cap["memory_mib"]
    if valid:
        if k != log["K"] or result["preferred"] != log["preferred"]:
            raise ValueError("Independent counts disagree with the solver")
        cost = ((n + 1) * k + result["preferred"]) * (4 * n + 1) - result["sections"]
        if log["objective"] != cost or log["status"] not in ("OPTIMAL", "FEASIBLE"):
            raise ValueError("Independent objective disagrees with the solver")
        threshold = bool(on_time and resources_ok and 100 * k >= 95 * n)
        status = ("budget_exceeded" if not (on_time and resources_ok) else
                  "synthetic_threshold" if threshold else "below_threshold")
    else:
        threshold = None
        status = "invalid" if result["hard_violations"] else "no_witness"
    m = doc["margins"]
    coverage = dict(split=doc["source"]["split"], modeled_labels=m["directory_labels"],
                    assigned_demand_labels=m["labels_in_requests"], synthetic_memberships=m["memberships"],
                    double_major=m["double_major"], strata=m["strata"],
                    actual_demands=None, actual_program_coverage=None, actual_staffing=None)
    fields = ("sections", "teachers", "rooms", "shared_teachers", "shared_rooms",
              "groups_below", "worst", "counts", "student_load_p95", "instructor_load_p95",
              "preferred", "alternatives")
    return dict(school_id=doc["school_id"], term=doc["term"], scenario_id=doc["scenario_id"],
                evidence_type="synthetic", N=n, K=k, threshold_met=threshold, pass_95=None,
                status=status, hard_violations=result["hard_violations"], coverage=coverage,
                solver_status=log["status"], bounds=bound, runtime_s=perf["total_s"],
                within_memory=resources_ok, within_time=on_time,
                **{k: result.get(k) for k in fields})


def _ledger(doc, result):
    return {"margins": doc["margins"], "audit": result}


def run(key, scenario, dest, *, revision=None):
    """Write to an unused directory. Record unsuccessful and inconclusive units too."""
    dest = Path(dest)
    started = datetime.now(timezone.utc).isoformat()
    t0 = monotonic()
    doc = checked(key, scenario)
    frozen = manifest(doc)
    dest.mkdir(parents=True, exist_ok=False)
    write(dest / "manifest.json", frozen)
    t1 = monotonic()
    plan, log = solve(doc, frozen)
    t2 = monotonic()
    result = audit(doc, plan)
    t3 = monotonic()
    perf = dict(prepare_s=t1 - t0, solve_decode_s=t2 - t1, audit_s=t3 - t2,
                total_s=t3 - t0, peak_mib=peak_mib())
    report = _report(doc, result, log, perf)
    ledger = _ledger(doc, result)
    record = dict(summary=report, solver=log, timing=perf, started_utc=started,
                  environment=dict(python=platform.python_version(), system=platform.system(),
                                   arch=platform.machine(), logical_cpus=os.cpu_count(),
                                   ortools=version("ortools"), code_hash=code_hash(), revision=revision),
                  witness_hash=digest(plan), review_hash=digest(ledger), manifest_hash=digest(frozen))
    write(dest / "witness.json.gz", _pack(plan))
    write(dest / "review.json.gz", _pack(ledger))
    write(dest / "run.json", record)
    return report


def _extract(path):
    if path.is_file():
        bundle = _load(path)
        if bundle["format"] != "scale-compact-v1" or len(bundle["witness"]) > 2_000_000:
            raise ValueError("Unsupported compact archive")
        raw = b64decode(bundle["witness"], validate=True)
        return bundle["manifest"], bundle["run"], raw
    return _load(path / "manifest.json"), _load(path / "run.json"), (path / "witness.json.gz").read_bytes()


def replay(path, *, details=False):
    """Audit raw assignments against regenerated inputs. Re-solving is unnecessary."""
    path = Path(path)
    frozen, record, raw = _extract(path)
    doc = checked(frozen["school_id"], frozen["scenario_id"])
    if (manifest(doc) != frozen or digest(frozen) != record["manifest_hash"]
            or record["environment"]["code_hash"] != code_hash()):
        raise ValueError("Registration mismatch")
    plan = _unpack(raw)
    if digest(plan) != record["witness_hash"]:
        raise ValueError("Assignment digest mismatch")
    result = audit(doc, plan)
    ledger = _ledger(doc, result)
    report = _report(doc, result, record["solver"], record["timing"])
    if digest(ledger) != record["review_hash"] or digest(report) != digest(record["summary"]):
        raise ValueError("Decoded ledger or summary mismatch")
    if path.is_dir() and digest(_unpack((path / "review.json.gz").read_bytes())) != digest(ledger):
        raise ValueError("Stored review differs from independent verification")
    if details:
        return {"summary": report, "ledger": ledger, "input": doc, "witness": plan}
    return report


def unit_path(root, key, scenario):
    path = Path(root) / key / scenario
    return path.with_suffix(".json") if path.with_suffix(".json").is_file() else path


def publish(path, dest):
    """One compact UTF-8 certificate per scenario. Omit redundant simulated roster and review."""
    path = Path(path)
    report = replay(path)
    f, record, data = _extract(path)
    bundle = {"format": "scale-compact-v1", "manifest": f, "run": record,
              "witness": b64encode(data).decode("ascii")}
    write(dest, bundle)
    return report


def items(split=None):
    for key in schools(split):
        for scenario in SCENARIOS:
            yield key, scenario


def batch(root, *, op, split=None, revision=None, dest=None, resume=False):
    if op not in ("batch", "verify-all", "publish"):
        raise ValueError("Unexpected operation")
    for key, scenario in items(split):
        unit = unit_path(root, key, scenario)
        if op == "batch" and not (resume and unit.exists()):
            report = run(key, scenario, unit, revision=revision)
        elif op == "publish":
            target = Path(dest) / key / (scenario + ".json")
            report = publish(unit, target)
        else:
            report = replay(unit)
        if (report["school_id"], report["scenario_id"]) != (key, scenario):
            raise ValueError("Archive in wrong school or scenario folder")
        yield report


def progress_rows(folder=None, *, split=None, verify=False):
    """Read compact summaries for dashboards. Run verify-all separately before publication."""
    folder = Path(folder) if folder is not None else HERE / "evidence"
    for key, scenario in items(split):
        path = unit_path(folder, key, scenario)
        if not path.is_file() and not (path / "run.json").exists():
            continue
        f, record, _ = _extract(path)
        result = replay(path) if verify else record["summary"]
        if (f["school_id"], f["scenario_id"], result["school_id"], result["scenario_id"]) != (
                key, scenario, key, scenario) or result["pass_95"] is not None:
            raise ValueError("Summary identity mismatch")
        artifact = path if path.is_file() else path / "run.json"
        artifact = artifact.resolve()
        base = HERE.parent.parent
        relative = artifact.relative_to(base).as_posix() if artifact.is_relative_to(base) else artifact.name
        fields = ("N", "K", "hard_violations", "runtime_s", "student_load_p95", "instructor_load_p95", "status")
        yield dict(school_id=key, term=SPEC["term"], scenario_id="scale_" + scenario,
                   run_id=SPEC["id"], evidence_type="synthetic", pass_95=None,
                   coverage=dict(**result["coverage"], groups_below=result["groups_below"],
                                 lab_bounds=result["bounds"], threshold_met=result["threshold_met"]),
                   blocker="synthetic_roster_only", artifact_path=relative,
                   **{k: result[k] for k in fields})
