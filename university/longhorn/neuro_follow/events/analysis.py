"""Read-only ordinal contrasts and cut reports for one conditional development cohort."""

from __future__ import annotations

from collections import Counter, defaultdict
import csv
from pathlib import Path

from ..review import expand
from ..statement import differences
from . import KEYS, PENDING, STAGES, require
from .release import rows, timely
from .review import certificate, paired
from .study import reference


def incidents(panels):
    """One row per policy and case, then one anonymous tuple per demand position."""
    for (_, prior), panel in zip(reference(), panels, strict=True):
        require(panel["key"] == prior["key"], "Shuffled panels")
        cert = panel["cert"]
        published = iter(rows(panel))
        for i, cell in enumerate(panel["cells"]):
            people, n, q = certificate(prior, panel["evidence"], i)
            for stage in STAGES:
                row = next(published)
                v = cell["stages"][stage]
                after = expand(cert, v["witness"]["blocks"], n)
                require(row["coverage"]["method"] == stage and n == row["N"] and q == row["coverage"]["net_quota"],
                        "Row order mismatch")
                yield panel, cell, people, stage, row, after
        require(next(published, None) is None, "Unexpected publication row")


def check_certificates(panels):
    """Second check of every pool cut, independent of the optimization and stored trace."""
    counters = Counter()
    for panel, cell, people, stage, row, after in incidents(panels):
        if stage != "residual":
            continue
        cert = panel["cert"]
        n, q = cell["N"], cell["q"]
        before = sum(1 for a in people if a)
        unaffected = sum(1 for a in people if a and not a["flags"])
        ceiling = cell["ceilings"]
        for label in ("relaxed", "restricted"):
            for j, protection in enumerate(("retained", "both")):
                scopes = [a[label][j] for a in people if a]
                key = label + "_" + protection
                evidence = ceiling[key]
                victims = [x for x in scopes if (x | evidence["mask"]) == evidence["mask"]]
                shortfall = len(victims) - q * evidence["mask"].bit_count()
                require(shortfall == evidence["excluded"] and evidence["upper"] == before - shortfall,
                        "Cut size does not follow from its pool subset")
                counters[key] += evidence["upper"]
                counters[key+"_unsupported"] += scopes.count(0)
                counters[key+"_shared_shortfall"] += shortfall - scopes.count(0)
        require(ceiling["relaxed_retained"]["upper"] == before, "Unexplained baseline loss")
        limit = ceiling["restricted_retained"]["upper"]
        restored = sum(a is not None and bool(a["flags"]) and y is not None
                       for a, y in zip(people, after, strict=True))
        require(0 <= restored <= limit - unaffected and restored == row["recovered"], "Invalid restoration bound")
        residual = sum(a is None and y is not None for a, y in zip(people, after, strict=True))
        remaining = min(n-before, min(n, len(cert["principal"])*q) - unaffected - restored)
        require(0 <= residual <= remaining, "Unserved-person ceiling contradicted")
        counters.update(remaining_upper=remaining, filled=residual, remaining_tight=int(residual == remaining))
        counters.update(cells=1, baseline=before, recovery_upper=limit-unaffected, affected=before-unaffected,
                        restored=restored, recovery_tight=int(restored == limit-unaffected),
                        both_tight=int(row["coverage"]["both"] == ceiling["restricted_both"]["upper"]),
                        fixed_CS_K=min(n, len(cert["principal"]) * q))
    return counters


