"""Guarded additions on the current normal plan, including independent file replay."""
from __future__ import annotations

from ..access import engine, review
from ..access.package import check_receipt
from ..campus.metrics import comparison
from ..campus.protocol import digest, freeze


def checked(doc, plan, manifest, payload):
    """Use only the original documents and issued assignments to reconstruct the display."""
    reference = payload["issued"]
    report = review.evaluate(doc, reference, plan, variant="interactive")
    review.demand(digest(report) == digest(payload["additions"]), "Enrollment change audit mismatch")
    receipt = payload["receipt"]
    check_receipt(report, receipt)
    lim = manifest["limits"]
    review.demand(manifest == freeze(doc, variant="interactive") and
                  all(receipt[k] == lim[k] for k in ("workers", "seconds", "memory_mib"))
                  and receipt["seed"] == manifest["seed"] and receipt["in_budget"],
                  "Invalid budget for interactive additions")
    return report


def fill(state, options):
    from .service import candidate, require
    doc = state["doc"]
    old = state["normal"]
    require(not state["incident"] and old and old["plan"] and old["audit"]["valid"],
            "请先生成有效常态课表，或核验并使用已发放的方案")
    require(set(options) <= {"mode", "protect", "weights"}, "补排的个人保障不能调整")
    manifest = freeze(doc, variant="interactive")
    prior = old["plan"]
    run = engine.extend(doc, prior, variant="interactive", seed=manifest["seed"],
                        seconds=manifest["limits"]["seconds"], memory_mib=manifest["limits"]["memory_mib"])
    r = run["receipt"]
    if not r["in_budget"] or r["status"] == "FALLBACK":
        return dict(state, action="no_candidate", attempt=dict(mode="fill", status=r["status"],
                    runtime=r["elapsed_s"], reason=r["limit"], excluded={}, errors=[]))
    payload = dict(issued=prior, additions=run["report"], receipt=r)
    report = checked(doc, run["plan"], manifest, payload)
    log = dict(status=r["status"], scope=r["scope"], runtime_s=r["elapsed_s"], candidate_s=r["candidate_s"],
               complete_search=r["search_finished"], limit_reason=r["limit"], peak_mib=r["peak_mib"],
               routes=r["inspected_routes"], groups=r["menus"])
    new = candidate(doc, manifest, run["plan"], label="fill", log=log, summary=dict(
        status=r["status"], N=report["after"]["N"], K=report["after"]["K"],
        hard_violations=report["hard_violations"], threshold_met=None))
    new["fill"] = payload
    pair = comparison(old["audit"], new["audit"], old["loads"], new["loads"])
    require(not pair["lost"] and not pair["mandatory_losses"], "补排后原有获配受到影响")
    return dict(state, normal=new, previous=old, comparison=pair, action="solved", attempt=None)


def view(model):
    """The public-facing projection carries no extra student or section identifiers."""
    report = model["additions"]
    keys = ("before", "after", "changed", "first_service", "new_complete", "newly_unserved",
            "same_teaching_assignments", "access_groups", "pass_95", "guard")
    out = {k: report[k] for k in keys}
    out["finished"] = model["receipt"]["search_finished"]
    out["risks"] = {k: report["paired"]["everyone"][k]["worse"]
                    for k in (*review.GUARDS, "peak", "longest_run", "travel_minutes")}
    out["instructor_peak"] = report["paired"]["instructors"]["peak"]["worse"]
    return out


def sheets(model):
    """Before and after counts for the campus and every reporting cohort."""
    report = model["additions"]
    fields = (("N", "需求人数"), ("K", "完整获配"), ("zero", "零门"), ("one", "恰好一门"),
              ("partial", "已获课但未完整"), ("zero_primary", "无首选"), ("one_primary", "恰好一个首选"),
              ("assigned_units", "已获课程总数"), ("first_choices", "首选合计"),
              ("approved_alternatives", "获准替代"), ("required_met", "已获必修"),
              ("inferred_primary_people", "依选项顺序推断首选的人数"))
    overview = [["范围", "补排前", "补排后", "变化"]]
    for key, label in fields:
        a, b = report["before"][key], report["after"][key]
        overview.append([label, a, b, b-a])
    groups = [["维度", "组别", "人数", "原完整", "新完整", "原零门", "新零门", "原一门", "新一门",
               "原无首选", "新无首选", "首次有课", "新增完整"]]
    order = "N before_K after_K before_zero after_zero before_one after_one before_zero_primary after_zero_primary first_service new_complete"
    for row in report["access_groups"]:
        groups.append([row["axis"], " · ".join(row["labels"]), *(row[k] for k in order.split())])
    return {"补排": overview, "补排分组": groups}


def individual(model, plan):
    report, prior = model["additions"], model["issued"]
    first, complete = set(report["first_service_ids"]), set(report["completed_now_ids"])
    rows = [["匿名标识", "原课程数", "现课程数", "新增课程数", "首次有课", "新增完整", "新增班号"]]
    for uid, after in sorted(plan["assignments"].items()):
        old, now = (review.entries(r) for r in (prior["assignments"][uid], after))
        added = sorted(s for _, _, parts in now-old for s in parts)
        rows.append([uid, old.total(), now.total(), now.total()-old.total(),
                     uid in first, uid in complete, " · ".join(added)])
    return rows
