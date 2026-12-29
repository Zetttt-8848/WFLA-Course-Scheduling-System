"""Export exact screening and replayed aggregates with separate diagnostic columns."""
from __future__ import annotations

from collections import Counter
import csv
from itertools import product

from ...campus.protocol import digest
from ...campus.runner import read
from .archive import RELEASE, fingerprint, replay, within_budget
from .source import CFG, CONTROL, DISC, POLICIES, PROTOCOL, pairs, require
from .screen import product_rows


def markers(row):
    meta = row["identity"]
    log = row["attempt"]["log"]
    value = row["review"]["score"] or {}
    gated = value.get("checked_K")
    gap = sum(meta["fixed_conflicts"].values())
    if not within_budget(row):
        stage = "budget_exceeded"
    elif log["status"] == "SCREENED":
        stage = "clock_excluded"
    elif gap:
        stage = "fixed_staff_transfer"
    elif gated is None:
        stage = "no_witness"
    else:
        stage = "simulation_checked"
    proof = row["review"]["proof"] or {}
    conditional = value.get("conditional_K")
    valid = stage == "simulation_checked"
    return dict(
        case=meta["case"], lectures=meta["pair"], mode=meta["policy"], status=stage,
        search=log["status"], N=meta["N"], base=meta["base"], K=gated if valid else None,
        simulated_line=100*gated >= 95*meta["N"] if valid else None,
        transfers=gap, audited_violations=value.get("conflicts"),
        conditional_K=conditional, conditional_gain=value.get("conditional_gain"),
        conditional_pair=value.get("pair_K"), pair_N=value.get("pair_N"),
        conditional_groups_below=value.get("groups_below"), conditional_late=value.get("later"),
        conditional_moves=value.get("retimed_discussions"), conditional_switches=value.get("changed_discussions"),
        gain_upper=proof.get("gain", {}).get("bound"), gain_closed=proof.get("gain", {}).get("closed"),
        lex_closed=proof.get("lex", {}).get("closed"), retained_upper=proof.get("retained", {}).get("bound"),
        student_peak_p95=value.get("student_p95") if valid else None,
        instructor_peak_p95=value.get("teacher_p95") if valid else None,
        engine_s=log.get("engine_s"), total_s=log.get("total_s"), review_s=row["review_s"],
        peak_mib=row["peak_mib"], in_budget=row["within_budget"], pass_95=None)


def quick(archive):
    body = archive["payload"]
    reg = body["registration"]
    source = reg["inputs"]
    require(archive["hash"] == digest(body)
            and source["source"] == fingerprint() and source["protocol"] == PROTOCOL
            and source["v3"] == CFG["prior"], "Changed archive or source")
    controls = [(CONTROL, "fixed"), *product(pairs(), POLICIES)]
    stamp = digest(reg)
    require(len(source["origins"]) == 18, "Missing original roster")
    ordered = product(source["origins"], controls)
    for row, (origin, (pair, mode)) in zip(body["rows"], ordered, strict=True):
        meta = row["identity"]
        expected = (origin["name"], origin["N"], origin["complete"], origin["protected"], pair, mode)
        require(tuple(meta[k] for k in ("case", "N", "base", "origin", "pair", "policy")) == expected
                and meta["registration"] == stamp and row["attempt"]["identity"] == meta
                and row["attempt_hash"] == digest(row["attempt"])
                and row["within_budget"] is within_budget(row), "Changed run grid")
        scores = row["review"]["score"]
        if scores:
            require(scores["pass_95"] is None and scores["lost"] == 0
                    and 0 <= origin["complete"] <= scores["conditional_K"] <= origin["N"]
                    and scores["conditional_gain"] == scores["conditional_K"] - origin["complete"]
                    and scores["conflicts"] == sum(meta["fixed_conflicts"].values())
                    and scores["checked_K"] == (None if scores["conflicts"] else scores["conditional_K"]),
                    "Changed service gate")
        yield row


def progress_rows():
    for row in quick(read(RELEASE)):
        item = markers(row)
        valid = item["status"] == "simulation_checked"
        yield dict(
            school_id=CFG["school_id"], term=CFG["term"],
            scenario_id=item["case"] + "-" + item["lectures"], run_id=CFG["version"] + "-" + item["mode"],
            evidence_type=CFG["evidence_type"], pass_95=None, N=item["N"], K=item["K"],
            hard_violations=item["audited_violations"], student_load_p95=item["student_peak_p95"],
            instructor_load_p95=item["instructor_peak_p95"], runtime_s=item["total_s"],
            coverage={k: item[k] for k in ("search", "base", "simulated_line", "transfers", "conditional_K",
                        "conditional_gain", "conditional_pair", "pair_N", "conditional_groups_below",
                        "conditional_late", "conditional_moves", "conditional_switches", "gain_upper",
                        "gain_closed", "lex_closed", "retained_upper", "in_budget")},
            status="simulation_checked" if valid else "screened" if item["status"] == "clock_excluded"
            else "no_witness", blocker="simulated_membership_unapproved_timing" if valid else item["status"],
            artifact_path="university/berkeley/linked_followup/results.json")


def save_csv(folder, filename, rows):
    with (folder / filename).open("x", encoding="utf-8-sig", newline="") as f:
        writer = None
        for row in rows:
            if writer is None:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)


def exclusions():
    for pair in pairs():
        for clocks, why in product_rows(pair):
            yield dict(lectures=pair, **dict(zip(DISC, clocks, strict=True)),
                       admissible=not why, reasons=" | ".join(why))


def export(archive, folder):
    """Detailed tables require a new replay, never read a solver's success flag alone."""
    folder.mkdir(parents=True, exist_ok=True)
    main, groups, comparison = [], [], []
    for row, details in replay(archive, expanded=True):
        item = markers(row)
        main.append(item)
        if not details:
            continue
        key = {k: item[k] for k in ("case", "lectures", "mode", "status", "transfers")}
        for group in details["groups"]:
            groups.append(dict(**key, conditional=True,
                               **{**group, "courses": " + ".join(group["courses"])}))
        for name, table in [("incumbents", details["conditional_metrics"]),
                            ("instructors_200", details["teachers"]["core"]),
                            ("instructors_with_outside", details["teachers"]["shared"])]:
            if not table:
                continue
            for metric, direction in table.items():
                for phase in ("before", "after", "delta"):
                    comparison.append(dict(**key, population=name, metric=metric, phase=phase,
                                           better=direction["better"], worse=direction["worse"],
                                           **direction[phase]))
    save_csv(folder, "clock-screen.csv", exclusions())
    save_csv(folder, "cases.csv", main)
    save_csv(folder, "conditional-groups.csv", groups)
    save_csv(folder, "paired.csv", comparison)
    print(len(main), len(groups), len(comparison), Counter(x["status"] for x in main))
