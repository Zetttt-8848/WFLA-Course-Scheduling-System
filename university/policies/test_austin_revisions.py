import os
import pytest

from . import austin, austin_hb, austin_neuro as neuro, austin_revisions as revision


def old_case(course="BIO 311C", unique="51725"):
    return dict(unique=unique, course=course, meetings=[
        dict(index=1, days="MWF", start="12:00", end="13:00", building="GEA", room="105",
             dates=austin.regular_dates("MWF"), candidate_dates=austin.regular_dates("MWF"), teachers=["T"]),
        dict(index=2, days="W", start="12:00", end="13:00", building="PAR", room="101",
             dates=austin.regular_dates("W"), candidate_dates=austin.regular_dates("W"), teachers=[])])


def test_overlay_is_separate_and_non_propagating():
    record = old_case()
    assert len(list(neuro.conflicts(record))) == 1
    revised = revision.overlay([record])[0]
    assert not list(neuro.conflicts(revised))
    assert record["meetings"][1]["room"] == "101"
    second = revised["meetings"][1]
    assert second["teachers"] == [] and second["room"] == "1.222"
    assert second["start"] == "16:00" and second["end"] == "17:00"
    assert second["document_page"] == 3
    shifted = revision.overlay([old_case(unique="51735")])[0]["meetings"][1]
    assert shifted["candidate_dates"] == austin.regular_dates("R")
    assert shifted["candidate_dates"] != old_case()["meetings"][1]["dates"]
    with pytest.raises(ValueError):
        revision.overlay([old_case(course="BIO 311D")])


def test_sensitivity_only():
    related = old_case(unique="51410")
    extra = old_case("E S 277K", "15375")
    assert revision.overlay([related, extra]) == [related, extra]
    aa, bb = revision.overlay([related, extra], allow_related=True, allow_component_replacement=True)
    assert aa["meetings"][1]["room"] == "2.124"
    assert len(bb["meetings"]) == 1 and bb["print_components"] == 2
    assert len(revision.DIGESTS) == 4
    assert next(revision.progress_rows())["evidence_type"] == "real_partial"


def test_local_conflict_ledger():
    path = os.environ.get("WFLA_AUSTIN_PRINT")
    docs = os.environ.get("WFLA_AUSTIN_HB")
    if not (path and docs):
        pytest.skip("Provide both WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB")
    rows = austin.sections(path)
    evidence = list(revision.checks(rows, austin_hb.sections(docs)))
    assert len(evidence) == 23
    assert [s["unique"] for s in evidence if s["status"] == "direct" and s["changed"]] == [
        "51725", "51730", "51735", "62810", "62815"]
    assert sorted(s["unique"] for s in evidence if s["original_overlap"]) == list(revision.CONFLICTS)
    altered = revision.overlay(rows)
    assert len(altered) == len(rows)
    assert sorted(r["unique"] for r in altered if r["unique"] in revision.CONFLICTS and
                  list(neuro.conflicts(r))) == ["15375", "39285", "39290"]
    assert not neuro.statistics(altered)["internally_overlapping"]
