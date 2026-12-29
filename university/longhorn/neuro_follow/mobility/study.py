"""Frozen global mobility measurement. All input trials remain independently replayable."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from time import monotonic

from ....campus.runner import read, save, peak_mib
from .. import study as source
from ..residual import study as baseline
from ..residual.audit import inspect
from ..residual.catalogue import check_source
from ..residual.population import case, decode, encode
from ..residual.release import ARCHIVE as PARENT, load as old
from . import PLAN, ROOT, BASE, digest, require
from .audit import check_cell, counts, validate
from .flow import run as propose


@lru_cache(maxsize=1)
def fingerprint():
    files = ("__init__.py", "__main__.py", "study.py", "flow.py", "audit.py", "release.py")
    return dict(protocol=ROOT, ancestor=PLAN["ancestor"], earlier=baseline.fingerprint(),
                implementation=digest({file: (BASE/file).read_text("utf8") for file in files}))


def reference():
    require(read(PARENT)["sha256"] == PLAN["ancestor"], "Earlier release changed")
    return [(*before, result) for before, result in zip(baseline.reference(), old(), strict=True)]


def prepare(raw, first, previous, parent, fixed):
    record = baseline.rebuild(raw, first, previous, parent)
    if fixed["menu"]:
        check_source(record, parent, fixed["menu"])
    return record


def trial(review, data, parent, fixed, index):
    start = monotonic()
    placements, proof, log = propose(data, fixed["menu"], start+PLAN["cohort_s"])
    solved = monotonic()
    audit, scores = inspect(review, data, placements)
    result = counts(data, parent, placements, scores)
    receipt = dict(analysis=result, audit=audit, edits=encode(data, placements), log=log, proof=proof,
                   q=data.q, headroom=data.additional, upper=proof["selected"]["upper"] if proof else 0,
                   solve_s=solved-start, audit_s=monotonic()-solved, elapsed=monotonic()-start)
    check_cell(data, fixed["menu"], parent, fixed["cells"][index]["trials"]["protected"]["counts"], receipt)
    end = monotonic()
    receipt.update(audit_s=end-solved, elapsed=end-start)
    return receipt


def panel(raw, first, previous, parent, fixed):
    start = monotonic()
    started = datetime.now(timezone.utc).isoformat()
    review = prepare(raw, first, previous, parent, fixed)
    people = [case(parent, previous, i) for i in range(len(previous["cells"]))]
    pre = monotonic()
    cells = [trial(review, data, parent, fixed, i) for i, data in enumerate(people)]
    return dict(key=fixed["key"], started=started, preparation_s=pre-start, cells=cells,
                elapsed=monotonic()-start, peak_mib=peak_mib())


def replay(raw, first, previous, parent, fixed, record):
    audited = prepare(raw, first, previous, parent, fixed)
    for i, receipt in enumerate(record["cells"]):
        data = case(parent, previous, i)
        decoded = decode(data, receipt["edits"])
        checked, loads = inspect(audited, data, decoded)
        require(receipt["audit"] == checked and receipt["analysis"] == counts(data, parent, decoded, loads),
                "Dated placement or earlier individual protections changed")


def run(folder, paths, revision):
    raw = source.source_files(paths)
    host = source.host(revision)
    host.update({k: PLAN[k] for k in ("attempts", "workers", "seed")})
    folder.mkdir(parents=True, exist_ok=True)
    incomplete = []
    for index, controls in enumerate(reference()):
        target = baseline.checkpoint(folder, index)
        marker = target.with_suffix(".started")
        key = controls[-1]["key"]
        phase = dict(host=host, source=fingerprint(), key=key)
        if target.exists():
            result = read(target)
            require(phase == result["phase"] == read(marker) and result["hash"] == digest(result["record"]),
                    "Changed existing panel")
            validate(*controls[1:], result["record"])
            continue
        if marker.exists():
            require(phase == read(marker), "Different interrupted attempt")
            incomplete.append(index)
            print(index, "Kept interrupted measurement", flush=True)
            continue
        save(marker, phase)
        begin = monotonic()
        answer = None
        try:
            answer = panel(raw, *controls)
            validate(*controls[1:], answer)
        except Exception as error:
            save(target.with_suffix(".failed"), dict(phase=phase, error=type(error).__name__, reason=str(error),
                 unverified=answer, elapsed=monotonic()-begin))
            print(index, type(error).__name__, "No verified result", flush=True)
            incomplete.append(index)
            continue
        save(target, dict(phase=phase, record=answer, hash=digest(answer)))
        print(index, key, "seconds", round(answer["elapsed"], 3), "MiB", round(answer["peak_mib"], 2), flush=True)
    require(not incomplete, f"Incomplete panels {incomplete}")


def collect(folder, target):
    host = None
    panels = []
    for index, (_, previous, parent, fixed) in enumerate(reference()):
        src = baseline.checkpoint(folder, index)
        snapshot = read(src.with_suffix(".started"))
        result = read(src)
        if host is None:
            host = snapshot["host"]
        require(snapshot == result["phase"] == dict(host=host, source=fingerprint(), key=fixed["key"])
                and result["hash"] == digest(result["record"]), "Modified checkpoint")
        validate(previous, parent, fixed, result["record"])
        panels.append(result["record"])
    payload = dict(study=PLAN["version"], source=fingerprint(), host=host, evidence_type="public_simulation",
                   pass_95=None, panels=panels)
    save(target, dict(payload=payload, sha256=digest(payload)))
