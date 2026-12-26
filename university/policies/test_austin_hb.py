import os
import pytest

from . import austin, austin_hb as hb


HTML = """<table><thead><tr>
<th>Semester</th><th>Course</th><th>Unique</th><th>Section Title</th>
<th>Instructor(s)</th><th>CV(s)</th><th>Syllabus</th><th>Survey</th>
</tr></thead><tbody>
<tr><td>2026 Fall</td><td>CH  301C</td><td>01350</td><td>Ignore</td><td>Ignore</td>
<td></td><td></td><td></td></tr>
<tr><td>2026 Fall</td><td>CH  301</td><td>01355</td><td>Ignore</td><td>Ignore</td>
<td><a href="/private/cv/">Ignore</a></td>
<td><a href="/apps/student/coursedocs/courses/nlogon/download/12345/">View</a></td>
<td><a href="/surveys/">Ignore</a></td></tr></tbody></table>"""


def test_column_selection_and_suffix_handling():
    rows = hb.parse("CH 301", HTML)
    assert len(rows) == 1 and rows[0]["unique"] == "01355"
    assert rows[0]["kind"] == "ut_document" and rows[0]["line"] == 2
    assert rows[0]["url"].endswith("/12345/")
    assert b"Ignore" not in hb.serialize(rows)
    assert "department=CH+" in hb.query("CH 301")
    assert "department=C+S" in hb.query("C S 312")
    with pytest.raises(ValueError):
        hb.parse("CH 301", HTML.replace("12345/", "12345/?secret=1"))
    with pytest.raises(ValueError):
        hb.parse("CH 301", HTML.replace("Syllabus", "Survey"))
    with pytest.raises(ValueError):
        hb.parse("CH 301", HTML.replace("courses/nlogon/", "unknown/"))
    with pytest.raises(ValueError):
        hb.query("OTHER")


def test_unknown_not_cancelled():
    docs = hb.parse("CH 301", HTML)
    rows = [{"course": "C S 312", "unique": "01355"}, {"course": "CH 301", "unique": "01356"}]
    joined = list(hb.compare(rows, docs))
    assert len(joined) == 3 and all(item["cancelled"] is None for item in joined)
    assert {item["status"] for item in joined} == {"print_only", "document_only"}
    with pytest.raises(ValueError):
        list(hb.compare(rows, docs + docs))
    assert hb.summary()["core_status"] == {"both": 647, "document_only": 24, "print_only": 56}
    assert hb.summary()["core_url_types"] == {"ut_document": 295, "simple_syllabus": 38}
    assert next(hb.progress_rows())["evidence_type"] == "real_partial"


def test_local_hb_index():
    original = os.environ.get("WFLA_AUSTIN_PRINT")
    path = os.environ.get("WFLA_AUSTIN_HB")
    if not (original and path):
        pytest.skip("Provide WFLA_AUSTIN_PRINT and WFLA_AUSTIN_HB for a full local join")
    docs = hb.sections(path)
    rows = austin.sections(original)
    assert len(docs) == len({r["unique"] for r in docs}) == 699
    assert hb.statistics(rows, docs) == hb.summary()
    joined = list(hb.compare(rows, docs))
    assert len(joined) == 727
    assert {r["unique"] for r in joined if r["course"] == "BIO 311C" and r["status"] == "document_only"} == {
        "51593", "51594"}
    assert next(d for d in docs if d["unique"] == "51725")["url"].endswith("/17364720/")
