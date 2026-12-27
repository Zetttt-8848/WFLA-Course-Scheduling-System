"""Reconcile the second development release against the untouched first projection."""
from __future__ import annotations

import argparse
from math import ceil
from .audit import ensure, fingerprint
from .release import BANDS, cuts, index, load as first_release
from .resolve import ARCHIVE, HERE, SCOPES, SPEC, read, validate

DOCUMENT = HERE/"BOUNDS.md"
OBSERVED = "bdc7bc4f8147387a408ce64f7098d0c29627c2cd30e608abb81f69cb2fa7f0b7"


def confirm(data):
    validate(data)
    for row in data["results"]:
        if row["error"]:
            continue
        top = row["result"]
        if "result" not in top:
            continue
        v = top["result"]
        counts = data["graphs"][row["case"]["scope"]]
        n = row["case"]["slots"]
        t, u = divmod(counts["registrations"],n)
        ensure(1 <= v["occupied"] == sum(x>0 for x in v["simultaneous"]) <= n
               and all(type(a) is int and type(b) is int and a >= b >= 0 and (a>0) == (b>0)
                       for a,b in zip(v["occupancy"],v["simultaneous"],strict=True))
               and top["arithmetic"]["peak"] >= ceil(counts["registrations"]/n)
               and top["arithmetic"]["dispersion"] == n*t*t + u*(2*t+1),
               "Simultaneous occupancy fails")
        for name,group in (("by_load",BANDS),("by_level",counts["levels"]),
                           ("by_level_load",[l+"/"+b for l in counts["levels"] for b in BANDS])):
            ensure(set(v[name]) == set(group), "Missing group")
            for metric in ("people","registrations","affected","weighted","gained","lost","clean"):
                ensure(sum(x[metric] for x in v[name].values()) == v["totals"][metric],
                       "Classes or enrollments lost")
            for cell in v[name].values():
                ensure(cell["people"] == cell["clean"] + cell["affected"]
                       and 0 <= cell["lost"] <= cell["affected"] <= cell["weighted"]
                       and 0 <= cell["gained"] <= cell["clean"], "Inconsistent margin")
        for level,k in counts["levels"].items():
            ensure(v["by_level"][level]["people"] == k, "Level sizes changed")
        for level in counts["levels"]:
            for metric in ("people","registrations","affected","weighted","gained","lost","clean"):
                ensure(sum(v["by_level_load"][level+"/"+b][metric] for b in BANDS) ==
                       v["by_level"][level][metric], "Level margin differs")
                for b in BANDS:
                    ensure(sum(v["by_level_load"][l+"/"+b][metric] for l in counts["levels"])
                           == v["by_load"][b][metric], "Registration count margin differs")
        totals = v["totals"]
        init, done = top["initial"], top["repaired"]
        changes = top["repair"]
        ensure(init["affected"] - totals["gained"] + totals["lost"] == totals["affected"]
               and done["affected"] == totals["affected"]
               and done["weighted"] == totals["weighted"]
               and done["edges"] == changes["final_edges"]
               and init["edges"] == changes["initial_edges"]
               and done["peak"] >= v["peak"] >= top["arithmetic"]["peak"]
               and done["dispersion"] >= v["dispersion"] >= top["arithmetic"]["dispersion"]
               and changes["core"]+changes["peeled"] == counts["classes"], "Unmatched repairs")
        if top["status"] == "unresolved":
            ensure(done["assignment_digest"] == v["assignment_digest"] and top["balance"] is None,
                   "Unresolved attempt replaced")
    return data


def load():
    result = read(ARCHIVE)
    ensure(fingerprint(result) == OBSERVED, "Different second release")
    return confirm(result)


