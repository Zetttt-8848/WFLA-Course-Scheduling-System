"""Reconstruct per-scenario group and request ledgers from the published physical witnesses."""
from __future__ import annotations

import argparse
import csv
import gc
from io import StringIO
import json
from pathlib import Path

from ..campus.protocol import cohort, digest, freeze
from ..campus.witness import unpack
from . import attribution, placement_ledger as ledger, placement_study as study
from .oracle import require
from .study import read, store

VERSION = "coordination-attribution-1"


def cases(names):
    remaining = set(names)
    if any(not name.startswith("multi-") for name in remaining):
        for case in study.public():
            if case.name in remaining:
                remaining.remove(case.name)
                yield case
            if all(name.startswith("multi-") for name in remaining):
                break
    for n in study.cases.SIZES:
        for shock in study.cases.SHOCKS:
            key = f"multi-{n}-{shock}"
            if key in remaining:
                remaining.remove(key)
                yield study.synthetic(n, shock)
    require(not remaining, "Unknown or missing study subject")


def _method(case, m, method, people, data):
    header = study.header(case, method, m)
    require(header == data["info"] and header["category"] in ("public_simulation", "synthetic"),
            "Source manifest or registered method differs")
    packet = ledger.unpack(data)
    s = packet["summary"]
    if case.scope:
        raw = dict(packet["log"], plan=unpack(packet["table"], m))
        require(raw["seed"] == m["seed"] and raw["method"] == method and
                all(raw[k] == v for k, v in m["limits"].items()), "Wrong search conditions")
        reviewed, score, guard = study.api.review(case.doc, m, raw, case.scope)
        edits = study.effects(case, reviewed, raw["plan"])
        observed = study.summarize(case, raw, reviewed, score, guard, edits, s["submitted_s"], s["peak_mib"])
        require(observed == s and digest(reviewed["outcomes"] if reviewed else None) == packet["outcomes"],
                "Full raw witness or historical accounting changed")
        prior = case.scope.preserve | case.scope.victims if case.scope.before else None
        if prior is not None:
            require(len(prior) == case.previous, "Original service differs")
        report, states = attribution.report(people, reviewed, raw.get("individual_bounds"),
                                            affected=case.scope.victims, prior=prior,
                                            incident=s.get("incident"))
    else:
        require(s["completion_status"] == "missing_reference", "Unexplained missing reference")
        report, states = attribution.report(people, None)
    require(s["K"] == report["overall"]["K"] and s["pass_95"] is None, "Incorrect service credit")
    if s["K"] is not None:
        require(s["groups_below"] == sum(row["below"] for row in report["axes"].values()),
                "Different group count")
    report.update(method=method, completion_status=s["completion_status"], solver=s.get("solver"),
                  stop_reason=s.get("stop_reason"), hard_violations=s["hard_violations"],
                  manifest=header["input"], pass_95=None)
    return report, states


def reconstruct(case, packets):
    m = freeze(case.doc, variant=case.variant)
    people, repeated, excluded = cohort(case.doc)
    require(len(people) == m["N"] and sorted(people) == m["member_ids"] and
            repeated == m["duplicates"] and excluded == m["zero_demand"], "Unmatched enrolled identities")
    pair = [_method(case, m, method, people, packets[case.name, method]) for method in ledger.METHODS]
    return dict(id=VERSION, name=case.name, evidence_type=m["evidence_type"], school_id=m["school_id"],
                term=m["term"], N=m["N"], demand=m["demand_hash"], input=m["input_hash"],
                duplicate_records=len(repeated), excluded_with_reason=len(excluded),
                distinct_enrolled=len(people) + len(excluded), pass_95=None,
                methods=[r for r, _ in pair],
                paired=attribution.paired(*pair, people=people,
                                          affected=case.scope.victims if case.scope else ()))


def tabulate(report):
    """Nested fields are unambiguous JSON. Missing numerical measurements stay blank."""
    head = ("school_id", "term", "name", "evidence_type", "method", "solver", "completion_status",
            "axis", "labels", "N", "K", "H", "share", "target", "local_95", "pass_95",
            "gap_count", "one_more_crosses", "one_loss_breaks", "graph_only_deficit",
            "no_individual_path", "path_without_full", *attribution.STATES,
            "unserved", "request_units", "assigned_units", "unmet_units", "mandatory_units", "mandatory_met",
            "mandatory_unmet", "first_choices", "alternatives", "before", "retention", "reasons", "exclusive_reasons")
    stream = StringIO()
    result = csv.DictWriter(stream, fieldnames=head, lineterminator="\n")
    result.writeheader()
    for method in report["methods"]:
        meta = {k: report[k] for k in head[:4]}
        meta.update({k: method[k] for k in head[4:7]})
        for segment in [method["overall"], *method["groups"]]:
            row = {**meta, **segment, **segment["statuses"]}
            data = {key: value for key, value in row.items() if key in head}
            for key, value in data.items():
                if isinstance(value, (list, dict)):
                    data[key] = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            result.writerow(data)
    return stream.getvalue()


def write_case(folder, record, verify):
    packet = folder / (record["name"] + ".json")
    table = folder / (record["name"] + ".csv")
    body = tabulate(record)
    if not verify and not packet.exists():
        store(packet, record)
    if not verify and not table.exists():
        with table.open("x", encoding="utf8", newline="") as stream:
            stream.write(body)
    require(read(packet) == record and table.read_text("utf8") == body,
            "Existing group records differ from the complete independent replay")


def run(archive, choices, folder, verify=False):
    ledger.validate(archive)
    require(archive["registration"] == study.registration(), "Different experimental registration")
    packets = {(r["info"]["name"], r["info"]["method"]): r for r in archive["results"]}
    names = {n for n, _ in packets}
    require(set(choices) <= names and len(set(choices)) == len(choices), "Unknown or duplicate case")
    for case in cases(choices or names):
        report = reconstruct(case, packets)
        write_case(folder, report, verify)
        print(case.name, report["N"], [r["overall"]["K"] for r in report["methods"]],
              "paired comparison", report["paired"]["comparable"], "pass_95 null", flush=True)
        del report
        gc.collect()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", type=Path, default=ledger.ARCHIVE)
    choose = cli.add_mutually_exclusive_group(required=True)
    choose.add_argument("--case", action="append", help="exact case ID, repeatable")
    choose.add_argument("--all", action="store_true", help="all 51 subjects, both formulations")
    choose.add_argument("--list", action="store_true", help="list the available subjects without solving")
    cli.add_argument("--out", type=Path, help="separate output folder")
    cli.add_argument("--verify", action="store_true", help="require already generated tables to match")
    args = cli.parse_args()
    artifact = read(args.archive)
    if args.list:
        ledger.validate(artifact)
        for row in artifact["results"][::2]:
            x = row["info"]
            print(x["name"], x["school"], x["category"], x["N"])
    else:
        if not args.out:
            cli.error("--out is required when generating or verifying reports")
        run(artifact, args.case or [], args.out, args.verify)
