"""Reconcile Michigan's LSA menu and admissions records without inferring missing effective ranges."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from . import index, parse, proof, rules
from .index import REVIEW, SCHOOL, VERSION
from ...model import digest, packed, read_json, write_json
from ...verify import require

RELEASE = Path(__file__).with_name("data")
SEAL = "0be4d4ccf6fa899c267661e4f9a5b3a8506ae98aa6c01515e93667c2a24fe7ba"
STRONG = frozenset({"inside_printed_range", "effective_term"})


def _observed(folder):
    menu, original = index.entries(), index.prior()
    seen = set()
    for src in proof.load(folder):
        k = src["key"]
        require(k == index.key(src["title"]) and k not in seen and menu[k]["role"] == "M", "duplicate page")
        seen.add(k)
        u = src["url"]
        require(u.startswith(index.ROOT + "/") and u.endswith(".html") and "?" not in u, "unexpected page")
        for block in src["versions"]:
            key = block["key"]
            require(key == k or menu[key]["role"] == "sm", "incorrect nested major")
            require(parse.coverage_status(block, "Fall 2026") not in {"invalid_range", "conflicting_start"},
                    "conflicting range")
            minimum = {n for _, n in block["minimum_credits"]}
            require(len(minimum) <= 1, "minimum ambiguity")
            rows = parse.interpret(block["rows"])
            require(all(block["line"] < row["line"] < src["total"] for row in rows), "line positions")
            # Prerequisite and exclusion prose never suffice for the named-list indicator.
            named = sorted({c for row in rows if row["section"] == "requirements"
                            and "exclusion" not in row["flags"] and "example" not in row["flags"]
                            for c in row["codes"]})
            yield {**block, "url": u, "title": src["title"], "parent_key": k if k != key else None,
                   "role": menu[key]["role"], "program_id": original.get(key, {}).get("program_id"),
                   "school_id": SCHOOL, "accessed": REVIEW, "rows": rows, "named_labels": named,
                   "reported_min_credits": next(iter(minimum), None),
                   "id": u + "#effective-" + str(block["line"])}


def versions(term=None, *, key=None, folder=RELEASE):
    """Observed blocks. A term filter requires an explicit start match or a closed period at both ends."""
    if term is not None:
        parse.rank(term)
    if key is not None:
        require(key in index.entries(), "unknown menu key")
    for row in _observed(folder):
        if not row["rows"] or (key is not None and key != row["key"]):
            continue
        if term is not None:
            status = parse.coverage_status(row, term)
            if status not in STRONG:
                continue
            row = {**row, "requested_term": term, "term_basis": status}
        yield row


def _crosswalk(observed):
    by_key = {}
    for row in observed:
        if row["rows"]:
            by_key.setdefault(row["key"], []).append(row)
    old, menu = index.prior(), index.entries()
    majors = {k for k, v in menu.items() if v["role"] == "M"}
    require(majors - old.keys() == {index.BBS} and old.keys() - majors == {index.PLANT}, "changed index scope")
    require(set(by_key) == menu.keys() - {index.BGS}, "missing menu page")
    for key, item in menu.items():
        variants = by_key.get(key, [])
        parents = {v["parent_key"] for v in variants if v["parent_key"] is not None}
        require(len(parents) == int(item["role"] == "sm"), "sub-major identity")
        parent = next(iter(parents), None)
        destinations = {v["url"] for v in variants}
        if key == index.BGS:
            destinations.add(rules.BGS["url"])
        require(len(destinations) == 1, "inconsistent URL")
        enriched = [x for x in variants if len(x["named_labels"]) >= 2]
        hits = [x for x in variants if parse.coverage_status(x, "Fall 2026") in STRONG]
        require(len(hits) <= 1, "ambiguous Fall 2026")
        yield {**item, "program_id": old.get(key, {}).get("program_id"), "source": next(iter(destinations)),
               "parent_key": parent, "parent_program_id": old.get(parent, {}).get("program_id"),
               "observed_effective_terms": sorted({v["effective"] for v in variants}, key=parse.rank),
               "named": bool(enriched), "fall_2026": hits[0]["id"] if hits else None}


def menu(folder=RELEASE):
    """The 72 listed LSA majors (including BGS) and 23 sub-majors. Remaining school units are out of scope."""
    yield from _crosswalk(_observed(folder))


def _programs(menu_rows):
    current = {s["key"]: s for s in menu_rows if s["role"] == "M"}
    for key, ref in index.prior().items():
        archived = key == index.PLANT
        url = rules.PLANT["url"] if archived else current[key]["source"]
        scope = "historical_discontinued" if archived else "degree_without_major" if key == index.BGS else "major"
        yield {k: ref[k] for k in ("school_id", "program_id", "name", "unit_ids")} | {
            "source": url, "scope": scope, "key": key, "directory": ref["url"],
            "named": archived or current[key]["named"],
            "current_index": not archived, "fall_2026": current.get(key, {}).get("fall_2026"),
        }


def programs(folder=RELEASE):
    """Only the 72 original LSA IDs. The historical row is explicitly labelled and excluded from term filters."""
    yield from _programs(menu(folder))


def support(folder=RELEASE):
    """Reference evidence across years, including one discontinued historical program. No samples added."""
    for row in programs(folder):
        yield "evidence", row["program_id"], row["source"]
        if row["named"]:
            yield "named_list", row["program_id"], row["source"]
        if not row["current_index"]:
            yield "evidence", row["program_id"], rules.BIOLOGY


def _check_core(observed):
    for key, detail in (("computerscience", rules.CS), ("economics", rules.ECON)):
        for scope in detail.get("windows", [detail]):
            v, = [v for v in observed if v["key"] == key and v["effective"] == scope["effective"]]
            require(v["url"] == detail["url"] and scope["through"] == v["through"], "rule dates")
            found = {c for r in v["rows"] for c in r["codes"] + r["shared_prefix"]}
            if key == "computerscience":
                expected = detail["required_core"] + detail["discrete_choice"] + scope["math_examples"]
                require(("EECS 245" in found) == ("EECS 245" in scope["math_examples"]), "CS release")
            else:
                expected = (detail["theory_required"] + list(detail["credits_in_ap_note"])
                            + detail["declaration"]["also_one_of"]
                            + [c for g in ("statistics", "econometrics") for codes in detail[g].values() for c in codes])
                require(v["reported_min_credits"] == detail["total_major_min"], "economics minimum")
            require(set(expected) <= found, "unverified rule label")


def manifest(folder=RELEASE):
    observed = list(_observed(folder))
    active = [r for r in observed if r["rows"]]
    current = list(_crosswalk(active))
    directory = list(_programs(current))
    _check_core(active)
    terms = [v for v in active if parse.coverage_status(v, "Fall 2026") in STRONG]
    majors = [v for v in current if v["role"] == "M"]
    subs = [v for v in current if v["role"] == "sm"]
    latest = [v for v in majors if v["observed_effective_terms"] and v["observed_effective_terms"][-1] == "Winter 2027"]
    require(all(v["fall_2026"] for v in latest), "missing prior version")
    rows = [q for v in active for q in v["rows"]]
    summary = {
        "old_lsa_ids": len(directory), "old_evidence": len(directory), "old_named": sum(r["named"] for r in directory),
        "old_named_non_archived": sum(r["named"] and r["current_index"] for r in directory),
        "old_scopes": dict(Counter(r["scope"] for r in directory)),
        "menu_majors": len(majors), "menu_submajors": len(subs), "discipline": dict(Counter(r["discipline"] for r in majors)),
        "shared_majors": sum(bool(m["program_id"]) for m in majors),
        "parent_majors": len({s["parent_key"] for s in subs}),
        "pages": len({v["url"] for v in active}), "version_blocks": len(active),
        "key_effective_pairs": len({(v["key"], v["effective"]) for v in active}),
        "empty_fragments_omitted": len(observed) - len(active), "rule_rows": len(rows),
        "coded_rows": sum(bool(v["codes"]) for v in rows),
        "direct_labels": len({c for r in rows for c in r["codes"]}),
        "rows_with_credit_mentions": sum(bool(r["credit_mentions"]) for r in rows),
        "rows_with_grade_mentions": sum(bool(r["grade_mentions"]) for r in rows),
        "blocks_with_minimum": sum(r["reported_min_credits"] is not None for r in active),
        "explicit_fall_2026_by_role": dict(Counter(v["role"] for v in terms)),
        "original_ids_explicit_fall_2026": sum(bool(v["program_id"]) for v in terms),
        "winter_2027_latest_majors_also_with_fall_2026": len(latest),
        "cs_label_subsets": {
            w["effective"]: {stage: sum(1 for _ in rules.cs_examples(w["effective"], stage=stage))
                             for stage in ("declaration", "all_prerequisites")} for w in rules.CS["windows"]},
        "econ_statistics_econometrics_label_pairs": sum(1 for _ in rules.econ_method_pairs()),
    }
    return {"version": VERSION, "school_id": SCHOOL, "accessed": REVIEW, "index": index.ROOT, "term": "mixed_editions",
            "mode": "public_school_catalog_index", "source_bytes_sha256": None, "status": "real_partial_reference_only",
            "files": proof.seals(folder) | {"index.json": digest(index.INDEX.read_bytes().replace(b"\r\n", b"\n"))},
            "normalized_sha256": digest(packed([observed, current, directory]).encode()),
            "summary": summary, "menu": current, "old_only": [row for row in directory if not row["current_index"]],
            "manual": {"general_studies": rules.BGS, "plant_biology": rules.PLANT, "new": rules.BIO_ONE,
                       "cs": rules.CS, "economics": rules.ECON}}


def verify(folder=RELEASE):
    path = folder / "coverage.json"
    require(digest(path.read_bytes().replace(b"\r\n", b"\n")) == SEAL, "manifest checksum")
    expected = read_json(path)
    require(proof.seals(folder).items() <= expected["files"].items(), "projected fields")
    report = manifest(folder)
    require(report == expected, "changed curriculum evidence")
    return report["summary"]


def progress_rows():
    yield {"school_id": SCHOOL, "term": "mixed_editions", "scenario_id": "lsa_curriculum_conditions",
           "run_id": VERSION, "evidence_type": "real_partial", "status": "reference_only",
           "coverage": read_json(RELEASE / "coverage.json")["summary"],
           "blocker": "historical_and_forward_policy_windows_not_registrations",
           "artifact_path": "university/catalogs/pathways/lsa/data/coverage.json"}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--from-index", type=Path)
    cli.add_argument("--out", type=Path)
    cli.add_argument("--key")
    cli.add_argument("--term")
    args = cli.parse_args()
    if args.from_index:
        if not args.out:
            cli.error("--out required")
        proof.save(args.out, proof.rebuild(args.from_index))
        write_json(args.out / "coverage.json", manifest(args.out))
    elif args.out:
        require(not args.out.exists(), "choose a new path")
        write_json(args.out, manifest())
    elif args.key or args.term:
        for row in versions(args.term, key=args.key):
            print(packed(row))
    else:
        print(packed(verify()))
