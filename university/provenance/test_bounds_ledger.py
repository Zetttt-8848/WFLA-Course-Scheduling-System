from .room_ledger import progress_rows
from ..coordination.bounds_ledger import progress_rows as event_caps


def test_reference_counts_do_not_claim_operational_availability():
    rooms = list(progress_rows())
    assert sum(r["coverage"]["capacity_unspecified"] for r in rooms)==18
    assert len(rooms)==41 and all(r["coverage"]["verified_room_windows"] is None for r in rooms)
    caps = list(event_caps())
    assert len(caps)==22 and sum(r["K"] is None for r in caps)==5
    assert sum(r["coverage"]["service_possible_before_timing"] for r in caps)==5
    assert all(r["recovered"] is r["runtime_s"] is None for r in caps)
    assert all(r["pass_95"] is None for r in rooms+caps)
