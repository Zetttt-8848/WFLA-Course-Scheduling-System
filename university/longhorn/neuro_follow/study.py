"""One attempt per frozen UT panel. Only a completed checkpoint can be resumed."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import platform
import re
from time import monotonic

from ...campus.protocol import digest
from ...campus.runner import peak_mib, read, save
from .. import neuro_data as data
from . import FOLLOW, HERE, KEYS, PARENT, POLICIES, PROTOCOL, original, quotas, require, v1
from .evidence import Review
from .routes import Clocks, quota_plan

INPUT = {
    "P82": "3554a582e62262e787991c1f411ddb2c9ed6b9c272d5adf72dbc4c95fe4a0520",
    "P83": "1811624241548eb3f50885480716af03894170a9070b1af084b09ee59109dec2",
    "P87": "d61f1ac62b0c8ca5037daaca2c6763742de31b4706abe4241e19b8a3ca0cffd3",
}


def source_files(paths):
    require(len(paths) == len(INPUT) and all(paths), "Supply P82, P83 and P87")
    for path, (key, expected) in zip(paths, INPUT.items(), strict=True):
        require(sha256(Path(path).read_bytes()).hexdigest() == expected, key + " changed")
    return data.read_local(*paths)


@lru_cache(maxsize=1)
def inputs():
    root = HERE.parents[1]
    files = [HERE / f for f in ("__init__.py", "__main__.py", "routes.py", "evidence.py",
                                "study.py", "review.py", "release.py")]
    files.extend(root / "policies" / f"austin_{name}.py"
                 for name in ("bio_flex", "exceptions", "ugs_dates"))
    files.extend(root / "campus" / f"{name}.py" for name in ("protocol", "runner"))
    return dict(parent=PARENT, code=v1.sources(), registered=PROTOCOL, projections=INPUT,
                followup=digest({p.relative_to(root).as_posix(): p.read_text("utf8") for p in files}))


def host(revision):
    require(re.fullmatch(r"[a-f0-9]{40}", revision), "Specify the full reviewed source revision")
    return dict(revision=revision, system=platform.system(), release=platform.release(),
                machine=platform.machine(), logical_cpus=os.cpu_count(), python=platform.python_version(),
                ortools=version("ortools"), workers=FOLLOW["workers"], seed=FOLLOW["seed"],
                attempts=FOLLOW["attempts"])


def prepare(raw, parent):
    start = monotonic()
    cap = FOLLOW["preparation_limit_s_per_panel"]
    review = Review(raw, parent)
    crossed = monotonic()
    search = Clocks(review.study, review.floor, start + cap)
    require(sorted(map(list, search.pools)) == review.groups, "Principal groups differ from independent cut")
    return review, search, dict(audit_s=crossed - start, preparation_s=monotonic() - start)


def improve_case(review, search, n, q):
    start = monotonic()
    deadline = start + FOLLOW["seconds_per_cohort"]
    blocks = review.blocks(n, q)
    outcomes = {}
    for policy in POLICIES:
        begin = monotonic()
        chosen, log = search.improve(blocks, policy, deadline)
        complete = chosen + [()] * (n - len(chosen))
        issued = monotonic()
        checked = review.witness(n, q, complete, policy)
        outcomes[policy] = dict(value=checked, log=log, solve_s=issued - begin,
                                audit_s=monotonic() - issued)
    return dict(N=n, q=q, policies=outcomes, elapsed=monotonic() - start)


def new_supply(review, n):
    start = monotonic()
    need, low, high = quotas(n, len(review.groups))
    measures = []
    for q in (low, high):
        begin = monotonic()
        result = quota_plan(n, q, review.template)
        issued = monotonic()
        checked = review.witness(n, q, result)
        measures.append(dict(value=checked, solve_s=issued - begin, audit_s=monotonic() - issued))
    return dict(N=n, required=need, trials=measures, elapsed=monotonic() - start)


def panel(raw, parent):
    start = monotonic()
    started = datetime.now(timezone.utc).isoformat()
    checked, search, timing = prepare(raw, parent)
    policies = [improve_case(checked, search, n, q) for n, q in v1.cohorts()]
    supply = [new_supply(checked, n) for n in v1.CFG["cohort_sizes"]]
    cert = checked.cert()
    return dict(key=parent["key"], started=started, timing=timing, search=search.stats(),
                cells=policies, sensitivity=supply, cert=cert, peak_mib=peak_mib(), elapsed=monotonic() - start)


def replay(raw, parent, record):
    """Rebuild all original and accepted assignments without constructing any optimizer object."""
    checked = Review(raw, parent)
    supplied = record["cert"]["routes"]

    def verify(v, policy):
        plan = []
        for count, index in v["blocks"]:
            keys = () if index is None else tuple(checked.names[i] for i in supplied[index]["keys"])
            plan.extend([keys] * count)
        actual = checked.witness(v["N"], v["q"], plan, policy)
        require(digest(actual) == digest(v), "Assignment, dated resources or audit changed")

    for case in record["cells"]:
        for policy in POLICIES:
            verify(case["policies"][policy]["value"], policy)
    for case in record["sensitivity"]:
        for trial in case["trials"]:
            verify(trial["value"], None)
    require(digest(checked.cert()) == digest(record["cert"]), "Block metrics or reservation clashes changed")


def checkpoint(folder, i):
    return folder / f"panel-{i:02d}.json"


def run(folder, paths, revision):
    from .review import validate_panel

    parents = original()
    raw = source_files(paths)
    settings = dict(fingerprint=inputs(), host=host(revision))
    folder.mkdir(parents=True, exist_ok=True)
    for i, parent in enumerate(parents):
        out = checkpoint(folder, i)
        marker = out.with_suffix(".started")
        registration = dict(**settings, key=parent["key"])
        if out.exists():
            done = read(out)
            require(read(marker) == registration and done["registration"] == registration
                    and done["hash"] == digest(done["panel"]), "Checkpoint changed")
            validate_panel(parent, done["panel"])
            continue
        # Keep an interrupted attempt visible. Never silently repeat it.
        require(not marker.exists(), "An unfinished attempt exists. Preserve it for review.")
        save(marker, registration)
        result = panel(raw, parent)
        validate_panel(parent, result)
        save(out, dict(registration=registration, panel=result, hash=digest(result)))
        print(i, result["key"], result["search"], round(result["elapsed"], 3),
              round(result["peak_mib"], 2), flush=True)


def collect(folder, target):
    from .review import validate_panel

    registration = None
    parts = []
    for i, parent in enumerate(original()):
        out = checkpoint(folder, i)
        row = read(out)
        ticket = read(out.with_suffix(".started"))
        require(ticket == row["registration"] and ticket["key"] == parent["key"]
                and ticket["fingerprint"] == inputs(), "Unexpected trial registration")
        require(row["hash"] == digest(row["panel"]), "Incomplete or changed case data")
        if registration is None:
            registration = ticket["host"]
        require(ticket["host"] == registration, "Several source revisions or hosts")
        validate_panel(parent, row["panel"])
        parts.append(row["panel"])
    bundle = dict(study=FOLLOW["version"], fingerprint=inputs(), host=registration, panels=parts,
                  evidence_type="public_simulation", pass_95=None, fields=list(KEYS))
    save(target, dict(payload=bundle, sha256=digest(bundle)))