def summarize(panels):
    totals = defaultdict(Counter)
    reasons = defaultdict(Counter)
    joint = defaultdict(Counter)
    affected = defaultdict(Counter)
    flow = defaultdict(Counter)
    case = defaultdict(Counter)
    comparisons = defaultdict(lambda: defaultdict(list))
    event = Counter()
    thresholds = Counter()
    margins = defaultdict(Counter)
    for panel, cell, people, stage, row, after in incidents(panels):
        cert = panel["cert"]
        phase = cell["stages"][stage]
        evidence = phase["witness"]
        coverage = row["coverage"]
        detail = phase["result"]
        n, q = cell["N"], cell["q"]
        issued = row["K"]
        ticket = cell["ticket"]
        totals[stage].update({k: v for k, v in detail.items() if k != "vector"})
        totals[stage].update(cells=1, K=issued, N=n, empty_cells=int(not issued),
            hard=evidence["hard"], hypothetical=int(coverage["threshold_met"]), timely=int(timely(panel, cell)),
            external=coverage["external_pairs"], home=coverage["added_home_finals"],
            finals_missing=coverage["unconfirmed_finals"], orders=phase["log"]["orders"],
            whole_recovered=int(detail["affected"] > 0 and not detail["unresolved"]),
            incident_cells=int(detail["affected"] > 0), saturated=int(issued == evidence["upper"]),
            repeated_first_service=int(detail["first_service"] > 0))
        case[n, q, stage].update(K=issued, N=n, affected=detail["affected"], recovered=detail["recovered"],
                                 new=detail["first_service"], both=detail["both"], changed=detail["unrelated_changed"],
                                 met=int(coverage["threshold_met"]), cells=1)
        if stage == "freeze":
            event.update(cases=int(ticket["requested"] > 0), appointments=ticket["requested"],
                         no_option=ticket["no_window"], missing_supply=int(ticket["uniform"] is None
                                                                           and ticket["requested"] > 0))
            if ticket["uniform"] is not None:
                thresholds[ticket["uniform"]] += 1
            for v in ticket["trials"]:
                kind = "zero" if not v["q"] else "upper" if v is ticket["trials"][-1] else "previous"
                margins[kind].update(cases=1, requested=ticket["requested"],
                                     matched=sum(sum(x[1:]) for x in v["matrix"]))
        before = 0
        for old, j in zip(people, after, strict=True):
            if old is None:
                flow[stage]["waiting" if j is None else "first_service"] += 1
                continue
            before += 1
            damaged = bool(old["flags"])
            status = ("recovered" if j is not None else "pending") if damaged else "unaffected"
            flow[stage][status] += 1
            if damaged:
                reasons[stage][tuple(old["flags"])] += 1
                joint[stage, tuple(old["flags"])].update(requests=1, served=int(j is not None),
                    empty=int(not old["restricted"][0]), pool_limited=int(j is None and bool(old["restricted"][0])))
                for key in old["flags"]:
                    affected[stage, key].update(exposed=1, recovered=int(j is not None))
            duty = old["event"]
            if stage == "freeze" and duty is not None:
                event.update(clear=int(duty["mask"] > 0), protected=int(duty["protected"] > 0),
                             no_window=int(duty["mask"] == 0), overlaps=duty["overlap"].bit_count(),
                             adjacent=duty["adjacent"].bit_count(), options=duty["eligible"].bit_count(),
                             blocked=duty["conflict"].bit_count(), choices=duty["mask"].bit_count(),
                             weekend=int(duty["weekend"]))
            if j is None:
                continue
            final = cert["routes"][j]["metrics"]
            for k, position in enumerate(("all", "first")):
                old_values = cert["routes"][old["pair"][k]]["metrics"]
                for group in ("common", status):
                    values = comparisons[stage, group, position]
                    for name, pre, post in zip(KEYS, old_values, final, strict=True):
                        values[name].append((pre, post))
            first = cert["routes"][old["pair"][1]]["metrics"]
            baseline = cert["routes"][old["pair"][0]]["metrics"]
            formerly = all(x <= b for x, b in zip(baseline, first, strict=True))
            now = all(x <= b for x, b in zip(final, first, strict=True))
            require(not formerly or now, "Lost dual protection among returning people")
            flow[stage]["formerly_both"] += int(formerly)
            flow[stage]["newly_both"] += int(now and not formerly)
        require(before == coverage["prior_K"] and issued == before-detail["unresolved"]+detail["first_service"],
                "Disposition mismatch")
    paired_results = {}
    for key, group in comparisons.items():
        paired_results[key] = {}
        for name, pairs in group.items():
            start, end = zip(*pairs, strict=True)
            d = differences(start, end)
            require(key[2] != "all" or d["worse"] == 0, "Workload regression")
            paired_results[key][name] = d
    require(event["no_window"] == event["no_option"] and
            event["appointments"] == event["clear"] + event["no_window"], "Ticket counts changed")
    return dict(totals=totals, reasons=reasons, joint=joint, affected=affected, flow=flow, case=case, movement=paired_results,
                event=event, thresholds=thresholds, margins=margins, cuts=check_certificates(panels))


