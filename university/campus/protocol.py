"""Frozen denominators, evidence gates and immutable unit-level evaluation."""
from __future__ import annotations
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from itertools import product
import hashlib
import json
import math

HERE = Path(__file__).parent
SPEC = json.loads((HERE / "preregistration.json").read_text("utf8"))
EVIDENCE = ("real_full", "real_partial", "public_simulation", "synthetic")
PROOFS = ("population","requests","qualifications","capacity","calendar",
          "policies","faculty","rooms","travel","catalog","coverage","exceptions")
UNKNOWN = "(unknown)"


def digest(document):
    encoded = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def scenarios():
    yield "normal"
    for event, level in product(SPEC["events"], SPEC["levels"]):
        yield f"{event}.{level}"


def at_least(k, n, percent=95):
    if (type(k) is not int or type(n) is not int or not 0 <= k <= n or
            type(percent) is not int or not 0 <= percent <= 100):
        raise ValueError("Invalid count/percentage")
    return 100 * k >= percent * n if n else None


def unique(rows):
    seen, duplicates = {}, []
    for x in rows:
        sid = x.get("id")
        if not isinstance(sid, str) or not sid.strip():
            raise ValueError("Anonymous ID required")
        if sid in seen:
            if digest(seen[sid]) != digest(x):
                raise ValueError(f"Conflicting records for {sid}. Resolve before freezing.")
            duplicates.append(sid)
        seen[sid] = x
    return seen, duplicates


def cohort(doc):
    """Only an explicit, explained, demand-free record may leave the population."""
    people, duplicates = unique(doc["students"])
    zero = {}
    for sid, rec in people.items():
        if rec.get("no_demand_reason") is not None:
            reason = rec["no_demand_reason"]
            if (rec.get("requests") != [] or rec.get("min_credits") != 0
                    or rec.get("protected") or rec.get("incomplete")
                    or not isinstance(reason, str) or not reason.strip()):
                raise ValueError(f"Unjustified exclusion {sid}")
            zero[sid] = reason
    return {k:v for k,v in people.items() if k not in zero}, duplicates, zero


def freeze(doc, *, variant="development"):
    if doc.get("evidence_type") not in EVIDENCE:
        raise ValueError("Evidence category required")
    members, duplicates, zero = cohort(doc)
    census = doc.get("population", {})
    enrollment = census.get("enrolled_count")
    if enrollment is not None and (type(enrollment) is not int or enrollment < len(members) + len(zero)):
        raise ValueError("Population cannot be smaller than distinct enrolled records")
    if not all(doc.get(k) and isinstance(doc[k],str) for k in ("school_id","term","scenario_id")):
        raise ValueError("Unit needs a school, term and scenario")
    ids = sorted(members)
    return {
        "protocol":SPEC["protocol"], "protocol_hash":digest(SPEC),
        "school_id":doc["school_id"],"term":doc["term"],"scenario_id":doc["scenario_id"],
        "variant":variant, "evidence_type":doc["evidence_type"],"input_hash":digest(doc),
        "demand_hash":digest([members[sid] for sid in ids]), "N":len(ids),
        "enrolled_count":enrollment,"duplicates":duplicates,"zero_demand":zero,
        "covered_records":len(ids)+len(zero),"member_ids":ids,
        "limits":deepcopy(SPEC["budgets"][variant]), "seed":SPEC["seeds"].get(variant,260901)
    }


def seal(doc, dest, variant="development"):
    """Never replace an existing registration with a changed budget, input or seed."""
    current = freeze(doc, variant=variant)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with dest.open("x", encoding="utf8") as fp:
            json.dump(current, fp, ensure_ascii=False, indent=2)
    except FileExistsError:
        if digest(json.loads(dest.read_text("utf8"))) != digest(current):
            raise ValueError("Unit already sealed with different inputs or limits")
    return current


