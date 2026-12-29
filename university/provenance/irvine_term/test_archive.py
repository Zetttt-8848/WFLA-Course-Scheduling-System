"""Conservation, source parsing, scope and failure tests for the WebSOC archive."""
from copy import deepcopy
from itertools import product

import pytest

from ..relocations.review import NONE
from . import aliases, archive, independent, reserves, source, stats, validate

PAGE = source.PAGES[58]
HEAD = " | ".join(source.HEAD + ["Nor"] + source.TAIL)
LABEL = "In4matx 43 EXAMPLE |||||||||||||||||"
LINE = "03210 | Dis | X1 | 0 | | MW 9:00- 9:50 | LAB 3 | | 20 | 7 | 0 | 4 | 10 | A or B | | | OPEN"
NOTE = "(same as 07654 Other 100, Dis E)"


def parse(line=LINE, rest=()):
    text = [LABEL, HEAD, line, *rest]
    items = source.scan(text, PAGE, 1, True)
    independent.second_read(text, PAGE, items)
    return items[0]


def test_blank_instructor_and_repeated_title_with_extra_comment():
    rows = [LABEL, HEAD, LINE, "In4matx 61 is the same as course 07654.",
            "In4matx course numbers 65 - 70: department notice. ||||||",
            "In4matx 104A EXAMPLE |||||||||||||||||", "Additional information.",
            HEAD, LINE.replace("03210", "03211").replace(" | | MW", " | redacted"), "| MW 9:00- 9:50 |"]
    rows[-2] = rows[-2].split("redacted")[0] + "redacted"
    rows[-1] = " / redacted | MW" + LINE.split(" | | MW")[1]
    result = source.scan(rows, PAGE, 2, True)
    independent.second_read(rows, PAGE, result)
    assert [t.token for t in result] == ["43", "104A"]
    assert result[0].peers == () and result[0].clock == result[1].clock
    assert "redacted" not in repr(result)


def test_distinguish_zero_off_missing_and_early_reservations():
    normal = parse()
    off = parse(LINE.replace("7 | 0 | 4", "7 | off(2) | 4"))
    missing = parse(LINE.replace("7 | 0 | 4", "7 | n/a | 4"))
    assert normal.code == "03210" and normal.undergraduate
    assert normal.queue == 0 and off.queue is missing.queue is None
    assert off.switched_off == 2 and missing.switched_off is None
    assert normal.reserved == 10
    final = [LABEL, HEAD.replace(" | Nor", ""), LINE.replace(" | 10 | A", " | A")]
    result = source.scan(final, PAGE, 1, False)
    independent.second_read(final, PAGE, result)
    assert result[0].reserved is None
    assert stats.totals(result)["nor_sum"] is None
    assert stats.totals([off, missing])["wl_sum"] is None
    assert stats.totals([normal])["wl_sum"] == 0


@pytest.mark.parametrize("token,division", [
    ("1", "lower"), ("H99A", "lower"), ("D100", "upper"), ("199", "upper"),
    ("200", "other"), ("699T2", "other"), ("5951", "other"),
])
def test_level_and_no_inference_of_student_standing(token, division):
    row = parse()._replace(token=token)
    assert row.division == division == independent.division(PAGE, token)
    assert not hasattr(row, "year")
    other = row._replace(page=source.POSITIONS["CampRec_85"], kind="Act")
    assert not other.undergraduate
    assert other.division == "recreation"


@pytest.mark.parametrize("fault", [
    ["Code | Type | Sec", LINE],
    [HEAD, LINE.replace("03210", "3210")],
    [HEAD, LINE.replace("A or B", "A + B")],
    [HEAD, LINE.replace(" | 7 |", " | -1 |")],
    [HEAD, LINE.replace(" | 7 |", " | 7 / 12 |")],
    [HEAD, LINE.replace(" | 7 |", " | 7 / 12 |"), "(same as 03210)"],
    [HEAD, LINE.replace(" | 7 |", " | 7 / 12 |"), NOTE, NOTE],
    [HEAD, LINE.replace(" | 7 |", " | 7 / 12 |"), "same as 07654 in a comment"],
    [HEAD, LINE.replace("7 | 0 | 4", "7 | off | 4")],
    [HEAD, LINE.replace(" | 10 |", " | |")],
    [HEAD, LINE.replace("OPEN", "Removed")],
    [HEAD, LINE, LINE],
])
def test_corruption_lost_notes_and_malformed_headers(fault):
    with pytest.raises(ValueError):
        source.scan([LABEL, *fault], PAGE, 1, True)


def test_index_conserves_empty_page_and_checks_unit():
    rows = [source.Page(1, "School A", "Subject", "S", 0, "S_05")]
    assert source.sizes(["School A ||", "Subject (S) | 0 classes"], rows) == [0]
    assert source.scan([], rows[0], 0, False) == []
    with pytest.raises(ValueError):
        source.sizes(["School B ||", "Subject (S) | 0 classes"], rows)
    with pytest.raises(ValueError):
        source.sizes(["School A ||"], rows)