def export(panels, path):
    """Machine-readable anonymous tables with intact denominators and explicit unknowns."""
    tables = defaultdict(list)
    for panel, cell, people, stage, row, after in incidents(panels):
        version, rotation, gap = panel["key"]
        cert = panel["cert"]
        data = cell["stages"][stage]
        measured = data["witness"]
        parent = dict(edition=version, rotation=rotation, transfer_min=gap, N=cell["N"], q=cell["q"])
        info = dict(**parent, stage=stage)
        tables["service"].append(dict(**info, K=row["K"], pass_95=None, evidence_type="public_simulation",
                                       hard_in_scope=row["hard_violations"], affected=row["affected"],
                                       residual_bound=(min(row["coverage"]["historically_unserved"],
                                           measured["upper"]-data["result"]["held_over"])
                                                       if stage == "residual" else None),
                                       recovered=row["recovered"], newly_unserved=row["newly_unserved"],
                                       peak_mib=panel["peak_mib"], solve_s=data["solve_s"], audit_s=data["audit_s"],
                                       **{k: v for k, v in row["coverage"].items() if k != "method"}))
        for comparator, values in paired(cert, people, measured).items():
            for metric in KEYS:
                rec = dict(**info, comparator=comparator, metric=metric,
                           common=values["common"], prior_lost=values["lost"], first_service=values["newly_complete"])
                numbers = values["metrics"].get(metric, {})
                rec.update(better=numbers.get("better"), worse=numbers.get("worse"))
                for side in ("before", "after", "delta"):
                    for stat in ("mean", "median", "p90", "p95", "maximum"):
                        rec[side+"_"+stat] = (numbers.get(side) or {}).get(stat)
                tables["workload"].append(rec)
        for name in PENDING:
            group = [j for r, j in zip(people, after, strict=True) if r and name in r["flags"]]
            tables["exposure"].append(dict(**info, reason=name, exposed=len(group),
                                            recovered=sum(j is not None for j in group)))
        if stage != "freeze":
            continue
        for scope, result in cell["ceilings"].items():
            kind, quality = scope.split("_")
            empty = sum(bool(a and not a[kind][int(quality == "both")]) for a in people)
            tables["cuts"].append(dict(**parent, scope=scope, baseline=row["coverage"]["prior_K"],
                upper=result["upper"], excluded=result["excluded"], cut_mask=result["mask"],
                unsupported=empty, shared_shortfall=result["excluded"] - empty))
        t = cell["ticket"]
        for part in t["trials"]:
            tables["tickets"].append(dict(**parent, requested=t["requested"], no_window=t["no_window"],
                event_quota=part["q"], matched=sum(sum(v[1:]) for v in part["matrix"]),
                uniform_threshold=t["uniform"], observed_allocation=t["observed_allocation"],
                protected=sum(bool(a and a["event"] and a["event"]["protected"]) for a in people)))
    folder = Path(path)
    folder.mkdir(parents=True, exist_ok=False)
    for key, items in tables.items():
        with (folder / (key+".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, list(items[0]))
            writer.writeheader()
            writer.writerows(items)
    return {k: len(v) for k, v in tables.items()}
