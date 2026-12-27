"""Public building-level comparison derived from the sealed physical witnesses."""
import argparse
from .calendar import HERE
from .ledger import summaries
from .run import inspect, require, RULE


def table(packet):
    lines = [
        "# Illinois classroom closures", "",
        "These hypothetical events use the published fall 2026 calendar. "
        "Each row closes one building for the entire term. A replacement must match the room type, "
        "be at least as large, and avoid every mapped time conflict. "
        "The figures describe scheduled room minutes. Student service, travel, equipment and approval remain unverified.", "",
        "A dash means no posted minutes in scope or a missed deadline, as indicated by the status. "
        "Unresolved rows have a known room but insufficient date information. "
        "The separate upper bound lets each block choose a destination in isolation. Joint demand can make it unattainable. "
        "Every move within the closed building and every no-action comparison retains zero minutes.", "",
        "| Closed building | Unresolved rows | Affected min | Retained within budget | Affected 100–399 | Retained 100–399 | Upper bound for all min | Search s | Local replay |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    late = []
    for r in summaries(packet, RULE["id"]):
        if r["policy"]!="campus" or not r["scenario"].startswith("building/"):
            continue
        name = r["scenario"].split("/",1)[1].replace("|",r"\|")
        def count(k):
            return f"{r[k]:,}" if r["affected_min"] and r[k] is not None else "—"
        state = "No dated occupancy" if not r["affected_min"] else {
            "DIRECT":"Direct assignment", "INCUMBENT":"Feasible", "OPTIMAL":"Solver optimal"
        }.get(r["state"],"Cutoff")
        if not r["within_limits"]:
            state = "Over budget"
            late.append((name,r["retained_min"],r["retained_ug_min"]))
        fields = ("affected_min","delivered_min","affected_ug_min","delivered_ug_min","bound_min")
        lines.append("| "+" | ".join([name,str(r["unresolved_rows"]),*map(count,fields),
                                       f"{r['search_s']:.4f}",state])+" |")
    lines += ["","## Late candidates","","Retained for diagnosis only. Each exceeded the 10-second search budget. "
              "All rows remain in the study.", ""]
    for name,total,ug in late:
        lines.append(f"- {name} returned {total:,} room minutes, including {ug:,} for courses numbered 100–399.")
    lines += ["","[Data, timing rules and reproduction](README.md) · [Machine-readable results](results.json)", ""]
    return "\n".join(lines)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",action="store_true")
    text = table(inspect())
    path = HERE/"BUILDINGS.md"
    if parser.parse_args().build:
        path.write_text(text,encoding="utf8",newline="\n")
    require(path.read_text("utf8")==text,"Building report out of date")
