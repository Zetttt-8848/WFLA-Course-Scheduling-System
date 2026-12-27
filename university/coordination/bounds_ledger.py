"""Report offline synthetic bounds separately from timed deliveries."""
from .fixtures import recovery_system
from .recovery_bounds import ARCHIVE
from .study import read, require


def progress_rows():
    original, _ = recovery_system()
    for x in read(ARCHIVE)["results"]:
        require(x["N"] == x["victims"]+x["intact"]+x["newcomers"], "Wrong population")
        best = x["with_edit_ceiling"]
        unrestricted = x["unconstrained_edits"]
        if best is not None:
            require(best["edits"]<=x["edit_ceiling"],"Incorrect constrained witness")
        yield dict(school_id=original["school_id"],term=original["term"],
                   scenario_id=x["name"], run_id="coordination-recovery-ceilings-1",
                   evidence_type="synthetic", N=x["N"], K=best["K"] if best else None,
                   hard_violations=0 if best else None, pass_95=None,affected=x["victims"],
                   recovered=None, runtime_s=None, status="reference_only",
                   blocker="offline_synthetic_bound_not_delivery",
                   artifact_path="university/coordination/recovery-results.json",
                   coverage=dict(new_N=x["newcomers"],intact=x["intact"],edit_ceiling=x["edit_ceiling"],
                                 feasible_under_limit=best is not None, unrestricted_K=unrestricted["K"],
                                 edits_at_max=best["edits"] if best else None,
                                 restored_before_timing=best["recovered"] if best else None,
                                 service_possible_before_timing=x["service_possible_before_timing"]))