def verified_scope(doc, manifest):
    """No promotion of evidence from counts alone. Source attestations need external review."""
    if doc["evidence_type"] != "real_full":
        return False
    confirmation = doc.get("confirmation", {})
    return bool(manifest["enrolled_count"] == manifest["covered_records"]
                and doc.get("population", {}).get("confirmed") is True
                and confirmation.get("holdout") is True
                and confirmation.get("independent_review") is True
                and confirmation.get("registration_ref")
                and confirmation.get("not_used_for_tuning") is True
                and all(isinstance(confirmation.get("sources",{}).get(name),str)
                        and confirmation["sources"][name].strip() for name in PROOFS))


def score(k, n, *, hard, valid, candidate_s, limit_s, within_memory, full_evidence,
          recovery_ok=True, required=True):
    """'threshold_met' is local to the evidence stratum. Only pass_95 is a formal gate."""
    ratio_ok = at_least(k,n)
    if type(hard) is not int or hard < 0 or type(valid) is not bool:
        raise ValueError("Invalid audit metadata")
    if n == 0:
        return dict(threshold_met=None,pass_95=None,status="not_evaluable")
    in_time = (type(candidate_s) in (float,int) and math.isfinite(candidate_s)
               and 0 <= candidate_s <= limit_s)
    ok = bool(valid and hard == 0 and ratio_ok and in_time
              and within_memory is True and recovery_ok is True)
    formal = bool(full_evidence is True and required is True)
    code = ("invalid" if not valid or hard else
            "budget_exceeded" if not in_time or within_memory is not True else
            "below_threshold" if not ratio_ok else
            "recovery_failed" if recovery_ok is not True else
            "verified" if formal else "observed_only")
    return dict(threshold_met=ok,pass_95=ok if formal else None,status=code)


def group_counts(members, outcomes, affected=()):
    """Percentages overlap across double majors, never across the overall denominator."""
    if set(outcomes) != set(members):
        raise ValueError("Missing or extraneous student in audit")
    by = defaultdict(set)
    affected = set(affected)
    if not affected <= set(members):
        raise ValueError("Unknown person in affected set")
    for sid, person in members.items():
        year = str(person.get("year") or UNKNOWN)
        campus = str(person.get("campus") or UNKNOWN)
        by["campus",campus].add(sid)
        by["year",year].add(sid)
        for major in person.get("majors") or [UNKNOWN]:
            by["major",major].add(sid)
            by["major_year",major,year].add(sid)
        for field in person.get("disciplines") or [UNKNOWN]:
            by["discipline",field].add(sid)
        if sid in affected:
            by["affected","direct"].add(sid)
    result = []
    for (axis,*labels), ids in sorted(by.items()):
        k=sum(outcomes[sid]["complete"] is True for sid in ids)
        causes = Counter(reason for sid in ids if not outcomes[sid]["complete"]
                         for reason in outcomes[sid].get("reasons",[]) or ["incomplete"])
        result.append(dict(axis=axis,labels=labels,K=k,N=len(ids),rate=k/len(ids),
                           threshold_met=at_least(k,len(ids)),reasons=dict(sorted(causes.items()))))
    return sorted(result, key=lambda g:(g["rate"], -g["N"],g["axis"],g["labels"]))


def school_gate(rows, school_id, term, run_id):
    """Never pool cohorts or combine multiple runs to rescue a failing cell."""
    chosen = {}
    for r in rows:
        if (r["school_id"],r["term"],r["run_id"],r["evidence_type"]) != (
                school_id,term,run_id,"real_full"):
            continue
        key = r["scenario_id"]
        if key in chosen:
            raise ValueError(f"Duplicate unit {key}")
        chosen[key] = r
    required = set(scenarios())
    unknown, failed = [], []
    for s in sorted(required):
        r = chosen.get(s)
        if not r or r.get("pass_95") is None or not r.get("N") or r.get("K") is None:
            unknown.append(s)
        elif r.get("pass_95") is not True or r.get("hard_violations") != 0 or not at_least(r["K"],r["N"]):
            failed.append(s)
    return {"unknown":unknown,"failed":failed,"pass_95":False if failed else None if unknown else True}
