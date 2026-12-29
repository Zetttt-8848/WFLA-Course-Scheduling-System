"""Palette experiments keep the original baskets and use one seeded stream per case."""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import os
import shutil
import subprocess
import sys
from time import monotonic_ns

import pytest

from . import cluster_study as study, projection
from .audit import audit, rebuild, reconcile, fingerprint

HERE = Path(__file__).parent


def graph(rows):
    flags = ["0"]*len(rows)
    g = study.coloring.build(rows,flags,"bracket")
    ref = rebuild(rows,flags,"bracket")
    reconcile(ref,g)
    return g,ref


def test_grid_includes_previously_unsolved_and_excluded_cases():
    assert len(list(study.cases()))==16
    assert [x["slots"] for x in study.cases() if x["scope"]=="bracket"]==[*range(15,22),24]
    assert [x["slots"] for x in study.cases() if x["scope"]=="joint"]==list(range(24,32))
    assert study.SPEC["basis"]==projection.registry(study)["basis"]


def test_all_small_edges_and_repeated_memberships():
    node=shutil.which("node")
    assert node,"Install Node.js for the historical slot tests"
    p = subprocess.run([node,str(HERE/"cluster_checks.js")],stdout=subprocess.PIPE,timeout=90,
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0,check=True)
    assert p.stdout.startswith(b"1024 simple graphs")


def test_paired_clear_assignment_can_be_balanced_with_no_spurious_losses():
    # This test measures two process high-water marks. On Linux, exec can
    # inherit the resident size at fork from an unrelated earlier test.
    # Launch from a small interpreter. Keep both budgets and all checks.
    launcher = ("import subprocess,sys; "
                "subprocess.run([sys.executable, '-m', 'university.ithaca.test_clusters'], "
                "check=True, timeout=210)")
    subprocess.run([sys.executable, "-I", "-S", "-c", launcher], cwd=HERE.parents[1],
                   check=True, timeout=225,
                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)


def _balanced_case():
    rows = [(0,1),(1,2),(2,3),(3,4),(3,0),(4,)] + [(4,)]*4
    g, ref = graph(rows)
    k = 3
    case = dict(scope="bracket",slots=k)
    assert study.saturation(g,k)==study.coloring.unrestricted(g,"saturation")
    row = projection.timed(study,g,ref,(0,1),case)
    projection.status(row,case,study)
    assert row["in_time"] and row["error"] is None, {
        key:row.get(key) for key in ("elapsed_ns","peak_mib","parent_mib","error")}
    result=row["result"]
    assert result["status"]=="clear" and not result["final"]["edges"]
    assert result["trace"]["core"]==0 and result["balance"]
    assert row["peak_mib"]==row["parent_mib"]+result["worker_mib"]
    corrupt=deepcopy(row)
    corrupt["result"]["final"]["totals"]["lost"]=1
    corrupt["receipt"]=fingerprint(corrupt["result"])
    with pytest.raises(ValueError):
        projection.status(corrupt,case,study)
    over=deepcopy(row)
    over["parent_mib"]=projection.MEMORY+1
    over["peak_mib"]=over["parent_mib"]+result["worker_mib"]
    with pytest.raises(ValueError):
        projection.status(over,case,study)
    over["in_time"]=False
    projection.status(over,case,study)


def test_infeasible_complete_graph_and_cutoff_repeat(monkeypatch):
    monkeypatch.setattr(study,"STEPS",2200)
    monkeypatch.setattr(study,"GENERATIONS",5)
    rows = list(combinations(range(6),2))+[(0,1,2,3),(3,2,1,0),(1,3,5),(5,6)]
    g, ref = graph(rows)
    case = dict(scope="bracket",slots=3)
    for start in [None,monotonic_ns()-158*10**9]:
        result=study.execute(g,ref,tuple(range(6)),case,start=start)
        study.check(result,case)
        assert result["status"]=="unresolved" and result["balance"] is None
        assert result["trace"]["reason"]==("steps" if start is None else "wall")
        assert result["final"]["totals"]["people"]==len(rows)
        assert result["trace"]["peeled"]==1
        repeated=study.execute(g,ref,tuple(range(6)),case,record=result)
        for record in [result,repeated]:
            del record["worker_mib"]
        assert result==repeated


def test_worker_cannot_forge_zero_or_drop_a_class(monkeypatch):
    g, ref = graph([(0,1),(1,2),(2,0)])
    case=dict(scope="bracket",slots=2)
    monkeypatch.setattr(study,"run_child",lambda *args:dict(assignment=[0,1],trace={},worker_mib=1))
    failed=projection.timed(study,g,ref,(0,1),case)
    assert not failed["in_time"] and failed["error"]=="ValueError" and "receipt" not in failed
    assert all(failed[k] is None for k in projection.UNSCORED)
    with pytest.raises(ValueError):
        audit(ref,(1,0,True),2)


if __name__=="__main__":
    _balanced_case()
