"""Deadline-aware comparisons of both published closure experiments."""
import argparse
from .calendar import HERE
from .audit import require
from .ledger import as_row, summaries
from .paired import FOLLOW, OUTPUT, verify
from .run import digest, inspect

RELEASE = "7c06e3fada18c595c3cf1ca5eae5abc53dbccb473a817227216caa9e70922c9d"


def reviewed(path=OUTPUT, *, full=False):
    data = verify(path, full=full)
    require(digest(data) == RELEASE, "Different paired experiment")
    return data


def progress_rows():
    for item in summaries(reviewed(), FOLLOW["id"]):
        yield as_row(item, "university/champaign/paired-results.json")


def table(first, second):
    def rows(archive):
        for item in summaries(archive, "pair"):
            if item["scenario"].startswith("building/") and item["policy"] == "campus":
                yield item
    g = second["paired"]["building/campus"]
    lines = [
        "# Can a different search finish before the deadline?", "",
        "For each row, close one building and search the same list of alternative classrooms. "
        "A move preserves the original dates, times, room type and at least the posted capacity. "
        "This measures room minutes in a partial public calendar. It has no student denominator.", "",
        f"Across {g['pairs']} independent building closures, the number of late results fell from "
        f"{g['v1_late']} to {g['v2_late']}. On-time minutes rose from {g['v1_on_time_total']:,} "
        f"to {g['v2_on_time_total']:,}. When both versions include late candidates, "
        f"the difference is {g['total_delta']:,} minutes. Version 2 searched longer in {g['longer']} rows. "
        "These timings are single observations on a shared computer.", "",
        "Blank exposure means no dated occupancy in scope. The 100–399 column measures time for those "
        "course numbers, with simultaneous postings counted once. Excess places are summed positive "
        "differences in published room size per move. They confer no enrollment rights. "
        "An open cost bound leaves the final tie-break unresolved. Search has a 10-second limit, "
        "with 30 seconds allowed through replay.", "",
        "| Closed building | Affected min | v1 on time | v2 on time | v2 100–399 | v1 search s | v2 search s | Excess places Δ | v2 status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for a,b in zip(rows(first), rows(second), strict=True):
        require(a["scenario"] == b["scenario"], "Unpaired building name")
        name = a["scenario"].split("/", 1)[1].replace("|", r"\|")
        state = {"OPTIMAL": "Solver optimal", "DIRECT": "Direct", "INCUMBENT": "Open cost bound",
                 "BUDGET": "Cutoff"}[b["state"]]
        def number(row, key):
            if not row["affected_min"]:
                return "—"
            return f"{row[key]:,}" if row[key] is not None else "Late"
        change = b["excess_places"] - a["excess_places"]
        items = [name, number(a,"affected_min"), number(a,"delivered_min"),
                 number(b,"delivered_min"), number(b,"delivered_ug_min"),
                 f"{a['search_s']:.4f}", f"{b['search_s']:.4f}", f"{change:+,}" if b["affected_min"] else "—",
                 state if b["affected_min"] else "No dated occupancy"]
        lines.append("| " + " | ".join(items) + " |")
    lines += ["", "[Study and limitations](README.md) · [First search](BUILDINGS.md) · "
              "[Paired archive including every room and the extreme case](paired-results.json)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", action="store_true")
    report = table(inspect(), reviewed())
    target = HERE / "PAIRED.md"
    if ap.parse_args().build:
        target.write_text(report, encoding="utf8", newline="\n")
    require(report == target.read_text("utf8"), "Stale paired report")
