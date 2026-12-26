import os
from pathlib import Path

from . import moody
from ..policies import austin


def test_descriptions_distinguish_configuration_unknowns_and_computer_stations():
    d=moody.rooms()
    assert len(d)==38 and moody.summary()["one_unambiguous_value"]==35
    assert d["CMA 7.160"]["layout_chairs"]==[26,27,42]
    assert d["CMA 4.146"]["reported"]==[]
    assert d["CMB 4.116"]["reported"]==[31,30]
    assert {k for k,v in d.items() if v["single_value"] is None}=={"CMA 7.160","CMB 4.116","CMA 4.146"}
    assert d["DMC 3.208"]["computer_places"]==6 and d["DMC 3.208"]["single_value"]==25
    assert d["DMC 2.106"]["single_value"]==295 and d["DMC 2.106"]["positions"]==8
    assert all(row["booking_rights"] is row["actual_registration_max"] is None for row in d.values())
    projection=os.getenv("WFLA_AUSTIN_PRINT")
    folder=os.getenv("WFLA_AUSTIN_MOODY")
    if projection:
        rows=austin.sections(projection)
        assert moody.used(rows)=={k:v["components"] for k,v in d.items()}
        if folder:
            fresh=moody.parse(Path(folder),rows)["places"]
            assert moody.semantic(fresh)==moody.semantic(d)
