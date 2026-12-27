"""One room governance review per university. Coverage counts are source records."""
from .room_scope import audit


def progress_rows():
    controls = audit()
    for r in controls["rows"]:
        yield dict(school_id=r["school_id"],term=controls["review_term"],
                   scenario_id="teaching_room_controls", run_id=controls["schema"],
                   evidence_type=r["evidence_type"],status=r["status"],
                   coverage={k:r[k] for k in ("room_records","capacity_count","capacity_unspecified",
                                               "verified_room_windows","term_specific_authorization",
                                               "reviewed","source","unit","unresolved")},
                   blocker="no_verified_available_room_windows",artifact_path="university/provenance/ROOM_SCOPE.md",
                   N=None,K=None,pass_95=None)
