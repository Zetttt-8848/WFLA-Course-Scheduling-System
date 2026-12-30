"""No new clock, capacity or group assignment follows from an accessible document."""

from copy import deepcopy

import pytest

from . import BASE, coverage, load, progress_rows
from .__main__ import table


def test_bridge():
    data = load()
    assert table(data) in (BASE / "README.md").read_text("utf8")
    s = coverage(data)
    assert s["combined_direct_urls"] == s["earlier_direct_urls"] + 10 == 295
    assert s["combined_direct_numbers"] == 597 and s["newly_linked_numbers"] == 17
    assert s["indexed_numbers"] == s["combined_direct_numbers"] + s["indirect_numbers_outside_direct_batch"] == 671
    assert s["different_pdfs"] == 141 and s["pdf_pages_with_repeats"] == 4878 and s["different_pdf_pages"] == 1360
    assert s["unreadable_text_numbers"] == 8 and s["matching_lab_file_links"] == 140
    assert s["official_lab_group_assignments"] is None and s["enrolled_students"] is None
    assert data["receipts"]["17379118"]["sha256"] == data["receipts"]["17759353"]["sha256"]
    row, = progress_rows()
    assert row["pass_95"] is None and row["status"] == "reference_only" and "N" not in row


@pytest.mark.parametrize("change", ["scope", "missing", "old", "lab", "gap", "double", "term"])
def test_tamper(change):
    copy = deepcopy(load())
    items = copy["receipts"]
    if change == "scope":
        copy["pass_95"] = False
    elif change == "missing":
        del items["17376821"]
    elif change == "old":
        copy["earlier_sha256"] = "0"*64
    elif change == "lab":
        items["17795433"]["sha256"] = "f"*64
    elif change == "gap":
        items["17379118"]["previous"] = "transport_incomplete"
    elif change == "double":
        items["17793857"]["baseline_content"] = False
    else:
        copy["term"] = "2025-fall"
    with pytest.raises(ValueError):
        coverage(copy)
