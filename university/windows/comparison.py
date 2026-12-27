"""Independent cold reconstruction for every tested policy, incident, view, and paired control."""
from __future__ import annotations

from ..campus.protocol import digest
from ..campus.metrics import METRICS, paired
from ..campus.runner import save
from ..campus.schema import check
from ..relief import experiment as legacy
from ..relief.inputs import arms, prepare, published
from ..relief.ledger import load as controls, sealed
from ..relief.outcomes import baseline_welfare, comparison
from ..relief.reconstruction import report_details, short
from .authority import baselines, incident, policies
from .experiment import VIEWS, inspect
from .hall import certificate

EXPERIMENT = "652aa7c5f80be39de6285bbd281ab733500fcb38145273cf922d97d0ac8a0d85"


def roster(context):
    ids = [p["id"] for p in context["changed"]["students"]]
    old = context["affected"] | context["intact"]
    check(len(ids)==len(set(ids)) and old==set(context["normal"]["assignments"]) and
          set(ids)==old|context["entrants"] and old.isdisjoint(context["entrants"]),
          "Unreconciled roster")
    return set(ids)


def paired_populations(prior, current):
    check(roster(prior)==roster(current) and prior["entrants"] == current["entrants"] and
          prior["ceiling"] == current["ceiling"], "Not a paired comparison")
    # Both inputs are bound to their own audited opening, which has its own source hash.
    def recipe(x):
        return {k:v for k,v in x["event"].items() if k not in ("input_hash","original_hash")}
    def resources(x):
        a=x["original"]
        fixed = {k:v for k,v in a.items() if k not in ("published","sections")}
        fixed["sections"] = [{k:v for k,v in sec.items() if k!="options"} for sec in a["sections"]]
        return fixed
    check(recipe(prior)==recipe(current) and resources(prior)==resources(current)
          and prior["normal"]["assignments"] == current["normal"]["assignments"]
          and prior["changed"]["students"]==current["changed"]["students"],
          "Demand, incident or inventory changed")
    a, b = prior["affected"],current["affected"]
    return dict(original=sorted(a), current=sorted(b), prevented=sorted(a-b),
                newly_injured=sorted(b-a), both=sorted(a&b), neither=sorted(prior["intact"]&current["intact"]))


def realized(report):
    excluded = set(report["population"]["incomplete"])
    return excluded


def effects(previous, report, ids, original, current):
    """No matched comparison exists without two validated schedules."""
    if previous is None or report is None:
        return None
    a,b = realized(previous),realized(report)
    check(a|b <= ids and len(ids)-len(a)==previous["K"] and len(ids)-len(b)==report["K"],
          "Unreconciled successful identities")
    gained,lost = a-b,b-a
    original_damage=set(original["affected"])
    now=set(current["affected"])
    added=set(current["entrants"])
    paired_ids=dict(gained=gained,lost=lost,both_missed=a&b,both_served=ids-(a|b),
                    gained_incumbents=gained-added,lost_incumbents=lost-added,
                    entrants_gained=gained&added,entrants_lost=lost&added,
                    previous_affected_but_now_served=original_damage-b,
                    previous_affected_and_still_missed=original_damage&b,
                    previously_intact_now_missed=set(original["intact"])&b,
                    prevented_but_missed=(original_damage-now)&b,
                    new_impact_lost=(now-original_damage)&b)
    check(len(gained)-len(lost)==report["K"]-previous["K"], "Matched change has the wrong sign")
    return {k:sorted(v) for k,v in paired_ids.items()}


def joint_welfare(before, after):
    stats = comparison(before,after)
    for role in ("student","instructor"):
        a,b = before[role],after[role]
        ids = sorted(set(a["active_ids"])&set(b["active_ids"]))
        item = stats[role]
        item.update(before_active_profiles=a["active"], after_active_profiles=b["active"],
                    continuously_active=len(ids), paired_active={k:paired(a["people"],b["people"],ids,k)
                                                               for k in METRICS})
    return stats


def welfare_digest(w):
    result={}
    for who,part in w.items():
        r = dict(common=part["common"],active_common=part["continuously_active"])
        for metric in ("peak","adjacent_high","days","class_minutes","longest_run","early","travel_minutes"):
            active = part["paired_active"][metric]
            r[metric] = {k:active[k] for k in ("higher","lower","before","after","difference")}
        result[who] = r
    return result


def decode_control(source, arm, receipt):
    legacy.verify_slot(receipt,arm,source)
    old = prepare(source,arm)
    baseline = baseline_welfare(old)
    check(receipt["error"] is None and receipt["within_budget"],"Control unavailable")
    studies={}
    for view in VIEWS:
        reference = receipt["response"]
        chosen = reference["proposed"][view]
        report = reference["audits"][view]["report"]
        if chosen is None:
            check(report is None,"Control claims service without a plan")
            studies[view] = (None,None)
        else:
            got,metrics,_ = report_details(old,chosen,baseline,capped=view=="capped")
            check(got==report,"Original outcome cannot be reconstructed")
            studies[view]=(got,metrics)
    return old,studies

