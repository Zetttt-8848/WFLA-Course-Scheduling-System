"""Human-readable, paired end-to-end and cold-replay timings."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import online_study as study
from .oracle import require
from .study import read

TABLE = Path(__file__).with_name("ONLINE.md")


def table(archive):
    study.validate(archive)
    lines = [
        "# A clock that starts when the emergency is disclosed", "",
        "Eight synthetic incidents. Each algorithm gets one attempt. A/B observations reuse the same "
        "school size, roster, dated commitments and withdrawals. The local delivery target is 20 seconds. "
        "These are development measurements on a shared host. Other background processes and "
        "variable machine load can affect timings. The table cannot establish a general speedup. "
        "No real university is evaluated.", "",
        "**A** reconstructs the whole incident from scratch. **B** prepares indexes without seeing an incident "
        "and repairs the affected appointments against the intact roster. Both must produce a complete "
        "timetable, an identity-level impact report and an independent full check. Only then does the "
        "delivery clock stop. The additional cold replay begins afterward.", "",
        "## Service and exact resource ceilings", "",
        "One block loses one room and its instructor, affecting two sections. Two blocks lose two rooms "
        "and two instructors. They have to share one authorized standby pair. The upper bound enumerates "
        "the remaining room and faculty combinations while relaxing selected additional constraints. "
        "A verified solution attaining that upper bound proves the count is sharp for frozen courses, "
        "meetings and the specified commitments.", "",
        "| N | Blocks | Mode | Full rosters K | Affected | Ceiling | Restored offline | By 20 s | "
        "Intact lost | Section edits / limit | Instructors changed | Violations | Seconds | Local target |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    rows = list(archive["results"].values())

    def line(*values):
        def fmt(value):
            if value is None:
                return "–"
            return f"{value:.3f}" if isinstance(value, float) else str(value)
        lines.append("| " + " | ".join(map(fmt, values)) + " |")

    for r in rows:
        s = r["result"]
        mode = "A" if r["method"] == "rebuild" else "B"
        require(s["N"] == r["N"] and s["affected"] == r["evidence"]["affected"] and
                s["recovery_ceiling"] == r["evidence"]["upper"]["recovery_upper"] and
                s["limit_s"] == 20, "Wrong denominator or threshold")
        edits = str(s["changed_sections"]) + " / " + str(s["edit_ceiling"]) if s["K"] is not None else None
        line(s["N"], r["exposure"], mode, s["K"], s["affected"], s["recovery_ceiling"],
             s["recovered_offline"], s["recovered_by_deadline"], s["intact_lost"], edits,
             s["instructors_changed"], s["hard_violations"], r["timing"]["total_s"],
             "yes" if s["local_service"] else "no")
    lines += [
        "", "The joint local target requires at least 95% overall and among affected students, "
        "zero hard errors, no loss of intact registrations, edits to at most 20% of sections, delivery by "
        "the deadline and peak process memory within 1,152 MiB. A late full roster contributes zero "
        "on-time recoveries. A dash indicates missing evidence.", "",
        "## Delivery breakdown", "",
        "All times are seconds, rounded for display. Preparation excludes input generation. The independent "
        "audit is included in the solve-and-check interval. Effects and serialization complete the delivery "
        "interval. Preparation, generation and the last three cold-replay columns are separate. The full "
        "cold replay additionally recomputes the report, optimistic ceiling and identity digests.", "",
        "| N | Blocks | Mode | Generation | Prepare | Detect | Solve and check | Of which audit | Effects | "
        "Serialize | Delivery | Peak MiB | Cold impact | Cold audit | Cold total |",
        "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        t, x, c = r["timing"], r["trace"], r["cold"]
        line(r["N"], r["exposure"], "A" if r["method"] == "rebuild" else "B",
             t["generation_s"], t["preparation_s"], x["detection_s"], t["solve_and_check_s"],
             x["audit_s"], t["effects_s"], t["serialization_s"], t["total_s"], r["peak_mib"],
             c["impact_s"], c["full_audit_s"], c["total_s"])
    lines += [
        "", "The full records retain event construction times, operating environment, solver traces, "
        "every changed appointment, complete victim lists, identity hashes and the exact reconstruction "
        "instructions for each serialized roster.", "",
        "[Protocol](online-protocol.json) · [Records](online-results.json) · [Reproduction](REPLAY.md)", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("export", "verify"))
    cli.add_argument("--archive", type=Path, default=study.ARCHIVE)
    cli.add_argument("--table", type=Path, default=TABLE)
    args = cli.parse_args()
    data = table(read(args.archive))
    if args.operation == "export":
        with args.table.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(data)
    require(args.table.read_text("utf8") == data, "Online incident table differs")
    print("Online report matches the complete archive.")
