"""Per-event public room exposure. No enrollment or person denominator."""
from .calendar import RULE, SCHOOL, TERM
from .run import inspect, within
from .audit import require

ARCHIVE = "a1269d92cdd636e48af0585e044bf59dc354df92fd5ca45fbbb699cccc7f5845"


def summaries(archive, version):
    for event in archive["trials"]:
        for plan in event["plans"]:
            a = plan["audit"]
            u, total, buildings, excess = a["score"]
            ok = within(plan)
            require(ok is plan["within_limits"],"Resource record differs from deadline")
            require(0<=u<=a["upper_ug_min"]<=a["affected_ug_min"] and
                    0<=total<=a["upper_min"]<=a["affected_min"], "Impossible minute total")
            require(len(plan["mapping"])==a["moved"] and
                    a["moved"]+sum(a["missing"].values())==a["affected_blocks"],
                    "Disposition counts do not reconcile")
            require(a["score"]==plan["objectives"],"Wrong incumbent score")
            yield dict(scenario=event["scenario"], policy=plan["mode"], version=version,
                       blocks=a["affected_blocks"], moved=a["moved"], unresolved_rows=a["pending"],
                       affected_ug_min=a["affected_ug_min"], retained_ug_min=u,
                       ug_bound_min=a["upper_ug_min"], affected_min=a["affected_min"],
                       retained_min=total, bound_min=a["upper_min"],
                       different_building=buildings, excess_places=excess, losses=a["missing"],
                       state=plan["status"], within_limits=ok, delivered_min=total if ok else None,
                       delivered_ug_min=u if ok else None, runtime_s=plan["total_seconds"],
                       search_s=plan["search_seconds"], peak_mib=plan["peak_mib"])


def status(item):
    if not item["within_limits"]:
        return "budget_exceeded"
    if not item["affected_min"]:
        return "not_applicable"
    return "observed_only"


def as_row(item, artifact):
    return dict(school_id=SCHOOL, term=TERM, scenario_id=item["scenario"],
                run_id=item["version"]+"."+item["policy"], evidence_type="public_simulation",
                status=status(item), coverage={k:v for k,v in item.items() if
                                             k not in ("scenario","policy","version","runtime_s")},
                runtime_s=item["runtime_s"], blocker="room_minutes_not_authorized_or_student_assignments",
                artifact_path=artifact, N=None,K=None,pass_95=None,affected=None,recovered=None,
                newly_unserved=None, hard_violations=None)


def progress_rows():
    from ..campus.protocol import digest
    archive = inspect()
    require(digest(archive)==ARCHIVE, "Released room study changed")
    evidence = archive["observations"]
    yield dict(school_id=SCHOOL,term=TERM,scenario_id="observed_room_calendar",
               run_id=RULE["id"], evidence_type="real_partial", status="reference_only",
               coverage={k:evidence[k] for k in ("reasons","levels","blocks","collision_pairs",
                                                  "claim_min","unique_min","overlap_min",
                                                  "undergraduate_min","prime_min")},
               artifact_path="university/champaign/README.md",blocker="posted_time_not_actual_usage",
               N=None,K=None,pass_95=None)
    for item in summaries(archive,RULE["id"]):
        yield as_row(item,"university/champaign/results.json")
