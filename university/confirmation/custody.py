"""Verify independent, externally pinned reviews. No signing API or embedded issuer.

The local institution must establish authority, identity, independence, clock,
one-use register and actual source coverage outside the executable. Pinning an
unreviewed key supplied alongside a dataset cannot establish those facts.
"""
from __future__ import annotations

from datetime import datetime, timezone
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ..campus.protocol import digest
from ..campus.schema import Invalid, check, token
from .registration import hash_text, instant, keys

ASSERTIONS = {
    "freeze": ("custodian", [
        "authority and scope checked against primary operational records",
        "every source and exception checked in person, including unmatched demand",
        "complete deduplicated enrollment and demand reconciled to official totals",
        "future holdout never used for training, case selection or algorithm design",
        "actual incidents or prespecified assumptions with independently checked rosters",
    ]),
    "start": ("observer", [
        "reviewers independent of each other and the solver",
        "single unused registration in the independent attempt register",
        "sealed inputs, algorithms, hardware, budgets and nominated actions checked",
    ]),
    "finish": ("observer", [
        "first and only attempt, all failures and overruns retained",
        "hardware, process memory, workers and delivery clocks independently observed",
        "raw allocations, impact lists and complete trial archive bound to this receipt",
    ]),
}


def statement(study, registry, stage, when, prior=None, result=None):
    """Exact statement to review externally. The signature covers the whole chain."""
    role, claims = ASSERTIONS[stage]
    return dict(domain="wfla/" + study["protocol"] + "/" + study["channel"], stage=stage,
                role=role, reviewed_utc=when, registration=digest(study), register=digest(registry),
                prior=digest(prior) if prior is not None else None,
                result=digest(result) if result is not None else None,
                claims=claims if study["channel"] == "confirmation" else
                ["synthetic rehearsal only", "no assertion of institutional authority"])


def message(payload):
    """Detached signature input, also used for external signing instructions."""
    return ("WFLA campus review v1\n" + digest(payload) + "\n").encode("ascii")


def _registry(study, trust):
    keys(trust, ("channel", "run_id", "registration", "valid_from", "valid_until",
                 "register_ref", "custodian", "observer"), "independent register")
    check(trust["channel"] == study["channel"] and trust["registration"] == digest(study) and
          trust["run_id"] == study["run_id"] and token(trust["register_ref"]), "Unpinned registration")
    for role in ("custodian", "observer"):
        check(hash_text(trust[role]), "Invalid review key")
    check(trust["custodian"] != trust["observer"], "Two independent reviewers required")
    check(instant(trust["valid_from"]) <= instant(study["registered_utc"]) < instant(trust["valid_until"]),
          "Registration outside trust window")


def verify(study, trust, receipts, *, trial=None):
    """Verify both pre-run decisions and, when present, the full witnessed result."""
    _registry(study, trust)
    stages = ("freeze", "start") if trial is None else ("freeze", "start", "finish")
    keys(receipts, stages, "review chain")
    previous = None
    earliest = instant(study["registered_utc"])
    for stage in stages:
        receipt = receipts[stage]
        keys(receipt, ("payload", "signature"), "review envelope")
        payload = receipt["payload"]
        role = ASSERTIONS[stage][0]
        timestamp = payload["reviewed_utc"]
        required = statement(study, trust, stage, timestamp, previous,
                             trial if stage == "finish" else None)
        check(digest(payload) == digest(required), "Wrong purpose, witness or trial")
        check(hash_text(receipt["signature"], 128), "Invalid signature encoding")
        try:
            public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(trust[role]))
            public_key.verify(bytes.fromhex(receipt["signature"]), message(payload))
        except (InvalidSignature, ValueError) as e:
            raise Invalid("Unauthenticated review") from e
        when = instant(timestamp)
        check(earliest <= when <= instant(trust["valid_until"]) and when <= datetime.now(timezone.utc),
              "Receipts not in order or outside trust window")
        if stage == "start" and trial is not None:
            start, end = instant(trial["started_utc"]), instant(trial["finished_utc"])
            check(when <= start <= end, "Trial started before release")
            earliest = end
        else:
            earliest = when
        previous = receipt
    if trial is None:
        check(datetime.now(timezone.utc) <= instant(trust["valid_until"]), "Trust window expired")
