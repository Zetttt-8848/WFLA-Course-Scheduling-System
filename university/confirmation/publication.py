"""Release and reconstruct only the fixed, simulated 100-person trial.

The published envelope is never accepted as a source for a university study.
No institutional records or trust material can be supplied to this exporter.
"""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
import json
from pathlib import Path
import zlib

from ..campus.protocol import digest
from ..campus.runner import read, save
from ..campus.schema import check
from .registration import ACTIONS, UNITS, REPAIRS

HERE = Path(__file__).parent
ARCHIVE = HERE / "exercise.json"
TABLE = HERE / "EXERCISE.md"
SAMPLE = "teaching-week-two-100"
BUNDLE = "87639e556fdcace11f7e829678f15df411f565422ca319445bfef5019a796ad8"
REPORT = "685a862889f68b904728ea444ae5a0f9d9c4cbb5b4ce9c81ca58588470684c11"
KEYS = ("doc", "recipes", "study", "trust", "receipts", "trial")
LIMIT = 2_500_000


def exercise(bundle, report):
    check(set(bundle) == set(KEYS) and digest(bundle) == BUNDLE, "Not the fixed synthetic exercise")
    check(bundle["study"]["channel"] == "rehearsal" and report["run_id"] == SAMPLE and
          report["school_id"] == "contingency.example" and report["evidence_type"] == "synthetic" and
          report["pass_95"] is None and digest(report) == REPORT, "Different rehearsal report")
    expected = [(unit,a) for unit in UNITS for a in (ACTIONS if unit == "normal" else REPAIRS)]
    check([(r["scenario_id"],r["arm"]) for r in report["arms"]] == expected, "Missing exercise arm")
    check(report["required"] == report["unverified"] == list(UNITS[:-1]), "Invented formal result")
    check(digest(bundle["trial"]) == report["trial"], "Unrelated rehearsal")
    check({r["scenario_id"]:r for r in report["arms"] if r["nominated"]} == report["choices"],
          "Nominated actions changed")
    for entry in report["arms"]:
        check(entry["pass_95"] is None and entry["hard_violations"] == 0,
              "Invalid rehearsal assignment")
        if entry["scenario_id"] != "normal":
            check(entry["incumbent_K"] + entry["new_K"] == entry["K"] and
                  entry["incumbent_N"] + entry["new_N"] == entry["N"], "Cohort mismatch")
            check(entry["affected"] == len(set(entry["affected_ids"])) and
                  entry["raw_recovered"] == len(set(entry["recovered_ids"])) and
                  set(entry["recovered_ids"]) <= set(entry["affected_ids"]), "Bad recovery counts")
    return report


def export(source, target):
    from .replay import adjudicate
    bundle = {key:read(source / (key + ".json")) for key in KEYS}
    report = exercise(bundle, read(source / "report.json"))
    for index, action in enumerate(bundle["trial"]["actions"], 1):
        original = read(source / "actions" / f"{index:02}.json")
        check(digest(original) == digest(action), "Mismatched action checkpoint")
    check(digest(adjudicate(**bundle)) == REPORT, "Independent replay differs")
    raw = json.dumps([bundle, report], ensure_ascii=False, separators=(",",":"), allow_nan=False).encode()
    check(len(raw) < LIMIT, "Oversized exercise")
    body = dict(study=SAMPLE, evidence_type="synthetic", pass_95=None,
                sha256=BUNDLE, report_sha256=REPORT, size=len(raw),
                json_zlib_base64=b64encode(zlib.compress(raw, 9)).decode("ascii"))
    with target.open("x", encoding="ascii", newline="\n") as stream:
        json.dump(body, stream, separators=(",",":"))
        stream.write("\n")


def contents(path=ARCHIVE, *, full=False):
    check(path.stat().st_size <= LIMIT, "Oversized package")
    body = read(path)
    check(body["study"] == SAMPLE and body["evidence_type"] == "synthetic" and
          body["pass_95"] is None and body["sha256"] == BUNDLE and body["report_sha256"] == REPORT
          and type(body["size"]) is int and 0 < body["size"] < LIMIT, "Invalid rehearsal label")
    engine = zlib.decompressobj()
    raw = engine.decompress(b64decode(body["json_zlib_base64"], validate=True), LIMIT)
    check(engine.eof and not engine.unconsumed_tail and not engine.unused_data and
          len(raw) == body["size"], "Invalid compressed rehearsal")
    bundle, report = json.loads(raw)
    exercise(bundle, report)
    if full:
        from .replay import adjudicate
        check(digest(adjudicate(**bundle)) == REPORT, "Independent replay differs")
    return bundle, report


def expand(bundle, report, directory):
    exercise(bundle, report)
    directory.mkdir(exist_ok=False, parents=True)
    for field, item in dict(bundle, report=report).items():
        save(directory / (field + ".json"), item)
    for i, record in enumerate(bundle["trial"]["actions"], 1):
        save(directory / "actions" / f"{i:02d}.json", record)


def progress_rows():
    _, report = contents()
    keep = ("nominated","required_unit","threshold_met","within_budget","within_memory",
            "affected","raw_recovered","recovery_rate","victim_threshold","recovery_ok",
            "incumbent_N","incumbent_K","new_N","new_K","changed_sections","within_change_limit",
            "previously_unaffected_students_changed","previously_unaffected_instructors_changed",
            "worst","groups_below","required","required_met","choice_total","first_choices",
            "approved_alternatives","open_count","candidate_sections","teachers_used",
            "limit_s","memory_mib")
    for arm in report["arms"]:
        coverage = {k:arm.get(k) for k in keep}
        yield dict(school_id=report["school_id"], term=report["term"], evidence_type="synthetic",
                   run_id=SAMPLE+"."+arm["arm"], pass_95=None, coverage=coverage,
                   blocker="synthetic_rehearsal_only", artifact_path="university/confirmation/exercise.json",
                   **{k:arm[k] for k in ("scenario_id","N","K","hard_violations","status",
                                           "student_load_p95","instructor_load_p95","affected",
                                           "recovered","newly_unserved","runtime_s")})


def main():
    from .exercise_table import table
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, help="Original local directory with the fixed digest")
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--expand", type=Path, help="Write the complete trial to an empty location")
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.release:
        export(args.release, args.archive)
    bundle, report = contents(args.archive, full=True)
    if args.expand:
        expand(bundle, report, args.expand)
    text = table(bundle, report)
    if args.build:
        TABLE.write_text(text, encoding="utf8", newline="\n")
    check(TABLE.read_text("utf8") == text, "Stale rehearsal report")
    print(SAMPLE, len(report["arms"]), REPORT)


if __name__ == "__main__":
    main()
