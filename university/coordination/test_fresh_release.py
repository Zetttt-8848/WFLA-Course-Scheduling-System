"""Historical control pairing and complete archive coverage."""
from . import fresh_study as study, placement_ledger
from .study import read


def test_four_fresh_witnesses_and_all_six_miniatures():
    archive = read(study.ARCHIVE)
    study.validate(archive)
    assert study.TABLE.read_text("utf8") == study.table(archive)
    assert len(list(study.rows())) == 4
    assert len(archive["micro"]) == 6
    assert sum(r["trials"] for r in archive["micro"]) == 408
    for item in archive["results"]:
        packed = placement_ledger.unpack(item)
        assert packed["manifest_hash"] == item["manifest"]
        assert packed["roster_hash"] == item["demand"]
        assert packed["input_hash"] == item["input_hash"]
        assert packed["summary"]["pass_95"] is None and item["pass_95"] is None
        n = item["N"]
        if item["route"] == "template":
            assert item["result"]["K"] == n
            proof = item["certificate"]
            assert (proof["opened"], proof["offered"], proof["first_choices"]) == (n // 400 * 32, 4 * n, 3 * n)
        if n == 50000:
            assert all(x["K"] is None for x in item["controls"].values())
