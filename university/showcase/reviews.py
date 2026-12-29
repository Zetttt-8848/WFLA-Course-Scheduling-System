"""Join the nine catalog rechecks and the two independent campus source reviews."""
from __future__ import annotations

from collections import Counter

from ..catalogs.pathways.recovery import records
from ..provenance.rank_audit import review as ranking
from ..provenance.request_supply import channels

# English observations correspond to the verified program IDs in recovery/records.json.
# The order of names in a list and the identity of a department are insufficient joins.
NOTES = {
    "cmu.edu/p/5a4435a0c2ffdef50cde":
        "The 2008–10 catalog gives a 360-unit BS with eight sample terms. Both colleges had to approve "
        "eligibility. The newer index does not establish that these requirements still apply.",
    "cmu.edu/p/62a4ce340a6a74f493c5":
        "The 2025–26 index identifies a BA. The major requires 108–114 units and its example covers years "
        "three and four only. The 2026–27 index does not establish a current equivalent.",
    "cmu.edu/p/e8086913ac6220533702":
        "In 2025–26 the 93-unit major offered BA and BS paths. The second year lists categories without "
        "course numbers. The later History BA title alone cannot confirm a match.",
    "cornell.edu/p/9a4e5b1fdf4e4565b2fc":
        "The university identifies BANA-MS as a graduate degree. Its original directory ID stays in the "
        "denominator and receives no undergraduate curriculum credit.",
    "emory.edu/p/ed0ac1f68ccb2dbfe805":
        "The BS/MS title conflicts with the BS/MPH degree field. Two directory entries lead to the same "
        "BS/MPH plan. There is no evidence here for a separate MS.",
    "illinois.edu/p/04629bfdf6d139531c30":
        "Two index entries point to one Sustainable Design BS and Art & Design MFA plan. That plan "
        "cannot also verify the Urban Planning title.",
    "illinois.edu/p/b1c667b43e43a6f32802":
        "The ACES index lists one BS. Its link describes a five-year BS and BSAG combination with a "
        "different title. The two degree identities remain unresolved.",
    "illinois.edu/p/e8b42441182c5d9db56a":
        "The BFA link opens Art Undeclared. Students share a first year before selecting a specific "
        "degree. This source cannot verify a separate BFA with the directory title.",
    "upenn.edu/p/8e6ab95e5c4479d2323f":
        "The 2026–27 BA requirements apply to students entering in fall 2026 or later. The eight loads "
        "sum to 34 course units. The example has no term course numbers and earns no sample-plan credit.",
}
PERIODS = ("current", "historical", "cohort", "future", "undated")


def check(test, why):
    if not test:
        raise ValueError(why)


def rechecks(snapshot, gaps, citation):
    entries = records.verify()
    _, refs = records.read()
    check(entries.keys() == NOTES.keys() == gaps and
          snapshot["added_program_editions"] == records.summary(entries), "Catalog review mismatch")

    def source(key):
        row = refs[key]
        return dict(url=citation(row["url"]), edition=row["edition"], pages=row["pages"],
                    section=row["section"], checked=row["accessed"])

    result = {}
    for pid, entry in entries.items():
        status, primary = entry["decision"], entry["primary"]
        review = dict(decision=status, checked=records.CHECKED, caption=NOTES[pid],
                      checks=[source(k) for k in entry["checks"]])
        if primary:
            doc = source(primary)
            plan = entry["plan"]
            terms = [[plan["first_year"] + i // 2, ("fall", "spring")[i % 2], value]
                     for i, value in enumerate(plan["terms"])]
            sample = [r for r in terms if r[2]] if plan["kind"] == "sample" else []
            check(bool(sample) == (records.SAMPLE in records.metrics(entry)), "Changed term evidence")
            review.update(kind=plan["kind"], terms=terms, requirements=entry["rules"])
            ref = dict(**doc, label=("Fall 2026 entry · " if status == "current" else "Earlier edition · ")
                       + doc["edition"], period=status, codes=entry["codes"], sample=sample)
        else:
            review["comparison"] = entry["comparison"]
            ref = None
        result[pid] = review, ref
    return result


def annotate(record, recheck):
    review, ref = recheck
    check(not record["references"] and "candidate" in record, "Recheck would erase a prior reference")
    record["candidate"].update(previous_status=record["status"], earlier_note=record["caption"])
    record.update(caption=review["caption"], recheck=review,
                  status="linked" if ref else review["decision"], references=[ref] if ref else [])


def summarize(grouped):
    programs = [p for group in grouped.values() for p in group]
    periods = Counter()
    for program in programs:
        seen = {ref["period"] for ref in program["references"]}
        check(seen <= set(PERIODS), "Unexpected program edition")
        periods.update(seen)
    return dict(reviewed=len(programs), schools=len(grouped),
                linked=sum(bool(p["references"]) for p in programs),
                multiple=sum(len({r["period"] for r in p["references"]}) > 1 for p in programs),
                **{k: periods[k] for k in PERIODS})


def campus_evidence(citation):
    report = ranking.review()
    request = channels.load()
    notes = report["notes"]
    ranks, requests = {}, {}
    for row in report["rows"]:
        if not row["included"]:
            continue
        domain = row["school_id"]
        refs = [notes["references"][key] for key in row["references"]]
        ranks[domain] = dict(rank=row["rank"], kind=ranking.LABEL[row["strongest"]],
                             url=citation(refs[0]["url"]))
        src = request["campuses"][domain]
        requests[domain] = {key: src[key] for key in ("kind", "stage", "locator", "period", "signal", "required")}
        requests[domain]["url"] = citation(src["url"])
    cut = max(s["rank"] for s in ranks.values())
    scope = dict(edition=notes["edition"], threshold=report["threshold"], next=report["next"], cut=cut,
                 tied=sum(s["rank"] == cut for s in ranks.values()), checked=notes["examined"],
                 publisher_table_verified=notes["publisher_table_verified"], source_kinds=report["levels"])
    scan = dict(checked=request["as_of"], campuses=len(requests), evidence_type=request["evidence_type"],
                status=request["status"], digest=channels.CHECKSUM)
    return ranks, requests, scope, scan
