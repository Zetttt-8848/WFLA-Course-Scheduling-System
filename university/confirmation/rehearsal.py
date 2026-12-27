"""Synthetic-only demonstration. Temporary test credentials never leave this process."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ..campus.disrupt import design
from ..campus.protocol import digest
from ..campus.schema import check
from ..coordination.fixtures import recovery_system
from .custody import message, statement
from .registration import UNITS, host, register, utc
from .trial import run


def example(*, full=False):
    """Two tiny lab pairs for CI, or the entire 100-person registered regression fixture."""
    doc, reference = recovery_system()
    if full:
        return doc, reference
    # Construct a separate six-person example before generating a single incident.
    doc["school_id"] = "two-labs.example"
    doc["population"]["enrolled_count"] = 6
    doc["courses"] = doc["courses"][:2]
    doc["sections"] = doc["sections"][:4]
    doc["teachers"] = doc["teachers"][:3]
    doc["teachers"][0]["qualified"] = ["A0", "A1"]
    doc["rooms"] = doc["rooms"][:6]
    halls = {r["building"] for r in doc["rooms"]}
    doc["travel"] = {a: {b: 10 for b in halls if b != a} for a in halls}
    doc["students"] = [p for p in doc["students"] if p["id"] in
                       {f"U{i}-{j}" for i in range(2) for j in range(3)}]
    for row in doc["sections"]:
        for offer in row["options"]:
            offer["capacity"] = 3
    doc["published"] = {s["id"]: "original" for s in doc["sections"]}
    return doc, dict(input_hash=digest(doc), open=doc["published"].copy(),
                     assignments={p["id"]:reference["assignments"][p["id"]] for p in doc["students"]})


def inputs(*, full=False):
    doc, prior = example(full=full)
    shocks = {}
    for unit in UNITS[1:]:
        effect = design(doc, prior, *unit.split("."), cutoff="2026-09-14")
        shocks[unit] = {k: v for k, v in effect.items() if k not in ("input_hash", "original_hash")}
    study = register(doc, shocks, channel="rehearsal", run_id="teaching-week-two-" + str(len(doc["students"])),
                     variant="development", normal="published", remedy="global", registered_utc=utc(),
                     machine=host())
    return doc, shocks, study


def fixture_reviews(study):
    """A disposable test issuer with no institutional signing capability."""
    check(study["channel"] == "rehearsal" and study["school_id"].endswith(".example"),
          "Fictitious exercises only")
    people = {name:Ed25519PrivateKey.generate() for name in ("custodian", "observer")}
    expiry = datetime.now(timezone.utc) + timedelta(hours=12)
    register = dict(channel="rehearsal", run_id=study["run_id"], registration=digest(study),
                    valid_from=study["registered_utc"], valid_until=expiry.isoformat().replace("+00:00","Z"),
                    register_ref="illustrative-only",
                    **{n:k.public_key().public_bytes_raw().hex() for n,k in people.items()})

    def issue(stage, previous, trial=None):
        check(study["channel"] == "rehearsal" and digest(study) == register["registration"],
              "Test registration changed")
        payload = statement(study, register, stage, utc(), previous, trial)
        signature = people[payload["role"]].sign(message(payload)).hex()
        return dict(payload=payload, signature=signature)
    first = issue("freeze", None)
    start = issue("start", first)
    return register, dict(freeze=first, start=start), lambda trial: issue("finish", start, trial)


def simulate(*, full=False, checkpoint=None):
    doc, recipes, study = inputs(full=full)
    trust, reviews, final = fixture_reviews(study)
    trial = run(doc, recipes, study, trust, reviews, checkpoint=checkpoint)
    return dict(doc=doc, recipes=recipes, study=study, trust=trust,
                receipts={**reviews, "finish":final(trial)}, trial=trial)