def test_complete_cliques_before_capacity_deduplication():
    first = parse(LINE.replace(" | 7 |", " | 7 / 12 |"), [NOTE])
    next_one = first._replace(code="07654", peers=(first.code,), own=5, token="203")
    agreed = aliases.clusters([first, next_one])
    assert not agreed[0].flags and agreed[0].family == "mixed"
    figures = aliases.summary(agreed)
    assert figures["aligned_repeated_sum"] == 40 and figures["aligned_once_sum"] == 20
    assert figures["authorized_free_seats"] is None
    disputed = next_one._replace(cap=30, own=6, status="FULL", clock="TBA")
    cells = aliases.summary(aliases.clusters([first, disputed]))
    assert cells["aligned_max"] == 0
    assert cells["declared_flags"] == dict(different_cap=1, different_status=1,
                                           different_clock=1, enrollment_residual=1)
    assert not aliases.clusters([first])[0].closed
    incoming = next_one._replace(peers=(), combined=None, token="100")
    one_way = aliases.census([first, incoming], source.PAGES)
    assert one_way["all"]["closed"] == 0 and one_way["all"]["ug_incoming_only"] == 1
    validate.compare_aliases(one_way, stats.totals([first, incoming]))
    one_way["all"]["ug_incoming_only"] = 0
    with pytest.raises(ValueError):
        validate.compare_aliases(one_way, stats.totals([first, incoming]))
    malformed = aliases.clusters([first, next_one._replace(peers=("07777",))])
    assert not malformed[0].closed and len(malformed[0].rows) == 2
    assert malformed[0].absent == ("07777",)
    assert aliases.summary(malformed)["aligned_max"] == 0
    with pytest.raises(ValueError):
        aliases.clusters([first, first])


def test_independent_reader_detects_changed_counts():
    tagged = parse()
    for fault in (dict(own=6), dict(token="44"), dict(requests=3),
                  dict(queue=None), dict(reserved=0), dict(peers=("12345",)), dict(limit="A and B")):
        with pytest.raises(ValueError):
            independent.second_read([LABEL, HEAD, LINE], PAGE, [tagged._replace(**fault)])


def test_all_small_reserved_seat_intervals():
    for cap in range(7):
        for used, quota in product(range(cap+1), repeat=2):
            # Surviving ordinary registrations when every incumbent stays.
            # A physical seat can be used by at most one person.
            cases = []
            for new in range(used+1):
                held = max(0, quota-new)
                cases.append(max(0, cap-used-held))
            assert reserves.conditional(cap, quota, used, "OPEN") == (min(cases), max(cases))
            assert reserves.conditional(cap, quota, used, "NewOnly") == (0, 0)
    for bad in ((10, None, 3, "OPEN"), (10, 2, 20, "OPEN"), (10, 20, 1, "OPEN"),
                (10, 2, True, "OPEN"), (10, 0, 2, "Waitl")):
        assert reserves.conditional(*bad) is None


def test_changes_do_not_link_reassigned_codes():
    a = parse()
    b = a._replace(code="01888")
    c = a._replace(code="01999")
    now = [a._replace(cap=15, own=2, clock="TBA", place="TBA"),
           b._replace(section="Y2"), c._replace(code="10000")]
    changes = stats.transition([a, b, c], now)
    assert changes["stable"] == changes["reassigned"] == 1
    assert changes["earlier_only"] == changes["later_only"] == 1
    assert changes["clock_or_room"] == changes["clock"] == changes["room"] == 1
    assert changes["before_own"] == 7 and changes["after_own"] == 2


def test_relational_check_rejects_edited_page():
    item = parse()
    by_page = [stats.totals([item] if p == PAGE else []) for p in source.PAGES]
    obs = {"by_page": by_page, "links": aliases.census([item], source.PAGES)}
    independent.relational(source.PAGES, [item], obs)
    by_page[item.page-1]["requests"] += 1
    with pytest.raises(ValueError):
        independent.relational(source.PAGES, [item], obs)


def test_frozen_cse_common_margins_and_no_acceptance():
    from .report import check
    check()
    data = archive.load()
    assert {p.abbreviation for p in source.PAGES
            if sum(other.abbreviation == p.abbreviation for other in source.PAGES) > 1} == {"CSE", "Psych"}
    assert len({p.unit for p in source.PAGES}) == 17
    assert [s["total"]["codes"] for s in data["archive"]] == [10720, 10740, 10752, 10705]
    assert [s["total"]["ug"] for s in data["archive"]][-2:] == [6008, 5916]
    assert [s["total"]["below"] for s in data["archive"]][-2:] == [260, 776]
    assert data["archive"][-1]["links"]["undergraduate"]["closed"] == 368
    assert data["archive"][-1]["links"]["undergraduate"]["missing_references"] == 6
    assert data["archive"][0]["links"]["undergraduate"]["ug_incoming_only"] == 2
    assert data["archive"][1]["total"]["requests"] == 217
    assert data["archive"][1]["total"]["own"] == 214
    assert data["changes"][-1]["stable"] == 5700
    assert data["reservations"]["model"]["continuing_min"] == 36
    assert data["reservations"]["model"]["continuing_max"] == 90
    progress = list(archive.progress_rows())
    assert len(progress) == len({r["scenario_id"] for r in progress}) == 4
    assert all(all(r[k] is None for k in NONE) and r["evidence_type"] == "real_partial"
               and r["status"] == "reference_only" for r in progress)


@pytest.mark.parametrize("path,value", [
    (("N",), 5916), (("pass_95",), False),
    (("archive", 3, "total", "wl_sum"), 0), (("archive", 2, "by_page", 0, "codes"), 202),
    (("archive", 2, "by_unit", "School of Humanities", "requests"), 0),
    (("archive", 3, "links", "all", "authorized_free_seats"), 38),
    (("archive", 2, "links", "all", "components"), 1),
    (("archive", 3, "cse_replay"), "0"*64),
    (("changes", 2, "later_only"), 0),
    (("reservations", "model", "continuing_min"), 37),
    (("reservations", "may", "held_each"), 0),
])
def test_release_tampering(path, value):
    data = deepcopy(archive.load())
    p = data
    for k in path[:-1]:
        p = p[k]
    p[path[-1]] = value
    with pytest.raises(ValueError):
        validate.review(data)
