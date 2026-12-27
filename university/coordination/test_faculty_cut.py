"""Capacity cuts certify counts and never dictate which class must close."""
from copy import deepcopy

import pytest

from ..campus.schema import Invalid
from . import faculty_cut as cut, faculty_cut_cases as checks


@pytest.fixture(scope="module")
def miniatures():
    return {r["name"]: r for r in checks.miniatures()}


def test_all_small_graphs_and_multiplicities():
    assert checks.graphs() == sum(2 ** (n * m) * 3 ** m for n in range(4) for m in range(4))
    assert checks.unions() == sum(2 ** (n * m) * (m + 1) for n in range(4) for m in range(4))


def test_no_single_class_must_close(miniatures):
    case = miniatures["redundant"]
    assert case["full_grids"] == 2 and case["maximum"] == 3
    assert case["methods"]["load"]["deficit"] == 1
    assert case["methods"]["load"]["global_loss"]["min_unserved"] == 0
    assert miniatures["team"]["maximum"] < miniatures["team"]["methods"]["load"]["overall_upper"]


def test_memberships_count_people_once(miniatures):
    row = miniatures["duplicate"]["methods"]["load"]
    assert row["global_loss"]["min_incidence"] == 6
    assert row["global_loss"]["max_pair_overlap"] == 3
    assert row["global_loss"]["min_unserved"] == 3
    assert not row["protectable_by_cut"] and row["affected_upper"] is None
    assert cut.union_floor({"A", "B"}, 2, [["A", "A", "B"], ["A"]])["min_unserved"] == 2


def test_all_contact_limits_and_withdrawn_staff(miniatures):
    for name in ("term", "daily", "weekly"):
        case = miniatures[name]
        assert case["methods"]["count"]["deficit"] == 0
        assert case["methods"]["load"]["deficit"] == 1
        assert case["methods"]["load"]["overall_upper"] == case["maximum"] == 2
    assert miniatures["variable"]["maximum"] == 3
    assert miniatures["withdrawal"]["maximum"] == 1
    assert miniatures["finished"]["omitted"]["potentially_finished"] == 1
    assert miniatures["finished"]["maximum"] == 3


def test_invalid_input_and_resource_limits():
    d = checks.redundant()
    with pytest.raises(TimeoutError):
        cut.diagnose(d, seconds=0)
    with pytest.raises(Invalid):
        cut.diagnose(d, absent={"outside"})
    with pytest.raises(Invalid):
        cut.diagnose(d, affected={"outside"})
    with pytest.raises(Invalid):
        cut.diagnose(d, cutoff="2030-01-01")
    with pytest.raises(Invalid):
        cut.matching({"A": ["T"]}, {"T": -1})
    with pytest.raises(Invalid):
        cut.union_floor({"A"}, 2, [])


def test_matching_and_cut_both_required():
    edges, caps = {"X": ["T"], "Y": ["T"]}, {"T": 1}
    answer = cut.matching(edges, caps)
    assert cut.verify_matching(edges, caps, answer)
    altered = deepcopy(answer)
    altered["sections"].pop()
    with pytest.raises(Invalid):
        cut.verify_matching(edges, caps, altered)
    altered = deepcopy(answer)
    altered["assignment"] = {"X": "T", "Y": "T"}
    with pytest.raises(Invalid):
        cut.verify_matching(edges, caps, altered)


def test_private_diagnostic_and_replay(tmp_path, capsys):
    import json
    from . import faculty_cut_cli as cli
    raw, event, record = (tmp_path / n for n in ("input.json", "shock.json", "local.json"))
    doc = checks.redundant()
    raw.write_text(json.dumps(doc), "utf8")
    event.write_text(json.dumps({"absent": ["T"], "affected": ["P1"]}), "utf8")
    args = ["--input", str(raw), "--event", str(event), "--record", str(record)]
    cli.main(args)
    output = capsys.readouterr().out
    assert "P1" not in output and '"T"' not in output
    assert json.loads(output)["pass_95"] is None
    cli.main([*args, "--verify"])
    assert capsys.readouterr().out == output
    doc["students"][0]["year"] = "4"
    raw.write_text(json.dumps(doc), "utf8")
    with pytest.raises(SystemExit) as fault:
        cli.main([*args, "--verify"])
    assert fault.value.code == 2
