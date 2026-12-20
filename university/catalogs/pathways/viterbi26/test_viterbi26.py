import pytest

from . import records as r
from .policies import evidence


def test_verified_diagrams_and_non_degree_slots():
    s = r.verify()
    assert (s["files"], s["pdf_pages"], s["paths"], s["linked_directory_ids"]) == (16, 28, 33, 24)
    assert (s["full_grids"], s["all_years_with_code_paths"], s["all_years_with_code_ids"]) == (21, 20, 14)
    assert (s["year_term_blocks"], s["cells"], s["coded_cells"], s["unassigned_cells"]) == (219, 1090, 677, 2)
    assert s["tested_programs"] is None and s["modeled_programs"] is None
    assert r.cell(1, "@GE-C+ENE415")["kind"] == "mixed_choice"
    assert r.cell(1, "ASTE490/ASTE491:1")["kind"] == "slash_review"
    assert r.cell(1, "CSCI103L")["codes"] == ["CSCI 103L"]
    assert r.cell(1, "!ENGR102:2")["recommended"]
    for malformed in ("CSCI", "CS 102", "@", "EE109:4-2", "EE109+EE109", "EE109+EE110/EE112"):
        with pytest.raises(ValueError):
            r.cell(1, malformed)


def test_ai_separate_from_business_and_prior():
    ps = r.load_paths()
    ai = [p for p in ps if p["chart_file"] == "AI"]
    assert len(ai) == 4 and {p["name"] for p in ai} == {"Artificial Intelligence (BS)"}
    assert {p["prior_id"] for p in ai} == {None}
    assert len({p["program_id"] for p in ai}) == 1
    assert all(not item["codes"] for t in ai[0]["terms"][-2:] for item in t["items"])
    assert {q["fields"]["choose"] for q in evidence() if q["file"] == "AI"} == {1, 4}
    assert all("EIS 370" in [c for i in r.grid(p).values() for c in i["codes"]] for p in ai)
    assert [len(list(r.term_options(i))) for i in range(1, 5)] == [21, 22, 33, 33]
    assert len(list(r.term_options(2, "spring"))) == 23
    with pytest.raises(ValueError):
        list(r.term_options(True))


def test_preserve_disagreements_and_missing():
    ps = r.load_paths()
    mech, = [p for p in ps if p["folio"] == 34 and p["panel"] == 2]
    assert [i["codes"] for i in mech["unplaced"]] == [["MATH 245"], ["PHYS 152L"]]
    assert len(mech["terms"][0]["items"]) == 2
    assert sum(1 for i in r.grid(mech).values() if i["units"] == "3") == 2
    rows = list(r.compare(ps))
    assert (len(rows), sum(d["label_change"] for d in rows), sum(d["units_change"] for d in rows)) == (991, 50, 14)
    assert sum(d["label_change"] or d["units_change"] for d in rows) == 57
    assert (sum(d["row_added"] for d in rows), sum(d["row_removed"] for d in rows)) == (0, 1)
    g = [x for x in evidence() if x["rule"] == "department_grade_list"]
    assert sum(bool(row["fields"]["differences_excluding_suffixes"]) for row in g) == 3
    assert all(x["effective_cohort"] is None for x in evidence())


def test_workbook_scope_and_progress():
    data = r.tables(r.load_paths())
    for name, size in [("培养图", 33), ("逐格记录", 1090), ("逐格对照", 991), ("规则线索", 35)]:
        assert len(data[name]) == 1 + size
    assert all(len({len(row) for row in rows}) == 1 for rows in data.values())
    row, = list(r.progress_rows())
    assert row["evidence_type"] == "real_partial" and row.get("pass_95") is None
