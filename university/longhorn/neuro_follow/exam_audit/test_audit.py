"""A missing clock remains a hold even if the regular template supplies one."""

from collections import Counter
from copy import deepcopy
import csv

import pytest

from . import BASE, progress_rows
from .audit import export, indices, load, records, summary
from .__main__ import tables


@pytest.fixture(scope="module")
def review():
    source = load()
    return source, records(source)


def test_reference_counts_have_no_simulation_or_validated_rate():
    row, = progress_rows()
    assert row["evidence_type"] == "real_partial" and row["status"] == "reference_only"
    assert row["pass_95"] is None and "K" not in row and "N" not in row
    values = row["coverage"]
    assert values["syllabus_links"] == 7 and values["different_pdfs"] == 5
    assert values["incomplete_or_contradictory_numbers"] == 30 and values["registrar_lookup_assignment"] is None


@pytest.mark.parametrize("corruption", ["duplicates", "negative", "missing", "imputation", "term", "rate"])
def test_refuse_altered_crosswalk(review, corruption):
    info = deepcopy(review[0])
    if corruption == "duplicates":
        info["papers"]["17415946"]["indices"] = info["papers"]["17415943"]["indices"]
    elif corruption == "negative":
        info["papers"]["17365981"]["indices"][0] = -1
    elif corruption == "missing":
        del info["papers"]["17364720"]
    elif corruption == "imputation":
        info["registrar_assignment"] = ["08:00", "10:00"]
    elif corruption == "term":
        info["term"] = "2025-fall"
    else:
        info["pass_95"] = True
    with pytest.raises(ValueError):
        indices(info)
    with pytest.raises(ValueError):
        records(info)


def test_pairing_and_zero_exposures(review):
    source, rows = review
    assert tables(source, rows) in (BASE / "README.md").read_text("utf8")
    assert Counter(r["document"] for r in rows) == {key: 216 for key in source["papers"]}
    assert len(rows) == 1512 and all(v["pass_95"] is None for v in rows)
    s = summary(rows)
    assert [sum(v[key] for v in s.values()) for key in (
        "exposed", "restored", "outstanding", "no_protected_option", "with_option",
        "also_p95_ticket", "also_p98_change")] == [2344, 652, 1692, 1590, 102, 204, 102]
    assert {key for key, v in s.items() if not v["exposed"]} == {"17415943", "17415946", "17364720"}
    assert {key for key, v in s.items() if v["outstanding"]} == {"17365981", "17363246"}
    assert s["17363246"]["outstanding"] == 1408 and s["17365981"]["outstanding"] == 284
    for key, expected in [("17363246", (1510, 5530, 0)), ("17365981", (284, 1136, 284))]:
        assert tuple(s[key][k] for k in ("other_known", "other_unknown", "same_day")) == expected
    with pytest.raises(ValueError):
        summary(rows[:-1] + [rows[0]])
    with pytest.raises(ValueError):
        summary(rows[:-1])


def test_local_export(review, tmp_path):
    path = tmp_path / "exposures.csv"
    export(review[1], path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        records_out = list(csv.DictReader(f))
    assert len(records_out) == 1512
    assert all(row["pass_95"] == "" and row["evidence_type"] == "public_simulation" for row in records_out)
