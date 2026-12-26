"""No implicit component mergers across slash labels."""
from collections import Counter, defaultdict
from . import berkeley_joint as joint


def test_course_references_and_annotation_chain():
    survey = list(joint.coverage())
    assert len(survey) == 96 and all(r["term_evidence"] for r in survey)
    assert [r["course"] for r in survey if r["indexed_only"]] == ["ELENG 98"]
    assert len({k for r in survey for k in r["timetable_ccns"]}) == 775
    assert len({k for r in survey for k in r["aligned_ccns"]}) == 142
    ledger = defaultdict(list)
    rows = list(joint.listings())
    assert len(rows) == 108
    for row in rows:
        assert row["pooled_capacity"] is None and row["joint_instruction"] is None
        for ref in row["sources"]:
            assert ref["url"] == f'https://www2.eecs.berkeley.edu/Courses/{ref["code"]}/'
            ledger[ref["code"]].append(ref["row"])
    assert sum(map(len, ledger.values())) == 142
    assert all(sorted(v) == list(range(1, len(v)+1)) for v in ledger.values())
    assert sum(len(r["members"]) > 1 for r in rows) == 33
    missing, = [m for r in rows for m in r["members"] if m["ccn"] is None]
    assert (missing["course"], missing["printed_section"]) == ("COMPSCI 198", "152")
    assert len([r for r in rows if len(r["members"]) == 4]) == 1
    assert all(ref["indexed_only"] for r in rows for ref in r["sources"] if ref["code"] == "EE98")


def test_joint_lookup_with_multiple_meetings_and_exceptions():
    pairs = list(joint.pair_audit())
    assert Counter(r["evidence"] for r in pairs) == {
        "listed_together": 37, "other_components_listed_together": 97,
        "catalog_alias_only": 5, "same_course_only": 1, "room_clock_only": 12}
    assert all(r["joint_instruction"] is None and r["confirmed_conflict"] is None for r in pairs)
    def evidence(a, b):
        return [r["evidence"] for r in pairs if {r["left"]["ccn"],r["right"]["ccn"]} == {a,b}]
    assert evidence("34233","34236") == ["listed_together"] * 2
    assert evidence("34231","34234") == ["other_components_listed_together"]
    assert evidence("29370","29219") == ["catalog_alias_only"]
    assert evidence("29204","29219") == ["room_clock_only"]
    assert evidence("29358","29210") == ["other_components_listed_together"]
    assert evidence("29213","29891") == ["listed_together"]
    assert evidence("32394","32164") == ["listed_together"]
    assert evidence("29650","29880") == ["same_course_only"]
