"""Fake labels only. No network or raw profile identifiers."""
from __future__ import annotations

import json

from bs4 import BeautifulSoup
import pytest

from . import profile_check as pc


def soup(source):
    return BeautifulSoup(source, "html.parser")


@pytest.fixture
def fixtures():
    pages, portal = {}, {}
    for k, (subject, _, when, room) in pc.ROWS.items():
        ref = "fake-shared" if k not in ("21852", "21868") else "fake-other"
        values = dict(ccn=k, times=when, location=room,
                      **{"field-instructors": "TEST CREDIT" if ref == "fake-shared" else "SAMPLE OTHER"})
        markup = "<title>"+pc.title(k)+" | Department</title>"
        for name, item in values.items():
            if item is not None:
                markup += (f"<div class='field--name-{name}'><div class='field__item'>"
                           f"{item}</div></div>")
        if k != "21868":
            markup += ("<div class='view-ucb-class-instructors'>"
                       f"<div class='view-mode--teaser_faculty' about='/{ref}'></div></div>")
        pages[k] = soup(markup)
        if k in pc.PAIR:
            day, start, end = pc.MEETINGS[k]
            record = dict(course="ECON "+subject, term="Fall 2026", class_number=k,
                          mode="In-Person Instruction", url=pc.registration_url(k),
                          meetings=[dict(days=day, start=start, end=end, room=room,
                                         first="2026-08-26", last="2026-12-11")])
            portal[k] = (record, soup("<div class='sf--instructors'>test   Credit</div>"))
    return pages, portal


def test_report_contains_only_comparisons(fixtures):
    facts = pc.check(*fixtures)
    raw = json.dumps(facts).casefold()
    assert len(facts["shared_profile_and_label"]) == 4 and facts["independent_identity"] is None
    assert facts["different_profile"] == ["21852"] and facts["no_card"] == ["21868"]
    assert facts["missing_department_room"] == ["19262"] and facts["real_clearance"] is None
    assert "fake-" not in raw and "test credit" not in raw and "sample other" not in raw


@pytest.mark.parametrize("change", ["wrong_term", "same_text_only", "same_reference_only",
                                     "inside_class", "wrong_room", "false_control", "missing_ref"])
def test_reject_drift_or_ambiguous_identity(fixtures, change):
    pages, portal = fixtures
    page = pages["21898"]
    card = page.select_one("[about]")
    if change == "wrong_term":
        page.title.string = "2026 Spring ECON 100A 001 LEC 001"
    elif change == "same_text_only":
        card["about"] = "/fake-other"
    elif change == "same_reference_only":
        page.select_one(".field--name-field-instructors .field__item").string = "sample replacement"
    elif change == "inside_class":
        portal["21966"][1].select_one(".sf--instructors").string = "test substitute"
    elif change == "wrong_room":
        portal["21966"][0]["meetings"][0]["room"] = "alternate site"
    elif change == "false_control":
        pages["21852"].select_one("[about]")["about"] = "/fake-shared"
    elif change == "missing_ref":
        card["about"] = ""
    with pytest.raises(ValueError) as error:
        pc.check(*fixtures)
    assert "fake-" not in str(error.value) and "sample replacement" not in str(error.value)
