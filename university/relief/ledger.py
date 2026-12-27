"""Preserve the timed record and verify its derived aggregates separately."""
from __future__ import annotations

import argparse
from base64 import b64encode, b64decode
import json
from pathlib import Path
import zlib

from ..campus.protocol import digest
from ..campus.runner import read, save
from ..campus.schema import check
from .experiment import BRANCHES, encode, open_archive
from .inputs import HERE
from .outcomes import trial_gate

EVIDENCE = "0187fd40aff3ef292be78094d487cd46fa5cd9eacea76db93afe0308ada8e603"
EFFECTS = "e387765c5d77427052c4cfc1f6a51f069e7e92b88fc0052e4e80bd6f96fe7ad2"
INDEX = HERE / "analysis.json"
TABLE = HERE / "FINDINGS.md"
LIMIT = 3_000_000
NAME = "contingency-frontier-1"


def verify_summary(row, entry):
    check(row["name"] == entry["name"] and row["in_time"] == entry["within_budget"]
          and row["elapsed_ns"] == entry.get("elapsed_ns") and row["peak_mib"] == entry.get("peak_mib")
          and row["pass_95"] is None and row["error"] == entry["error"], "Wrong trial")
    if entry["error"] is not None:
        check(not row["branches"] and not row["in_time"], "Missing trial must stay unscored")
        return
    response = entry["response"]
    check(row["delivery"] == entry["receipt"] and row["arm"] == response["arm"]
          and row["cap"] == response["cap"] and row["by_edits"] == response["proposed"]["by_edits"]
          and set(row["branches"]) == set(BRANCHES), "Delivery mismatch")
    for label, result in row["branches"].items():
        measured = response["audits"][label]
        scored = measured["report"]
        bound = response["ceiling"][label]
        check(result["bound"] == bound and result["score_matched"] is measured["exact"], "Bound mismatch")
        if scored is None:
            unused = label.endswith("entrants") and row["arm"]["treatment"] != "pair"
            check(result["status"] == ("not_applicable" if unused else measured["status"])
                  and "K" not in result and "service" not in result, "No plan must remain distinct")
            continue
        check(result["status"] == measured["status"] and
              result["plan"] == digest(response["proposed"][label]["plan"]) and
              result["absolute_K_exact"] == (bound["total"] == result["K"]), "Witness mismatch")
        check(all(result[k] == v for k, v in scored.items() if k in result), "Outcome mismatch")
        check(all(row[k] == result[k] for k in ("N", "affected", "new_N")) and
              result["K"] == result["N"] - result["new_N"] - result["affected"]
              - result["newly_unserved"] + result["recovered"] + result["new_K"] and
              result["hard_violations"] == 0 and
              result["student"]["paired"] == result["incumbent_K"] and
              result["instructor"]["paired"] == 11, "Population changed")
        for key, num, den in (("overall", "K", "N"), ("recovery", "recovered", "affected"),
                              ("newcomers", "new_K", "new_N")):
            check(result[key] is trial_gate(result[num], result[den]), "Threshold mismatch")
        limit = result["edited"] <= row["cap"]
        check(limit == result["within_edits"] and (limit or not label.startswith("capped")) and
              result["service"] == (row["in_time"] and limit and result["overall"] and
                                    result["recovery"] is not False and result["newly_unserved"] == 0),
              "Inconsistent change limit or service")


def sealed(packet, data):
    check(digest(data) == packet["archive"] == EVIDENCE and digest(packet) == EFFECTS and
          packet["evidence_type"] == "synthetic" and packet["pass_95"] is None, "Wrong evidence version")
    for row, entry in zip(packet["rows"], data["results"], strict=True):
        verify_summary(row, entry)
    return packet["rows"]


