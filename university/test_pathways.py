from .pathways import grouped_directory,progress_rows,periods
from .catalogs.model import PRIMARY


def test_chart_aliases_are_cross_listed_not_double_demand():
    group=grouped_directory("mit.edu")
    merged=next(r for r in group if r["code"]=="6-4")
    assert len(group)==54 and len(merged["unit_ids"])==len(merged["program_ids"])==2
    # Shared code but different degrees or departments on a single UCLA page.
    assert len([r for r in grouped_directory("ucla.edu") if r["code"]=="0452"])==2


def test_grid_study_does_not_infer_year_from_terms():
    rows=list(periods())
    assert sum(len(c[4]) for p in rows for c in p["cells"])==13536
    assert sum(p["check"]=="difference" for p in rows)==3
    assert all(p["year"] is None for p in rows if p["school_id"]=="nyu.edu")
    assert sum(r["coverage"]["inspected"] for r in progress_rows())==741


def test_fifth_and_sixth_year_supplement():
    from .pathways import periods, supplemental_progress, more_plans
    assert sum(r["tables"] for r in more_plans())==119
    assert sum(r["linked_codes"] for r in more_plans())==2613
    assert {"Fifth Year","Sixth Year"}<={r["year"] for r in periods("rice.edu",supplement=True)}
    assert len(list(supplemental_progress()))==31
