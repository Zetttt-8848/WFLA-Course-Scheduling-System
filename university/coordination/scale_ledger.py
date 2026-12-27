"""Publish per-school retained baselines and two separate prepublication scenarios."""
from __future__ import annotations

import argparse
import gc
from pathlib import Path

from ..campus.protocol import digest
from ..scale.model import SPEC
from . import scale_study as study
from .study import read, store
from .transfer_audit import check
from .transfers import ARMS, POLICIES

HERE = Path(__file__).parent
ARCHIVE = HERE / "scale-results.json"
TABLE = HERE / "SCHOOLS.md"


def retained(anchors):
    """Tightness under v1 protection implies tightness under stricter v3 protection."""
    k, n = anchors["K"], anchors["N"]
    check(k == anchors["protected_upper"] == anchors["fixed_package_upper"],
          "No tight inherited service bound")
    groups = anchors["groups"]
    return dict(
        K=k, N=n, primary=anchors["primary"], unserved=n - k,
        upper_if_v3_retained=k, additional_if_v3_retained=0,
        hard_violations=anchors["hard_violations"], pass_95=None,
        individually_possible=anchors["individually_possible"], fairness=anchors["fairness"],
        zero_possible=[[key, n] for key, n, h, count in groups if not h],
        unreachable=[[key, n, h, count] for key, n, h, count in groups if 100 * h < 95 * n],
        input_hash=anchors["input_sha256"], anchor_hash=digest(anchors),
        inherited_extra_rooms=anchors["counterfactual"]["added_rooms"])


def summarize(unit, anchors, policy, original):
    """Pairs and one-way losses are sufficient for regenerating the full impact ledger."""
    score = study.row(unit, anchors, policy, original)
    changes = original["result"]["changes"]
    return dict(log=original["log"], timing=original["timing"], score=score,
                loss_ids={k: data["lost"] for k, data in changes.items()},
                result_hash=digest(original["result"]))


def export(folder):
    registration = read(folder / "registration.json")["frozen"]
    check(registration == study.preregistration(), "Scale registration mismatch")
    units, rows = [], []
    for unit in registration["units"]:
        file = folder / "cases" / (unit["school"] + "." + unit["arm"] + ".json")
        packet = read(file)
        check(packet["unit"] == unit, "Wrong school or setting")
        anchors = packet["anchors"]
        options = {p: summarize(unit, anchors, p, packet["policies"][p]) for p in POLICIES}
        rows.extend(options[p]["score"] for p in POLICIES)
        units.append(dict(school=unit["school"], arm=unit["arm"],
                          retained=retained(anchors), prepublication=options))
    check(rows == read(folder / "summary.json")["rows"], "Inconsistent local scale report")
    return dict(registration=digest(registration), evidence_type="synthetic", pass_95=None,
                protocol=study.PROTOCOL["id"], units=units)


def validate(packet):
    check(packet["evidence_type"] == "synthetic" and packet["pass_95"] is None and
          packet["protocol"] == study.PROTOCOL["id"], "Evidence classification changed")
    expected = [(k, a) for k in study.model.schools() for a in ARMS]
    check([(u["school"], u["arm"]) for u in packet["units"]] == expected and len(expected) == 82,
          "Incomplete comparison matrix")
    for unit in packet["units"]:
        base = unit["retained"]
        k, n = base["K"], base["N"]
        check(0 <= k <= n and k == base["upper_if_v3_retained"] and
              not base["additional_if_v3_retained"] and base["pass_95"] is None and
              len(base["unreachable"]) == base["fairness"]["unreachable"] and
              len(base["zero_possible"]) == base["fairness"]["zero_possible"],
              "Invalid retained upper limit")
        check(set(unit["prepublication"]) == set(POLICIES), "Missing sensitivity scenario")
        for policy, item in unit["prepublication"].items():
            result = item["score"]
            changes = item["loss_ids"]
            check(result["pass_95"] is None and result["policy"] == policy and
                  (result["arm"], result["school"]) == (unit["arm"], unit["school"]) and
                  (k, n, base["primary"]) == (result["K"], result["N"], result["primary"]) and
                  result["hard_violations"] == 0 and result["before_below"] >= result["after_below"]
                  and result["before_deficit"] >= result["after_deficit"], "Invalid comparison row")
            check(result["losses"] == {name: len(ids) for name, ids in changes.items()} and
                  sorted(pair[0] for pair in item["log"]["pairs"]) == changes["v3"] and
                  (policy != "original_protected" or not changes["original"]),
                  "Incomplete loss disclosure")


def replay(packet):
    validate(packet)
    registered = study.preregistration()
    check(packet["registration"] == digest(registered), "Published source binding differs")
    for u, unit in zip(packet["units"], registered["units"], strict=True):
        baseline = study.source(unit)
        anchors = baseline[-1]
        check(retained(anchors) == u["retained"], "Retained incumbent or group limit changed")
        for policy, released in u["prepublication"].items():
            doc, v3, earlier, review, old_loads, _ = baseline
            protected = study.protection(policy, earlier)
            log, timing = released["log"], released["timing"]
            plan = study.reconstruct(v3, log["pairs"], protected)
            audit = study.verify_transfers(doc, v3, earlier, review, log["pairs"], protected,
                                           plan, old_loads=old_loads)
            original = dict(result=audit, log=log, timing=timing, status=study.budget(log, timing))
            check(summarize(unit, anchors, policy, original) == released,
                  "Mismatch in independent sensitivity replay")
        print("Replayed retained and two prepublication alternatives", u["school"], u["arm"], flush=True)
        del baseline, doc, v3, earlier, review, old_loads, anchors, plan, audit
        gc.collect()


