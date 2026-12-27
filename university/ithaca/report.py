"""Bilingual narrative and complete slot grid for the aggregate release."""
from .release import cuts, index, BANDS, LIMITS, SCOPES


def display(d):
    return f"{d:,}" if type(d) is int else d


def table(data, comparisons):
    values = index(data)
    out = []
    def p(*items):
        out.extend(items)
        out.append("")
    def row(*items):
        out.append("| " + " | ".join(str(display(d)) for d in items) + " |")
    def header(*items):
        row(*items)
        row("---", *(["---:"] * (len(items)-1)))
    def pick(scope, method, n):
        return values[scope, "limited", method, n]["result"]
    def loss(a):
        return f'{a["affected"]:,}/{a["people"]:,}'
    def rate(a):
        return f'{100*a["clean_share"]:.2f}%'
    p("# Cornell · Whose conflicts disappear?", "",
      "A development experiment with [actual Fall 2019 registrations](../provenance/cornell_enrollment/) "
      "and **hypothetical equal time slots**. No courses or registrations were dropped from the joint comparison. "
      "Each class node gets one slot. This is a lower-dimensional scheduling problem. "
      "The archive does not identify all unmet requests, class clocks, instructors, rooms or travel. "
      "It cannot establish a real university-wide completion rate.",
      "",
      "**At 20 slots, 123 people gain a clear schedule while 110 others lose one.** "
      "Counting people first instead of weighted overlaps reduces the number with clashes from 759 to 746. "
      "The number of colliding class pairs summed across people rises from 820 to 838. "
      "In the 8+ group, 224 of 1,849 people still have a collision (12.1%). Overall this is 746 of 22,051 (3.4%).",
      "",
      "康奈尔 2019 年秋季公开档案给出了实际登记关系。20 个时段是本实验的假设。"
      "按发生冲突的人数优先优化，仍有 746 人时间冲突。其中至少登记 8 个教学节点的人有 224 人，"
      "该组受影响比例约为总体的 3.6 倍。登记节点包含独立教学班，不能直接当作学分数或课程难度。"
      "未获配请求、资格、教师与空间均不在该档案内，真实全校验收仍留空。")
    p("[Method and proofs](README.md) · [Registered grid](protocol.json) · [All 72 measurements](evidence.json) · "
      "[Paired aggregate changes](paired.json) · [Independent checker](audit.py)")
    p("## How many abstract slots are needed?", "",
      "Every pair of classes in a verified clique shares at least one person. Each needs its own slot. "
      "An audited coloring is a constructive upper bound. The gap between the numbers is unresolved in this study. "
      "One ordering can use fewer slots while placing many more people in the busiest one.")
    header("Graph", "People", "Nodes", "Links", "Edges", "Weight-one edges", "Longest basket", "Lower ≤ slots ≤ upper")
    for scope in SCOPES:
        g = data["graphs"][scope]["counts"]
        lo,hi = cuts(data,scope)
        row(scope,*(g[key] for key in ("people","classes","registrations","edges","singletons","largest_basket")),
            f"{lo} ≤ slots ≤ {hi}")
    p("", "Joint covers every recorded person. Bracket drops other levels for a diagnosis of the same "
      "undergraduate-coded group, including pre-baccalaureate continuing education. "
      "Neither result identifies the real number of weekly time periods. "
      "[Historical clocks](../provenance/cornell_clocks/) have no authorized linkage to these anonymous nodes.")
    header("Scope", "Method", "Verified clique", "Distinct slots", "People with clashes", "Busiest slot", "Seconds", "Peak MiB")
    for trial in data["results"]:
        c, r = trial["case"], trial["result"]
        if c["role"] != "limited":
            row(c["scope"],c["role"]+" / "+c["method"],r.get("size","—"),r.get("slots","—"),
                r.get("totals",{}).get("affected","—"),r.get("peak","—"),
                f'{trial["elapsed_ns"]/1e9:.4f}',f'{trial["peak_mib"]:.2f}')
    p("", "**A search failure is not a lower bound.** At 40 slots both local searches leave one person with "
      "a clash in the joint problem. A different ordering separates everyone using 33. "
      "The two searches decline single-class moves that would make their objectives worse. "
      "They do not test all joint changes. The remaining conflict cannot prove a shortage of slots.")
    p("## How the objective changes who benefits", "",
      "Each table compares two descents from the same greedy start. A gain means a person with a clash "
      "in the pairs-first schedule has none in the people-first schedule. A loss is the reverse. "
      "Each person counts once. Equal totals can coexist with different beneficiaries.")
    for s in SCOPES:
        p("### " + ("All levels" if s=="joint" else "Undergraduate bracket only"))
        header("Slots","Greedy affected","Pairs first","People first","Gained","Lost","Pairs weighted",
               "People weighted","8+ affected / group","People floor","Weighted floor")
        for n in LIMITS:
            a,b,c = [pick(s,m,n) for m in ("greedy","pairs","people")]
            diff = comparisons["between_objectives"][f"{s}/{n}"]["any"]
            proof = [values[s,"bound",k,None]["result"]["bounds"][str(n)] for k in ("degree","enrollment")]
            row(n,a["totals"]["affected"], b["totals"]["affected"], c["totals"]["affected"],
                diff["gained"],diff["lost"],b["totals"]["weighted"],c["totals"]["weighted"],
                loss(c["by_load"]["8+"]),max(x["people"] for x in proof),max(x["weighted"] for x in proof))
        p("")
    p("The last two columns are **lower bounds** from long baskets and the two verified cliques. "
      "A zero lower bound leaves feasibility open. With 16 slots the longest baskets force at least three "
      "people to have clashes jointly. Clique membership strengthens the bound to five. "
      "The large gap to the observed 1,780 leaves room to investigate further.")
    p("## Who is missing from the smaller model?", "",
      "Only the 14,811 bracket-0 people are counted in both columns. The left solution still schedules all "
      "other levels. The right one omits them. Changes are paired on the exact same people. "
      "They can arise from changed search order and occupancy as well as shared classes.")
    header("Slots","Objective","Affected with other levels","Affected without","Gained by omission","Lost by omission")
    for n in LIMITS:
        for method in ("greedy","pairs","people"):
            d = comparisons["without_other_levels"][f"{method}/{n}"]["any"]
            row(n,method,*(d[k] for k in ("prior","after","gained","lost")))
    p("", "At 20 slots with the people objective, omission drops the affected count by 84. "
      "This combines 513 gains and 429 losses. Removing other people is **never** an eligible repair.")
    p("## Every fixed-budget result", "",
      "Clear means no two recorded nodes in a person's basket have the same slot. The percentages refer only "
      "to that condition. The columns for enrollment loads show affected people over group size. "
      "Distinct edges count each colliding class pair once, weighted edges count every affected pairing for "
      "every person. The recorded peak is simultaneous registrations, including conflicts.")
    for s in SCOPES:
        p("### " + ("Joint grid" if s == "joint" else "Diagnostic grid"))
        header("Slots","Method","Affected","Clear","Edges","Weighted","Peak","Sweeps","Seconds","Peak MiB")
        for n in LIMITS:
            for method in ("greedy","pairs","people"):
                t = values[s,"limited",method,n]
                r = t["result"]
                row(n,method,r["totals"]["affected"],rate(r["totals"]),r["edges"],r["totals"]["weighted"],
                    r["peak"],max(0,len(r.get("trace",[]))-1),f'{t["elapsed_ns"]/1e9:.4f}',f'{t["peak_mib"]:.2f}')
        p("")
        header("Slots","Method","1–3","4–5","6–7","8+","Bracket 0","Other levels","Gained vs greedy","Lost vs greedy")
        for n in LIMITS:
            for method in ("greedy","pairs","people"):
                r = pick(s,method,n)
                row(n,method,*(loss(r["by_load"][band]) for band in BANDS),loss(r["by_level"]["0"]),
                    loss(r["by_level"]["1"]) if "1" in r["by_level"] else "—",
                    *((r["totals"][key] if r["compared"] else "—") for key in ("gained","lost")))
        p("")
    host = data["host"]
    timings = data["sessions"][0]
    p("## Reproduce the comparison", "",
      f"Computed with Python {host['python']} on {host['system']} {host['os_release']}, "
      f"one worker on a shared {host['machine']} machine. Code revision `{host['commit']}`. "
      f"Successful download {timings['download_ns']/1e9:.3f} s, parsing {timings['parsing_ns']/1e9:.3f} s. "
      "An earlier connection closed during input retrieval, before any timed attempt. "
      "The same checkpoint was resumed. Every recorded trial finished inside the registered budget. "
      "The slowest method took " + f"{max(x['elapsed_ns'] for x in data['results'])/1e9:.3f} s. "
      "Recomputation from a separate download verified all 72 receipts and the 50 paired comparisons. "
      "No individual records are included.",
      "",
      "~~~sh",
      "python -m university.ithaca.release",
      "python -m university.ithaca.study replay --paired university/ithaca/paired.json",
      "python -m pytest -q university/ithaca",
      "~~~", "",
      "Only the replay requires retrieving the published graph. "
      "All slot counts, occupancy vectors, per-level and per-load margins and sweep histories are available "
      "in [the aggregate observations](evidence.json).")
    return "\n".join(out).rstrip()+"\n"