def progress_rows():
    data = load()
    for row in data["results"]:
        case, result = row["case"], row.get("result",{})
        scope, n = case["scope"], case["slots"]
        c = dict(**data["graphs"][scope], scope=scope, slots=n, in_time=row["in_time"],
                 peak_mib=row.get("peak_mib"), attempt=row["error"] or result.get("status","clique"))
        status = "not_evaluable" if row["error"] else "observed_only" if row["in_time"] else "budget_exceeded"
        if not row["error"]:
            if n is None:
                c.update(clique=result["certificate"]["size"], explored=result["search"]["expanded"],
                         checked_edges=result["certificate"]["covered_edges"])
            else:
                c["clique"] = result["clique"]
                if "result" in result:
                    v = result["result"]
                    c.update(initial_edges=result["initial"]["edges"], edges_remaining=v["edges"],
                             classmates_affected=v["totals"]["affected"], gained=v["totals"]["gained"],
                             lost=v["totals"]["lost"], peak=v["peak"], floor=result["arithmetic"]["peak"],
                             occupied=v["occupied"], dispersion_exact=result["dispersion_exact"])
        yield dict(school_id="cornell.edu",term="2019-fall",scenario_id=f"recorded_baskets_{scope}_{n or 'bound'}",
                   run_id=SPEC["id"]+(".peel" if n else ".clique"),evidence_type="public_simulation",
                   N=None,K=None,pass_95=None,hard_violations=None,coverage=c,
                   runtime_s=row["elapsed_ns"]/1e9 if "elapsed_ns" in row else None,status=status,
                   blocker="one_slot_per_class_no_original_requests_or_appointment_permissions",
                   artifact_path="university/ithaca/refinement.json")


def limits(data,scope):
    old, _ = first_release()
    lo,hi = cuts(old,scope)
    for row in data["results"]:
        if row["case"]["scope"] != scope or row["error"] or not row["in_time"]:
            continue
        r = row["result"]
        if row["case"]["slots"] is None:
            lo = max(lo,r["certificate"]["size"])
        elif r["status"] == "clear":
            hi = min(hi,r["result"]["occupied"])
    ensure(lo<=hi,"Inconsistent interval")
    return lo,hi

