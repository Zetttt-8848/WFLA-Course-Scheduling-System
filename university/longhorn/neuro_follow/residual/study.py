"""Execute one bounded extension after independently reading the frozen v1c cohort."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from time import monotonic

from ....campus.runner import read, peak_mib, save
from .. import study as history
from ..events import study as recovery
from ..events.release import ARCHIVE as PARENT, load as recovered
from ..events.rules import assess
from . import BASE, ROOT, PLAN, TIERS, digest, require
from .audit import check_entry, counts, inspect, validate
from .catalogue import check_source, compile_menu
from .matching import solve
from .population import case, encode, decode


@lru_cache(maxsize=1)
def fingerprint():
    parts = ("__init__.py", "__main__.py", "catalogue.py", "audit.py", "matching.py", "population.py",
             "study.py", "release.py")
    return dict(protocol=ROOT, parent=PLAN["parent"], earlier=recovery.fingerprint(),
                implementation=digest({k: (BASE / k).read_text("utf8") for k in parts}))


def reference():
    require(read(PARENT)["sha256"] == PLAN["parent"], "Parent service archive changed")
    return [(old, pre, now) for (old, pre), now in zip(recovery.reference(), recovered(), strict=True)]


def rebuild(raw, original, previous, parent):
    review = recovery.fresh(raw, original, previous)
    require(review.floor == 270 and len(review.groups) == 3, "Primary clock or principal groups changed")
    for i, row in enumerate(parent["cert"]["routes"]):
        path = tuple(review.names[k] for k in row["keys"])
        require(review.add(path) == i, "Broken assignment correspondence")
    require(review.cert() == parent["cert"], "Prior identifiers or teaching evidence changed")
    for cell in parent["cells"]:
        frozen = cell["stages"]["residual"]["witness"]
        placements = review.decode(frozen["blocks"])
        require(assess(review, cell["N"], cell["q"], placements) == frozen, "Prior dated witness changed")
    return review


def attempt(review, parent, menu, data):
    start = monotonic()
    deadline = start + PLAN["cohort_s"]
    fallback = data.route
    trials = {}
    for tier in TIERS:
        when = monotonic()
        placed, proof, log = solve(data, menu, tier, fallback, deadline)
        solved = monotonic()
        edits = encode(data, placed)
        result, loads = inspect(review, data, placed)
        assessed = counts(parent, data, tier, placed, loads)
        upper = proof["upper"] if proof else 0
        trials[tier] = dict(edits=edits, proof=proof, upper=upper, audit=result, counts=assessed,
                            log=log, solve_s=solved-when, audit_s=monotonic()-solved)
        fallback = placed
    record = dict(N=data.n, q=data.q, headroom=data.additional, trials=trials, elapsed=monotonic()-start)
    check_entry(parent, data, record, menu)
    record["elapsed"] = monotonic()-start
    return record


def panel(raw, original, previous, parent):
    start = monotonic()
    started = datetime.now(timezone.utc).isoformat()
    review = rebuild(raw, original, previous, parent)
    roster = [case(parent, previous, i) for i in range(len(previous["cells"]))]
    menu = None
    if any(c.additional for c in roster):
        menu = compile_menu(review, start+PLAN["preparation_s"])
        check_source(review, parent, menu)
    preparation = monotonic()-start
    cells = [attempt(review, parent, menu, data) for data in roster]
    return dict(key=parent["key"], cells=cells, menu=menu, started=started,
                preparation_s=preparation, elapsed=monotonic()-start, peak_mib=peak_mib())


def replay(raw, original, previous, parent, serialized):
    """No new optimization or branch generation. Read every stored placement as a claim."""
    review = rebuild(raw, original, previous, parent)
    if serialized["menu"] is not None:
        check_source(review, parent, serialized["menu"])
    for i, group in enumerate(serialized["cells"]):
        data = case(parent, previous, i)
        for tier, trial in group["trials"].items():
            actual = decode(data, trial["edits"])
            result, loads = inspect(review, data, actual)
            require(result == trial["audit"] and trial["counts"] == counts(parent, data, tier, actual, loads),
                    "New physical or personal audit disagreement")


def checkpoint(folder, index):
    return folder / f"panel-{index:02d}.json"


def run(folder, paths, revision):
    raw = history.source_files(paths)
    folder.mkdir(parents=True, exist_ok=True)
    host = history.host(revision)
    host.update({key: PLAN[key] for key in ("workers", "attempts", "seed")})
    missing = []
    for index, (original, previous, parent) in enumerate(reference()):
        dest = checkpoint(folder, index)
        origin = dict(host=host, source=fingerprint(), key=parent["key"])
        marker = dest.with_suffix(".started")
        if dest.exists():
            completed = read(dest)
            require(origin == completed["origin"] == read(marker)
                    and completed["hash"] == digest(completed["panel"]), "Changed trial")
            validate(parent, previous, completed["panel"])
            continue
        if marker.exists():
            require(read(marker) == origin, "Mismatched interrupted panel")
            missing.append(index)
            print(index, "Interrupted attempt retained", flush=True)
            continue
        save(marker, origin)
        begin = monotonic()
        value = None
        try:
            value = panel(raw, original, previous, parent)
            validate(parent, previous, value)
        except Exception as error:
            save(dest.with_suffix(".failed"), dict(origin=origin, kind=type(error).__name__, reason=str(error),
                 elapsed=monotonic()-begin, unverified=value))
            missing.append(index)
            print(index, "Unverified", type(error).__name__, flush=True)
            continue
        save(dest, dict(origin=origin, panel=value, hash=digest(value)))
        print(index, value["key"], "seconds", round(value["elapsed"], 3), "MiB", round(value["peak_mib"], 1),
              flush=True)
    require(not missing, f"Missing verified panels {missing}")


def collect(folder, dest):
    host = None
    panels = []
    for index, (_, previous, parent) in enumerate(reference()):
        name = checkpoint(folder, index)
        record = read(name)
        marker = read(name.with_suffix(".started"))
        if host is None:
            host = marker["host"]
        require(record["origin"] == marker == dict(host=host, source=fingerprint(), key=parent["key"])
                and record["hash"] == digest(record["panel"]), "Trial identity changed")
        validate(parent, previous, record["panel"])
        panels.append(record["panel"])
    data = dict(study=PLAN["version"], source=fingerprint(), host=host, panels=panels,
                evidence_type="public_simulation", pass_95=None)
    save(dest, dict(payload=data, sha256=digest(data)))
