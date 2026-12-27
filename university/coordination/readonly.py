"""Private one-call dictionary-key indexes for the pinned campus validator.

All application inputs are ordinary JSON objects held read-only by one caller.
The original audit and schema functions stay installed and are used again for
the independent cold replay. Module dictionaries and builtins never change.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from time import monotonic
from types import FunctionType

from ..campus import audit as raw, schema
from ..campus.protocol import digest
from . import online

BASE = Path(__file__).parent.parent
PIN = {
    "campus/schema.py": "073a38f69a56c15fe8716664d7a89e6d429e20e2d638728cb1a0c3f9e0a9afe4",
    "campus/audit.py": "6206b26b58d33cf35714011b5afcdfb11d6e3af2d58d9a6e997ce513fbb940ba",
    "campus/protocol.py": "cd42c75b34126e77c53827bf69fc98dbd3d3f1e45c94319194edce02290d0b6b",
    "campus/disrupt.py": "bb90c30a6c75cd4a5c5127639b9b4986b3e59cec900104a6ed7a26c53d296398",
    "campus/horizon.py": "c77647be187fa69edbe83dd3706790b5de74ce887c37189cbac30c36b9eb9343",
    "campus/preregistration.json": "5b2c9746c751793bdaeb706b6e92c418a387af8d369267afd2eb4beea3cc69ce",
    "coordination/online.py": "8e4c7cf1689bca15452f32ef4d7fa8390dec63b8e250e6bf1fc1330b2b1c080c",
    "coordination/online_review.py": "a83029ba4c9dde5f39e9c91875ef56ac0453c7ed39d0246977cc964b3bca27fb",
    "coordination/online_study.py": "0e2a8ed273bc510d627dc15821c2fdc54e8b9612be0082cca736737d3ccae42f",
    "coordination/single-pass-protocol.json": "2616aa045c000374099dfd0b7781024a859014be0f1cf7ed8c675890099501a8",
}
ADAPTER = {
    "coordination/" + name: sha256((BASE / "coordination" / name).read_text("utf8").encode("utf8")).hexdigest()
    for name in ("readonly.py", "readonly_cases.py", "readonly_trial.py", "readonly_study.py")
}
MIN_KEYS = 32


class IntegrityError(RuntimeError):
    """This error must escape the ordinary validation-error handler."""


def _entrypoints():
    functions = (raw.audit, raw._replay, raw.validate, schema.validate, schema._validate,
                 online.repair, online.audit)
    return (*functions, *(f.__code__ for f in functions))


ORIGINALS = _entrypoints()


def _source_guard(current):
    if current != {**PIN, **ADAPTER} or any(a is not b for a, b in zip(ORIGINALS, _entrypoints(), strict=True)):
        raise IntegrityError("The reviewed source or an original function changed")
    if raw.validate is not schema.validate or online.audit is not raw.audit or "set" in vars(schema):
        raise IntegrityError("Unexpected audit dependencies")
    return digest(current)


def source_hash():
    current = {n: sha256((BASE / n).read_text("utf8").encode("utf8")).hexdigest()
               for n in (*PIN, *ADAPTER)}
    return _source_guard(current)


def input_hash(doc, plan, manifest, affected):
    """Hash separate components to avoid another simultaneous whole-document buffer."""
    if type(affected) not in (list, tuple, set, frozenset):
        raise IntegrityError("Use a stable collection of affected identities")
    return digest([digest(doc), digest(plan), digest(manifest), digest(sorted(affected))])


class ReadOnce:
    """Never persisted or shared. Every cached mapping stays strongly referenced."""
    def __init__(self):
        self._book = {}
        self._closed = False
        self._hits = 0
        self._reads = 0

    def __call__(self, *args, **kwargs):
        if self._closed:
            raise IntegrityError("The validation call has ended")
        if len(args) != 1 or kwargs or type(args[0]) is not dict or len(args[0]) < MIN_KEYS:
            return set(*args, **kwargs)
        mapping = args[0]
        cached = self._book.get(id(mapping))
        if cached is None:
            keys = frozenset(mapping)
            self._book[id(mapping)] = (mapping, keys)
            return keys
        original, keys = cached
        if original is not mapping or len(mapping) != len(keys):
            raise IntegrityError("Dictionary changed during validation")
        self._hits += 1
        self._reads += len(keys)
        return keys

    def finish(self):
        if self._closed:
            raise IntegrityError("The validation call has ended")
        try:
            for mapping, keys in self._book.values():
                if keys != mapping.keys():
                    raise IntegrityError("Key set changed during validation")
            return dict(indices=len(self._book), hits=self._hits, avoidable_key_reads=self._reads)
        finally:
            self._closed = True
            self._book.clear()


def _local(function, **names):
    """Use the exact original code with a private binding for one dependency."""
    private = dict(function.__globals__, **names)
    local = FunctionType(function.__code__, private, function.__name__,
                         function.__defaults__, function.__closure__)
    local.__kwdefaults__ = function.__kwdefaults__
    return local


def check(doc, plan, manifest=None, affected=()):
    """Full original validation and review in a guarded one-call context."""
    start = monotonic()
    opening = source_hash()
    before = input_hash(doc, plan, manifest, affected)
    ready = monotonic()
    cache = ReadOnce()
    try:
        validate_body = _local(schema._validate, set=cache)
        validate = _local(schema.validate, _validate=validate_body)
        replay = _local(raw._replay, validate=validate)
        run = _local(raw.audit, _replay=replay)
        result = run(doc, plan, manifest, affected)
    finally:
        try:
            stats = cache.finish()
        finally:
            checked = monotonic()
            after = input_hash(doc, plan, manifest, affected)
            closing = source_hash()
            if before != after or opening != closing:
                raise IntegrityError("An audit input or source changed during the call")
    stats.update(input_in=before, input_out=after, source_in=opening, source_out=closing,
                 checks_s=checked - ready, guard_s=ready - start + (monotonic() - checked))
    return result, stats


def repair(ready, event):
    """Bind one local audit to the registered solver. Keep the original callable untouched."""
    measures = {}

    def review(*args, **kwargs):
        if measures:
            raise IntegrityError("Unexpected second audit in the registered online method")
        result, stats = check(*args, **kwargs)
        measures.update(stats)
        return result

    body = _local(online.repair, audit=review)
    answer = body(ready, event)
    if bool(measures) != (answer[3] is not None):
        raise IntegrityError("Missing audit or unregistered result")
    return answer, measures
