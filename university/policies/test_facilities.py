from university.baseline.replay import population
from university.policies.facilities import inventory, progress_rows, tables
from university.policies.offerings import rooms, school_ids


def test_differentiate_unknown_and_unavailable():
    assert set(school_ids()) == {s["domain"] for s in population()}
    data = {r["school_id"]: r["coverage"] for r in progress_rows()}
    assert set(data) == set(school_ids())
    for d in data.values():
        assert 0 < d["with_capacity"] <= d["room_records"]
        assert d["verified_free_rooms"] is d["verified_enrollment_limits"] is None
        assert d["verified_eligible_students"] is d["official_teaching_rooms"] is None
    wi = data["wisc.edu"]
    assert wi["listed_in_service"] == 356
    assert wi["listed_offline"] == 5
    assert wi["with_service_flag"] == wi["room_records"] == 361
    assert wi["section_keys"] is None
    assert data["ucla.edu"]["listed_offline"] is None
    assert data["ucla.edu"]["room_records"] == 190
    assert data["northwestern.edu"]["room_records"] == 118
    assert data["ucsd.edu"]["room_records"] == 139


def test_capacity_is_separate_from_status_and_scope():
    assert any(x["service"] == "Offline" and x["capacity"] == 316 for x in rooms("wisc.edu"))
    assert all(x["building"] != "Jacksonville" for x in rooms("ufl.edu"))
    assert next(x for x in rooms("ufl.edu") if x["room"] == "0129" and
                x["building"] == "Rogers Hall")["capacity"] == 44
    assert next(x for x in rooms("cmu.edu") if x["room_id"] == "tep | 1308")["capacity"] is None
    assert inventory("cmu.edu")["with_capacity"] == 534
    assert next(x for x in rooms("mit.edu") if x["room_id"] == "48 | 316")["capacity"] is None


def test_xlsx_shapes():
    sheets = tables()
    assert len(sheets["逐校资料"]) == len(school_ids()) + 1
    assert len(sheets["逐室证据"]) == 1 + sum(len(list(rooms(s))) for s in school_ids())
    assert all(len(r) == len(rows[0]) for rows in sheets.values() for r in rows)