def report(data):
    old,_ = first_release()
    reference = index(old)
    joint = limits(data,"joint")
    smaller = limits(data,"bracket")
    doc = ["# Cornell · When is an extra slot enough?", "",
           f"On the **joint graph**, the best checked interval for the minimum slot count moves from "
           f"24–33 to **{joint[0]}–{joint[1]}**. On the **undergraduate-coded group** alone it stays "
           f"at **{smaller[0]}–{smaller[1]}**. Each lower endpoint is witnessed by a clique of "
           "mutually conflicting classes. Each upper endpoint is backed by one complete assignment "
           "with a fresh registration-by-registration audit. Failed attempts below that number leave a gap.", "",
           "本研究把每个登记节点放进一个等长时段。联合图保留两档登记，第二张图仅含本科编码档，"
           "也包括学士前继续教育。各次重排保留相应范围内的全部人员及登记关系。没有真实选课请求、课程完整时长、"
           "师资、场地或转场信息，因此表内人数与峰值不能用作校级 95% 验收或教室需求。", "",
           "[First 72 measurements](RESULTS.md) · [Second registration](resolution.json) · "
           "[Algorithms](RESOLUTION.md) · [Aggregate evidence](refinement.json) · "
           "[Historical coverage](../provenance/cornell_enrollment/)", ""]
    say = doc.append
    row, = (r for r in data["results"] if r["case"] == dict(scope="bracket",slots=21))
    mark = row["result"]
    beginning, end = mark["initial"], mark["result"]
    change = end["totals"]
    control = reference["bracket","free","saturation",None]["result"]
    ensure(control["slots"] == 21 and not control["edges"], "Check the prior clear schedule")
    say("### Fewer conflicting pairs can hurt more people")
    say("")
    say(f'At 21 slots on the smaller graph, the search reduces the number of conflicting class pairs '
        f'from {beginning["edges"]} to {end["edges"]}. The number of people with a clash rises from '
        f'{beginning["affected"]} to {change["affected"]}. Of the same people, {change["gained"]} regain '
        f'a clear basket and {change["lost"]} lose one. Different pairs have different numbers of '
        'registrants. A separate saturation ordering in the first grid already separated everybody '
        'using 21 slots. That verified result stands. The new search fails to recover it even at 24. '
        'A schedule with unresolved clashes is a diagnostic, never a proposed timetable.')
    say("")
    say("The first grid uses an older search with a different objective. A dash in its comparison "
        "column means there was no people-first run at that exact fixed budget. Free colorings are "
        "listed separately in [the original report](RESULTS.md).")
    say("")

    def line(*cells):
        say("| " + " | ".join(f"{x:,}" if type(x) is int else str(x) if x is not None else "—"
                               for x in cells) + " |")

    for scope,title in zip(SCOPES,("Joint enrollment graph","Undergraduate-coded group"),strict=True):
        values = [r for r in data["results"] if r["case"]["scope"] == scope]
        stats = data["graphs"][scope]
        say("## "+title)
        say("")
        say(f'{stats["people"]:,} people · {stats["classes"]:,} class nodes · '
            f'{stats["registrations"]:,} registrations · {stats["edges"]:,} shared-student class pairs.')
        say("")
        node = values[0]
        if not node["error"]:
            cert, search = node["result"]["certificate"], node["result"]["search"]
            say(f'The {cert["size"]}-class clique has {cert["covered_edges"]} checked edges. '
                f'The bounded search expanded {search["expanded"]:,} branches in '
                f'{node["elapsed_ns"]/1e9:.3f} seconds. '
                f'Run status is **{search["cutoff"] or "exhausted"}**.')
        else:
            say(f'Clique attempt failed ({node["error"]}).')
        say("")
        say("The unweighted search tries to separate conflicting class pairs. "
            "Gains and losses are paired against the starting proposal at that same budget. "
            "A person with several clashes counts once in the affected column. "
            "Weighted pairs count every simultaneous pair for each person. "
            "The first grid column reports affected people under its people-first rule where available. "
            "There is no pairing of individuals across experiments.")
        say("")
        line("Slots","Initial clashes","Final clashes","People affected","Weighted pairs","Gained","Lost",
             "First grid","Moves","Stop","s","On time")
        line(*(["---:"]*9+["---","---:","---"]))
        successes = []
        for row in values[1:]:
            k = row["case"]["slots"]
            prior = reference.get((scope,"limited","people",k),{}).get("result",{}).get("totals",{})
            record = row.get("result",{})
            v = record.get("result",{})
            pop = v.get("totals",{})
            repair = record.get("repair",{})
            line(k,record.get("initial",{}).get("edges"),v.get("edges"),pop.get("affected"),pop.get("weighted"),
                 pop.get("gained"),pop.get("lost"),prior.get("affected"),repair.get("moves"),
                 row["error"] or repair.get("stop",record.get("status")),
                 f'{row["elapsed_ns"]/1e9:.3f}' if "elapsed_ns" in row else None,
                 "yes" if row["in_time"] else "no")
            if record.get("status") == "clear":
                successes.append(record)
        say("")
        say("### Peak simultaneous registrations in the clear projections")
        say("")
        say("Slots are interchangeable. The load is the number of registrations in one slot. "
            "A proper coloring ensures that each person contributes at most one to a slot. "
            "The number of concurrent classes is shown independently. Balancing registrations alone "
            "can increase demand for many small rooms. A zero gap against the arithmetic floor establishes "
            "the lowest possible peak for this projection. Only a zero squared gap proves even spacing "
            "to within one registration per slot.")
        say("")
        line("Slots","Before balance","Final peak","Peak floor","Peak gap","Squared gap",
             "Concurrent classes, max","Moves","Swaps","Stop")
        line(*(["---:"]*9+["---"]))
        for record in successes:
            v = record["result"]
            b = record["balance"]
            floor = record["arithmetic"]
            line(v["slots"],record["repaired"]["peak"],v["peak"],floor["peak"],v["peak"]-floor["peak"],
                 v["dispersion"]-floor["dispersion"],max(v["simultaneous"]),b["moves"],b["swaps"],b["stop"])
        say("")
    n = sum(r["in_time"] for r in data["results"])
    peak = max(r.get("peak_mib") or 0 for r in data["results"])
    say("## Verification")
    say("")
    say(f"{n} of {len(data['results'])} attempts were delivered within the prescribed 120 seconds "
        f"and 1,024 MiB. The observed process high-water mark was {peak:.2f} MiB. "
        "A stop marked wall records the last completed iteration before reserving time for delivery. "
        "A move limit or wall stop does not prove infeasibility. The clock includes final checks, "
        "with data acquisition and common graph preparation listed separately in the archive.")
    say("")
    say("Use `python -m university.ithaca.second` to verify both aggregate releases and this report. "
        "Use `python -m university.ithaca.resolve replay` for a fresh reconstruction from the public source. "
        "It verifies each clique and assignment individually and matches delivery receipts without "
        "replacing the original wall times. Different hosts can reach different stopping steps.")
    say("")
    return "\n".join(doc)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--build",action="store_true")
    args = cli.parse_args()
    data = load()
    text = report(data)
    if args.build:
        DOCUMENT.write_text(text,encoding="utf8",newline="\n")
    ensure(DOCUMENT.read_text("utf8")==text, "Projection report differs")
    print(SPEC["id"],len(data["results"]),OBSERVED)


if __name__ == "__main__":
    main()
