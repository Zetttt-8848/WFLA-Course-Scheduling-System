"""Compact readable scores and lossless physical timetables for independent replay."""
from __future__ import annotations

import argparse
from base64 import b64decode, b64encode
import gc
import json
from pathlib import Path
import zlib

from ..campus.protocol import digest, freeze
from . import placement_study as study
from .oracle import require
from .placements import METHODS, VERSION
from .study import read, store

HERE = Path(__file__).parent
ARCHIVE = HERE / "placement-results.json"
TABLE = HERE / "PLACEMENTS.md"
MAX_PACKET = 32 * 1024 * 1024


def pack(result):
    """Compress redundant per-user terminal lots while keeping raw scores visible."""
    body = {k: v for k, v in result.items() if k not in ("environment", "summary")}
    encoded = json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False,
                         separators=(",", ":")).encode("utf8")
    require(len(encoded) <= MAX_PACKET, "Oversize certificate")
    return dict(hash=digest(body), size=len(encoded), zlib=b64encode(zlib.compress(encoded, 9)).decode("ascii"))


def unpack(payload):
    proof = payload["proof"]
    require(type(proof["size"]) is int and 0 < proof["size"] <= MAX_PACKET,
            "Invalid certificate size")
    stream = zlib.decompressobj()
    content = stream.decompress(b64decode(proof["zlib"], validate=True), proof["size"] + 1)
    require(len(content) == proof["size"] and stream.eof and not stream.unused_data and
            not stream.unconsumed_tail, "Invalid certificate length")
    body = json.loads(content)
    require(digest(body) == proof["hash"] and "summary" not in body, "Corrupt physical certificate")
    return dict(body, summary=payload["result"])


def export(folder):
    registration = read(folder / "suite.json")
    require(registration == study.registration(), "Different placement registration")
    records = []
    for name, method in study.pairs():
        raw = read(folder / "records" / (name + "." + method + ".json"))
        records.append(dict(info=raw["info"], result=raw["result"]["summary"], proof=pack(raw["result"])))
    require([dict(info=r["info"], result=r["result"]) for r in records] == read(folder / "summary.json"),
            "Invalid summary")
    return dict(id=VERSION, registration=registration, oracle=read(folder / "oracle.json"),
                results=records, pass_95=None)


def validate(record):
    require(record["id"] == VERSION and record["pass_95"] is None and
            [(r["info"]["name"], r["info"]["method"]) for r in record["results"]] ==
            list(study.pairs()), "Unexpected experiment matrix")
    for x, y in zip(record["results"][::2], record["results"][1::2], strict=True):
        require({k: v for k, v in x["info"].items() if k != "method"} ==
                {k: v for k, v in y["info"].items() if k != "method"}, "Different paired inputs")
        for r in (x, y):
            h, s = r["info"], r["result"]
            require(s["pass_95"] is None and h["pass_95"] is None and h["category"] in
                    ("synthetic", "public_simulation"), "Unrecognized evidence")
            if s["K"] is None:
                continue
            require(0 <= s["K"] <= h["N"] and s["hard_violations"] == 0 and
                    s["raw_arithmetic"] == (100 * s["K"] >= 95 * h["N"]), "Incorrect totals")
            require(not s["protected"].get("protected_lost"), "Lost an intact incumbent")
            if s["incident"]:
                event = s["incident"]
                require(event["affected"] + event["intact"] == h["N"] and
                        event["recovered_offline"] + event["intact"] == s["K"] and
                        not event["newly_unserved"], "Incident roster drift")
        a, b = x["result"], y["result"]
        if a.get("complete_search") and b.get("complete_search"):
            require((a["K"], a["worst"], a["groups_below"], a["first_choices"]) ==
                    (b["K"], b["worst"], b["groups_below"], b["first_choices"]),
                    "Physical pooling changed a proven objective")


def _replay(case, records):
    m = freeze(case.doc, variant=case.variant)
    for method in METHODS:
        packet = next(records)
        require(study.header(case, method, m) == packet["info"], "Different roster or prior plan")
        study.verify(case, m, method, unpack(packet))
    print("Audited both methods", case.name, flush=True)


def replay(packet):
    validate(packet)
    require(packet["registration"] == study.registration() and packet["oracle"] == study.exhaustive(),
            "Physical model source or tiny exercise changed")
    records = iter(packet["results"])
    for case in study.public():
        _replay(case, records)
    for n in study.cases.SIZES:
        for shocks in study.cases.SHOCKS:
            _replay(study.synthetic(n, shocks), records)
            gc.collect()
    require(next(records, None) is None, "Extra trial")