def write(packet, data, path=INDEX):
    sealed(packet, data)
    raw = encode(packet)
    check(len(raw) < LIMIT, "Oversized effects")
    if path.exists():
        check(load(path) == packet, "Refusing to overwrite a different set of effects")
    else:
        save(path, dict(sha256=EFFECTS, evidence_sha256=EVIDENCE, evidence_type="synthetic", pass_95=None,
                        json_zlib_base64=b64encode(zlib.compress(raw, 9)).decode("ascii")))


def load(path=INDEX):
    check(path.stat().st_size < LIMIT, "Oversized envelope")
    packet = read(path)
    check(packet["sha256"] == EFFECTS and packet["evidence_sha256"] == EVIDENCE and
          packet["evidence_type"] == "synthetic" and packet["pass_95"] is None, "Wrong wrapper")
    codec = zlib.decompressobj()
    raw = codec.decompress(b64decode(packet["json_zlib_base64"], validate=True), LIMIT)
    check(codec.eof and not codec.unconsumed_tail and not codec.unused_data and len(raw) < LIMIT,
          "Damaged aggregate")
    values = json.loads(raw)
    check(encode(values) == raw and digest(values) == EFFECTS, "Wrong aggregate")
    return values


def progress_rows():
    for r in sealed(load(), open_archive()):
        a = r["arm"]
        b = r["branches"].get("unrestricted", {})
        obj = r["branches"].get("capped", {})
        cov = {k: b.get(k) for k in ("overall", "recovery", "newcomers", "new_N", "new_K",
               "incumbent_K", "edited", "within_edits", "service", "added", "additional_duty_minutes",
               "open_count", "candidate_sections", "teachers_used", "missed_groups", "required",
               "required_met", "first_choices", "approved_alternatives", "spillover", "staff_spillover",
               "absolute_K_exact", "newly_saved", "lost_again")}
        cov.update(cap=r["cap"], capped_status=obj.get("status"), capped_K=obj.get("K"),
                   raw_recovered=b.get("recovered"), within_budget=r["in_time"], peak_mib=r["peak_mib"],
                   required_unit=r["required"], scenario=r["name"], scope="unrestricted_incumbent_first")
        status = ("not_evaluated" if not b else "timeout" if not r["in_time"] else
                  "observed_only" if b["service"] else "below_threshold")
        yield dict(school_id="contingency.example", term="2026-fall", scenario_id=a["unit"],
                   run_id=f'{NAME}.{a["treatment"]}.{a["capacity"]}', evidence_type="synthetic",
                   coverage=cov, N=r["N"], K=b.get("K"), hard_violations=b.get("hard_violations"),
                   pass_95=None, student_load_p95=b.get("student", {}).get("p95"),
                   instructor_load_p95=b.get("instructor", {}).get("p95"), affected=r["affected"],
                   recovered=b.get("recovered") if r["in_time"] else (0 if b else None),
                   newly_unserved=b.get("newly_unserved"),
                   runtime_s=r["elapsed_ns"]/1e9 if r["elapsed_ns"] else None, status=status,
                   blocker="synthetic_repair_only", artifact_path="university/relief/evidence.json")


def main():
    from .findings import render
    from .reconstruction import analyze
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Recreate the published summary and tables")
    parser.add_argument("--replay", action="store_true", help="Reconstruct effects from every assignment")
    parser.add_argument("--details", type=Path, help="Reconstruct and expand to a new local folder")
    args = parser.parse_args()
    data = open_archive()
    if args.replay or args.details or args.rebuild:
        packet = dict(archive=digest(data), evidence_type="synthetic", pass_95=None,
                      rows=analyze(data, args.details))
        rows = sealed(packet, data)
        if args.rebuild:
            write(packet, data)
            TABLE.write_text(render(rows), encoding="utf8", newline="\n")
        if args.details:
            save(args.details / "summary.json", packet, pretty=True)
    rows = sealed(load(), data)
    check(render(rows) == TABLE.read_text("utf8"), "Stale table")
    print(NAME, len(rows), EFFECTS)


if __name__ == "__main__":
    main()
