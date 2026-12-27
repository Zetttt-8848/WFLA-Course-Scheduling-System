"""Check every released role's personal daily index and objective guards."""
from . import welfare_study as study, welfare_audit
from .study import read


def test_four_sizes_and_seven_alternatives():
    archive = read(study.ARCHIVE)
    study.validate(archive)
    assert study.TABLE.read_text("utf8") == study.table(archive)
    assert len(list(study.rows())) == 28
    for item in archive["results"]:
        for name, row in item["variants"].items():
            result = row["result"]
            if result is None:
                continue
            assert result["pass_95"] is None
            for role in welfare_audit.ROLES:
                data = result["people"][role]
                assert data["profiles"]["count"] == data["total"]
                assert data["active"] <= data["total"]
                assert not data["all"]["homework_minutes"]["n"]
                assert not data["all"]["prep_minutes"]["n"]
                assert not data["all"]["grading_minutes"]["n"]
            if name == "protected":
                assert not result["room_clock_edits"]
                assert result["certificate"]["role"]["student"]["adjacent_floor"] == item["N"] * 7
            if name == "cycle":
                assert result["certificate"]["cycles"] == item["N"] // 400