def analyze(archive, directory=None):
    """Recreate the scores from each exported assignment and the corresponding full input."""
    check(digest(archive)==EXPERIMENT, "Use the frozen observations for this comparison")
    if directory is not None:
        directory.mkdir(exist_ok=False,parents=True)
    src,recipes,initial = baselines()
    fallback = published()
    raw = legacy.open_archive()
    historical = {r["name"]:r for r in sealed(controls(),raw)}
    items = {x["name"]:x for x in raw["results"]}
    ref = {a.name:a for a in arms(fallback[-1])}
    needed = {p.control for p in policies(recipes)}
    cache = {key:decode_control(fallback,ref[key],items[key]) for key in sorted(needed)}
    check(archive["initial"] == initial["initial"] and len(cache)==28 and fallback[-1]==recipes,
          "Wrong policies or controls")
    rows=[]
    for i,(policy, trial) in enumerate(zip(policies(recipes),archive["results"],strict=True)):
        inspect(trial,policy,(src,recipes))
        s=incident(src,recipes,policy)
        old,studies=cache[policy.control]
        paired_sets=paired_populations(old,s)
        control=historical[policy.control]
        check(policy.name==trial["name"] and trial["error"] is None and control["N"]==len(roster(s))
              and len(control["previous"])==3, "Review failed cases separately")
        opening=archive["initial"]["/".join(policy.key)]
        packet=trial["response"]
        check(packet["demand"]==digest(s["changed"]["students"]) and
              paired_sets["current"]==packet["affected"] and
              paired_sets["original"]==items[policy.control]["response"]["affected"],
              "Mismatched injuries")
        r = dict(name=policy.name, policy=policy.record(), required=control["required"],
                 control=policy.control, historical=control["previous"], response=trial["receipt"],
                 elapsed_ns=trial["elapsed_ns"], peak_mib=trial["peak_mib"], in_time=trial["in_time"],
                 N=control["N"], new_N=control["new_N"], affected=len(s["affected"]),
                 control_affected=len(old["affected"]), cap=s["ceiling"], exposure=paired_sets,
                 opening_changed=len(opening["changed"]),opening_touched=len(opening["touched"]),
                 before_hash=packet["normal"], visits={}, pass_95=None)
        prior = baseline_welfare(s)
        full = {}
        for view in VIEWS:
            audited = packet["audits"][view]
            solve = packet["proposed"][view]
            choice = solve["chosen"]
            bound = packet["ceiling"][view]
            report = audited["report"]
            old_report, historical_profiles = studies[view]
            ctrl = control["branches"][view]
            record = r["visits"][view] = dict(solver=solve["status"], status=audited["status"],
                bound=bound, terminal=audited["matched"], total_exact=audited["absolute"],
                control={k:ctrl.get(k) for k in ("K","N","recovered","new_K","newly_unserved","edited",
                                                "within_edits","service","status","missed_groups")},
                paired=effects(old_report,report,roster(s),old,s))
            if choice is None:
                check(not report and record["paired"] is None and not bound
                      and packet["ceiling"]["floor"]>r["cap"], "Unexplained empty proposal")
                continue
            rec,after,details=report_details(s,choice,prior,capped=view=="capped")
            check(rec==report and sorted(details["failures"])==report["population"]["incomplete"],
                  "Assignment did not reconstruct")
            # Recovered identities are comparable only on the same injury set. Record
            # full joint identities separately for changed exposure or a missing control.
            facts=short(rec,after,details,set())
            del facts["newly_saved"], facts["lost_again"]
            record.update(facts)
            proof = certificate(s,choice["score"][0],choice["score"][1],choice["score"][2])
            check(choice["score"][:3]==bound["best"][:3] and -bound["best"][3]==proof["original"]
                  and rec["edited"]>=proof["edit_floor"] and rec["K"]==bound["upper"],
                  "Unexpected priority, coverage or change bound")
            eligible = bool(trial["in_time"] and rec["within_edits"] and rec["overall"]
                            and rec["recovery"] is not False and rec["newly_unserved"]==0)
            joint=joint_welfare(historical_profiles,after) if old_report else None
            record.update(proof=proof,minimum_edits=proof["edit_floor"]==rec["edited"],
                          service=eligible, group_service=eligible and rec["newcomers"] is not False
                              and facts["missed_groups"]==0, group_table=details["groups"],
                          plan=digest(choice["plan"]), details=digest(details),
                          welfare=welfare_digest(joint) if joint else None,
                          control_welfare_hash=digest(joint) if joint else None)
            full[view]=dict(audit=details, control_welfare=joint)
        rows.append(r)
        if directory is not None:
            save(directory/f"{i:03}.json",dict(summary=r,opening=opening,prior=prior,views=full),pretty=True)
    return dict(evidence_type="synthetic", archive=EXPERIMENT,control=digest(raw),
                opening=digest(initial["initial"]),rows=rows,pass_95=None)
