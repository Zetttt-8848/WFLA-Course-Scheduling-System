"""One protected interruption study. Raw projections remain local to authorized operators."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
import gc
from pathlib import Path
from time import monotonic

from ....campus.runner import peak_mib, read, save
from ....policies import austin_events
from .. import original, study, release as prior
from ..evidence import Review
from . import BASE, PLAN, ROOT, STAGES, digest, require
from .menu import Menu, intake, expand
from .oracle import verify_support
from .review import bound_table, certificate, compare_stage, ticket_population, validate
from .rules import assess, gate, listed, origin
from .tickets import exposure, trial


@lru_cache(maxsize=1)
def fingerprint():
    files = ("__init__.py", "__main__.py", "menu.py", "oracle.py", "review.py", "rules.py",
             "study.py", "tickets.py", "release.py")
    return dict(protocol=ROOT, ancestor=study.inputs(), v1b=PLAN["prior"],
                implementation=digest({p: (BASE / p).read_text("utf8") for p in files}))


def reference():
    require(read(prior.ARCHIVE)["sha256"] == PLAN["prior"], "Incumbent archive changed")
    return list(zip(original(), prior.load(), strict=True))


def summarize(menu, review):
    support = []
    for key, block in sorted(menu.targets.items()):
        support.append(dict(pair=list(key), relaxed=menu.relaxed[key], restricted=menu.filtered[key],
                            flags=list(block.flags), event=exposure(review.audit, block.old_path)))
    return dict(relaxed_hash=menu.wide_hash, restricted_hash=menu.filtered_hash, support=support,
                listed=listed(review),
                relaxed_profiles=menu.wide_sizes, restricted_profiles=menu.live_sizes)


def cohort(menu, review, previous, profile, i):
    begin = monotonic()
    end = begin + PLAN["cohort_s"]
    applicants, n, q = certificate(previous, profile, i)
    blocks = intake(review, previous, i)
    ceilings = bound_table(applicants, len(review.groups), q)
    clock = monotonic()
    diagnostic = trial(ticket_population(applicants))
    ticket_s = monotonic() - clock
    stages = {}
    best = None
    for phase in STAGES:
        t = monotonic()
        if phase == "freeze":
            best = menu.keep(blocks)
            log = dict(orders=0, expired=False)
        elif phase in ("ugs", "reselect"):
            best, log = menu.improve(blocks, best, phase == "ugs", end)
        elif phase == "residual":
            tail, log = menu.original_waiters(blocks, best, n, q, end)
        else:
            raise ValueError("Unregistered variant")
        schedule = expand(blocks, best, n)
        if phase == "residual" and tail:
            schedule[-len(tail):] = tail
        issued = monotonic()
        checked = assess(review, n, q, schedule)
        outcome = compare_stage(dict(routes=review.details), applicants, checked)
        stages[phase] = dict(solve_s=issued-t, audit_s=monotonic()-issued, log=log, witness=checked, result=outcome)
    return dict(N=n, q=q, stages=stages, ticket=diagnostic, ticket_s=ticket_s,
                ceilings=ceilings, elapsed=monotonic()-begin)


def fresh(raw, parent, old):
    austin_events.verify(*raw)
    review = Review(raw, parent)
    origin(review, old)
    return review


def panel(raw, parent, old):
    begin = monotonic()
    started = datetime.now(timezone.utc).isoformat()
    review = fresh(raw, parent, old)
    menu = Menu(review, old, begin + PLAN["preparation_s"])
    profile = summarize(menu, review)
    ready = monotonic()
    records = [cohort(menu, review, old, profile, i) for i in range(len(old["cells"]))]
    cert = review.cert()
    pending = [gate(review.audit, path) for path in review.routes]
    del menu
    gc.collect()
    proof = monotonic()
    verify_support(review, old, profile)
    verified = monotonic()
    return dict(key=parent["key"], started=started, preparation_s=ready-begin, oracle_s=verified-proof,
                peak_mib=peak_mib(), elapsed=monotonic()-begin, cert=cert, pending=pending,
                evidence=profile, cells=records)


def replay(raw, parent, old, payload):
    """Second process, no search engine. Use just the local projections and serialized results."""
    review = fresh(raw, parent, old)
    require(payload["evidence"]["listed"] == listed(review), "Source screen changed")
    verify_support(review, old, payload["evidence"])
    reference_rows = payload["cert"]["routes"]
    for cell in payload["cells"]:
        for mode in STAGES:
            measured = cell["stages"][mode]["witness"]
            plans = []
            for amount, route in measured["blocks"]:
                row = () if route is None else tuple(review.names[k] for k in reference_rows[route]["keys"])
                plans.extend([row]*amount)
            actual = assess(review, cell["N"], cell["q"], plans)
            require(digest(actual) == digest(measured), "Dated recovery replay differs")
    require(review.cert() == payload["cert"] and payload["pending"] == [gate(review.audit, r) for r in review.routes],
            "Different course identifiers or eligibility flags")


def file(folder, i):
    return folder / f"panel-{i:02d}.json"


def run(folder, paths, revision):
    raw = study.source_files(paths)
    folder.mkdir(parents=True, exist_ok=True)
    host = study.host(revision)
    host.update({k: PLAN[k] for k in ("attempts", "seed", "workers")})
    failed = []
    for i, (parent, old) in enumerate(reference()):
        out = file(folder, i)
        marker = out.with_suffix(".started")
        ticket = dict(host=host, inputs=fingerprint(), key=parent["key"])
        if out.exists():
            data = read(out)
            require(read(marker) == data["origin"] == ticket and digest(data["panel"]) == data["hash"],
                    "Checkpoint changed")
            validate(parent, old, data["panel"])
            continue
        if marker.exists():
            require(read(marker) == ticket, "Foreign interrupted attempt")
            failed.append(i)
            print(i, "Interrupted trial preserved without a restart", flush=True)
            continue
        save(marker, ticket)
        before = monotonic()
        value = None
        try:
            value = panel(raw, parent, old)
            validate(parent, old, value)
        except Exception as exc:
            # Leave diagnostic details only in the local folder. Advance once to later panels.
            save(out.with_suffix(".failed"), dict(origin=ticket, error=type(exc).__name__,
                 reason=str(exc), elapsed=monotonic()-before, unverified=value))
            failed.append(i)
            print(i, "No verified result", type(exc).__name__, flush=True)
            continue
        save(out, dict(origin=ticket, panel=value, hash=digest(value)))
        print(i, value["key"], "prep", round(value["preparation_s"], 3),
              "verify", round(value["oracle_s"], 3), "MiB", round(value["peak_mib"], 2), flush=True)
    require(not failed, f"Preserved unverified panels {failed}")


def collect(folder, target):
    host = None
    panels = []
    for i, (parent, old) in enumerate(reference()):
        out = file(folder, i)
        data = read(out)
        marker = read(out.with_suffix(".started"))
        if host is None:
            host = marker["host"]
        require(marker == data["origin"] == dict(host=host, inputs=fingerprint(), key=parent["key"])
                and data["hash"] == digest(data["panel"]), "Changed checkpoint")
        validate(parent, old, data["panel"])
        panels.append(data["panel"])
    pack = dict(study=PLAN["version"], evidence_type="public_simulation", pass_95=None,
                source=fingerprint(), host=host, panels=panels)
    save(target, dict(payload=pack, sha256=digest(pack)))