def rows():
    packet = read(ARCHIVE)
    validate(packet)
    for unit in packet["units"]:
        base = unit["retained"]
        for policy in ("v3_retained", *POLICIES):
            retained_policy = policy == "v3_retained"
            result = None if retained_policy else unit["prepublication"][policy]["score"]
            coverage = dict(
                primary=base["primary"], groups=base["fairness"]["group_count"],
                v3_below=base["fairness"]["below"],
                groups_below=base["fairness"]["below"] if not result else result["after_below"],
                equity_counterfactual=not retained_policy,
                individual_upper=base["individually_possible"], zero_possible=len(base["zero_possible"]),
                unreachable=len(base["unreachable"]), fixed_upper_if_all_v3_preserved=base["K"],
                v3_losses=0 if not result else result["losses"]["v3"],
                v1_losses=0 if not result else result["losses"]["v1"],
                original_losses=0 if not result else result["losses"]["original"],
                inherited_extra_rooms=base["inherited_extra_rooms"],
                raw_arithmetic=100 * base["K"] >= 95 * base["N"])
            yield dict(school_id=unit["school"], term=SPEC["term"], scenario_id="coordination_" + unit["arm"],
                       run_id=packet["protocol"] + "." + policy, evidence_type="synthetic",
                       K=base["K"], N=base["N"], hard_violations=0, pass_95=None,
                       status="reference_only" if retained_policy else result["status"],
                       runtime_s=None if retained_policy else result["total_s"], coverage=coverage,
                       blocker="retained_synthetic_only" if retained_policy else "unpublished_sensitivity_only",
                       artifact_path="university/coordination/scale-results.json")


progress_rows = rows


def table(packet):
    validate(packet)
    lines = [
        "# School-by-school sensitivity analysis",
        "",
        "**Synthetic data only. No school has a formal acceptance result here.** Each row uses one full synthetic cohort. A school appears once in each alternative budget. Never add the budgets together.",
        "",
        "The default retains all v3 awards. K and N are complete awards and all original requests in that one case. Each v3 award list contains the v1 list. The independently checked whole-laboratory-section upper bound with v1 protection equals v3 K in all 82 cases. Protecting more people cannot raise the bound. Since v3 itself attains it, the number of additional completions with every v3 award protected is **exactly zero**. Every group's count then stays fixed.",
        "",
        "H counts people with any individually feasible package before shared-seat competition. The impossible column counts groups whose H falls below their own 95% target. Groups with H = 0 are included. Each group's denominator, H and K where impossible are preserved in [the release](scale-results.json). Multiple majors overlap.",
        "",
        "A and B are separate **prepublication** comparisons. Neither may replace a released timetable. A protects all original source recipients. B presumes no award has been released. Both preserve the exact multiset of four-section packages, rooms, teachers, K, primary-choice count and workload distributions. Every exchange causes one prospective v3 loss and one gain. The loss columns report original / v1 / v3 losses, including zeros. No threshold deficit increases in any group.",
        "",
    ]
    for arm in ARMS:
        lines += ["## " + ("Delayed elective times" if arm == "delay" else "Combined hypothetical budget"),
                  "", ("The delayed elective schedule uses the earlier baseline resources." if arm == "delay" else
                       "This earlier combined arm includes hypothetical lab rooms. The room column counts those inherited additions. No further resources were added."), "",
                  "| School | K / N | Synthetic share | H | Rooms added earlier | Groups | H = 0 | Impossible | Retained below | Extra with retention | A below | A losses | B below | B losses |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for u in packet["units"]:
            if u["arm"] != arm:
                continue
            r = u["retained"]
            data = [u["school"], f"{r['K']:,} / {r['N']:,}", f"{100*r['K']/r['N']:.2f}%",
                    f"{r['individually_possible']:,}", r["inherited_extra_rooms"],
                    r["fairness"]["group_count"], len(r["zero_possible"]), len(r["unreachable"]),
                    r["fairness"]["below"], r["additional_if_v3_retained"]]
            for p in POLICIES:
                x = u["prepublication"][p]["score"]
                loss = x["losses"]
                data += [x["after_below"], f"{loss['original']} / {loss['v1']} / {loss['v3']}"]
            lines.append("| " + " | ".join(map(str, data)) + " |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("export", "verify"))
    parser.add_argument("--from-dir", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--table", type=Path, default=TABLE)
    args = parser.parse_args()
    if args.operation == "export":
        if not args.from_dir:
            parser.error("--from-dir required")
        record = export(args.from_dir)
        body = table(record)
        store(args.archive, record)
        with args.table.open("x", encoding="utf8", newline="\n") as out:
            out.write(body)
    else:
        archive = read(args.archive)
        check(table(archive) == args.table.read_text("utf8"), "Published table changed")
        replay(archive)
