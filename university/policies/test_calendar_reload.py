import json

import pytest

from .. import policies


def test_profile_loader_rechecks_changed_contents_and_never_shares_records(monkeypatch, tmp_path):
    source = tmp_path/"school.json"
    item = policies.load_profiles()["berkeley.edu"]
    valid = json.dumps({"berkeley.edu": item})
    source.write_text(valid, encoding="utf8")
    monkeypatch.setattr(policies, "DATA", source)
    first = policies.load_profiles()
    first["berkeley.edu"]["calendar"]["first"] = "2001-01-01"
    assert policies.load_profiles()["berkeley.edu"] == item
    first_day = item["calendar"]["first"]
    invalid = valid.replace(first_day, first_day[:-2]+"46")
    assert valid != invalid and len(valid) == len(invalid)
    source.write_text(invalid, encoding="utf8")
    with pytest.raises(ValueError):
        policies.load_profiles()
    source.write_text(valid, encoding="utf8")
    assert policies.load_profiles() == {"berkeley.edu": item}
