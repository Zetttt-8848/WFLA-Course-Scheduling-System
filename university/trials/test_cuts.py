from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import pytest

from .cuts import Relaxation,_best_subset
from .profile import generate
from .remedies import increments,enlarged
from ..campus.fixtures import capacity_demo,staff,course,section,option,building
from ..campus.runner import execute, signpost
from ..campus.recovery import repair
from ..campus.disrupt import design
from ..campus.schema import Invalid
from ..campus.protocol import freeze


def test_independent_bound_on_three_resource_types():
    assert _best_subset([12,19,12],[(0,1),(1,2)])[0]==24
    d=capacity_demo()
    assert Relaxation(d).certificate()["K_upper"]==90
    d["sections"][0]["cancelled"]=True
    x=Relaxation(d).certificate()
    assert x["K_upper"] is None and x["blocked"][0]["section"]=="A1"
    d=generate("illinois.edu")
    y=Relaxation(d).certificate()
    assert y["K_upper"]==72 and y["target"]==122
    assert y["units"][0]["classes"][0]["cases"][0]["conflicts"][0]["why"].startswith("room_overlap@")
    assert list(increments(d))==[0,49,50,56]
    for offset in increments(d):
        e=enlarged(d,offset)
        assert freeze(e)["demand_hash"]==freeze(d)["demand_hash"]
        assert e["teachers"]==d["teachers"] and e["rooms"]==d["rooms"]
        assert Relaxation(e).certificate()["K_upper"]==72+offset


def test_change_budget_precedes_extra_coverage_above_registered_floor():
    # On Linux the high-water RSS of the test runner's address space at fork
    # can survive exec. Spawn from a small interpreter so the measured process
    # starts with a small address space even after a large pytest session.
    # No reset, subtraction, retries or changes to the registered job limits.
    launcher = ("import subprocess,sys; "
                "subprocess.run([sys.executable, '-m', 'university.trials.test_cuts'], "
                "check=True, timeout=120)")
    subprocess.run([sys.executable, "-I", "-S", "-c", launcher],
                   cwd=Path(__file__).resolve().parents[2], check=True, timeout=135)


def _check_recovery_in_own_process():
    d=capacity_demo(100)
    d["sections"][0]["options"].extend([option("stay","M1","R","S",95),
                                        option("move","M2","R","S",100)])
    d["teachers"].append(staff("S",["A"]))
    # The incumbent has five locked-in service obligations, all must keep operating.
    for i,period in enumerate(["M2","M3","T1","W1"]):
        k="D"+str(i)
        d["courses"].append(course(k))
        d["teachers"].append(staff(k,[k]))
        d["rooms"].append(building(k,10))
        d["sections"].append(section(k,k,[option("a",period,"R",k,10),option("b",period,k,k,10)],
                                     required=True))
        d["published"][k]="a"
    base=execute(d,mode="published")["solver"]["plan"]
    e=design(d,base,"instructor_absence","light")
    e.update(teachers=["T"],basis="specified absence")
    old=repair(d,base,e,strategies=["global"])["methods"]["global"]
    now=repair(d,base,e,strategies=["global"],service_first=True)["methods"]["global"]
    assert old["summary"]["K"]==100 and not old["change"]["combined_threshold"]
    assert old["change"]["changed_sections"]==2
    assert now["audit"]["valid"] and now["summary"]["K"]==95
    evidence = {k:now["change"][k] for k in ("changed_sections", "within_deadline",
                "within_change_limit", "victim_threshold", "newly_unserved", "recovery_s")}
    evidence.update(peak_mib=now["solver"]["peak_mib"], status=now["summary"]["status"])
    assert now["change"]["changed_sections"]==1 and now["change"]["combined_threshold"], evidence
    assert now["change"]["affected"]==100 and now["change"]["recovered"]==95
    assert now["summary"]["pass_95"] is None and not now["change"]["newly_unserved"]
    # Re-evaluate the same audited solution with an explicitly over-budget measurement.
    from ..campus.disrupt import apply
    too_large = {**now["solver"], "peak_mib":now["manifest"]["limits"]["memory_mib"]+0.01}
    _, late = signpost(apply(d,base,e),now["manifest"],too_large,affected=now["change"]["affected_ids"])
    assert late["status"]=="budget_exceeded" and late["K"]==95 and not late["threshold_met"]
    with pytest.raises(Invalid):
        execute(d,change_ceiling=-1)


def test_maximum_service_is_still_returned_when_the_new_target_is_unattainable():
    d=capacity_demo(100)
    p=execute(d,mode="published")["solver"]["plan"]
    e=design(d,p,"demand_surge","heavy")
    out=repair(d,p,e,strategies=["global"],service_first=True)["methods"]["global"]
    assert out["summary"]["N"]==110 and out["summary"]["K"]==100
    assert not out["change"]["combined_threshold"] and out["audit"]["valid"]
    assert out["solver"]["stages"][0]["value"]==-100


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required for the registered recovery regression")
    _check_recovery_in_own_process()