def table(packet):
    validate(packet)
    lines = [
        "# Multiple rooms, instructors and linked courses",
        "",
        "**All inputs are synthetic or public simulations.** No row is a formal acceptance result. The two methods receive the same input and resources. Each cell showing A / B compares separate academic options (A) with shared academic options (B). A lecture, linked discussion and other required courses must fit simultaneously. Instructor qualifications, room availability, travel and reserved seats remain independent hard constraints.",
        "",
        "## Dated synthetic systems",
        "",
        "Each block contains 400 students in eight programs. Core and elective cohorts cross different program boundaries. One standby instructor and one relief hall are shared across blocks. An incident removes one or two occupied instructor and hall pairs midway through the four-week term. An intact student keeps the full registration. The paired time values below are solver seconds only.",
        "",
        "| N | Withdrawals | Sections | Physical options | Student options A / B | Flow arcs A / B | Complete A / B | Seconds A / B | Search A / B |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"
    ]
    pairs = list(zip(packet["results"][::2], packet["results"][1::2], strict=True))

    def value(x):
        return "—" if x is None else f"{x:,}" if isinstance(x, int) else str(x)

    def pair(a, b, field, digits=False):
        return " / ".join(f"{r[field]:.2f}" if digits and r.get(field) is not None
                          else value(r.get(field)) for r in (a, b))

    def line(*values):
        lines.append("| " + " | ".join(value(v) for v in values) + " |")

    for x, y in pairs:
        h, a, b = x["info"], x["result"], y["result"]
        if h["category"] == "synthetic":
            line(h["N"], h["name"].split("-")[-1], h["resources"]["sections"], h["physical_options"],
                 pair(a, b, "academic_options"), pair(a, b, "flow_arcs"), pair(a, b, "K"),
                 pair(a, b, "runtime_s", True), pair(a, b, "solver"))

    lines += ["", "### Emergency delivery", "",
              "The 20-second service test includes incident reconstruction, search, independent audit and effect accounting. An offline witness can arrive late. The last column also checks losses from the intact cohort, the 95% total and affected thresholds, memory and the 20% section-edit cap.",
              "",
              "| N | Withdrawals | Affected | Recovered offline A / B | By deadline A / B | Edits A / B | Total seconds A / B | Joint local test A / B |",
              "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for x, y in pairs:
        h, a, b = x["info"], x["result"], y["result"]
        if not a.get("incident"):
            continue
        s, t = a["incident"], b["incident"]
        line(h["N"], h["name"].split("-")[-1], s["affected"], pair(s, t, "recovered_offline"),
             pair(s, t, "recovered_by_deadline"), pair(s, t, "changed_sections"),
             pair(a, b, "submitted_s", True), " / ".join("yes" if r["all_service_tests"] else "no"
                                                         for r in (s, t)))

    lines += ["", "## Published reference exercises", "",
              "Nine UW–Madison FIG cases use the existing shared room roster and conditional reserve rules. Thirty USC ISE panels use the earlier zero-increment room menu, printed timing and assumed linked lecture–discussion authorizations. Each is a selected program exercise with a synthetic student ledger. Separate rows can share students or course sources. Their totals must never be combined. Staff assignments, incumbent packages and teaching times are protected. Existing adjacent walks cannot increase.",
              "",
              "| Registered case | N | Prior K | Physical options | Student options A / B | Complete A / B | Room changes A / B | Seconds A / B | Search A / B |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for x, y in pairs:
        h, a, b = x["info"], x["result"], y["result"]
        if h["category"] == "public_simulation":
            line(h["name"], h["N"], h["original_K"], h["physical_options"],
                 pair(a, b, "academic_options"), pair(a, b, "K"),
                 pair(a.get("protected", {}), b.get("protected", {}), "rooms_changed"),
                 pair(a, b, "runtime_s", True), pair(a, b, "solver"))
    lines += ["", "A dash marks an unavailable value. A bounded search that finds no witness does not prove infeasibility. All timing observations come from one host. [Protocol](placements-protocol.json) · [Certificates](placement-results.json) · [Reproduction](README.md)", ""]
    return "\n".join(lines)


def rows():
    record = read(ARCHIVE)
    validate(record)
    for item in record["results"]:
        h, result = item["info"], item["result"]
        incident = result.get("incident") or {}
        detail = {k: result.get(k) for k in ("solver", "stop_reason", "flow_arcs", "academic_options",
                                            "eligible_options", "groups_below", "worst",
                                            "protected", "raw_arithmetic", "submitted_s", "incident")}
        detail.update(original_K=h["original_K"], resources=h["resources"],
                      physical_options=h["physical_options"])
        status = result["completion_status"]
        if incident and not incident["all_service_tests"]:
            status = "recovery_failed"
        yield dict(school_id=h["school"], term="2026-fall", scenario_id="placements_" + h["name"],
                   run_id=VERSION + "." + h["method"], evidence_type=h["category"],
                   N=h["N"], K=result["K"], hard_violations=result["hard_violations"],
                   status=status, coverage=detail, pass_95=None, runtime_s=result.get("runtime_s"),
                   affected=incident.get("affected"), recovered=incident.get("recovered_by_deadline"),
                   newly_unserved=incident.get("newly_unserved"), blocker="conditional_physical_study_only",
                   artifact_path="university/coordination/placement-results.json")


progress_rows = rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("export", "verify"))
    cli.add_argument("--from-dir", type=Path)
    cli.add_argument("--archive", type=Path, default=ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    args = cli.parse_args()
    if args.operation == "export":
        if not args.from_dir:
            cli.error("--from-dir is required for export")
        data = export(args.from_dir)
        body = table(data)
        store(args.archive, data)
        with args.table.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(body)
    else:
        data = read(args.archive)
        require(table(data) == args.table.read_text("utf8"), "Physical summary table differs")
        replay(data)
