"""Public projection of complete semester room witnesses. No enrollment score."""
from ..campus.runner import read
from .observation import STUDY
from .review import VERSION
from .semester import ARCHIVE, validate, MAXIMUM


def progress_rows():
    archive = read(ARCHIVE)
    data = validate(archive)
    for row in data["results"]:
        item = row["data"]
        arm, cut, method = item["arm"], item["simultaneous"], item["construction"]
        original = item["checked"]["zero"]
        added = item["checked"]["expanded"]
        panel = data["summary"][arm["demand"]+"-"+arm["identity"]]
        yield dict(school_id=STUDY["school_id"], term=STUDY["term"], scenario_id=arm["scenario_id"],
                   run_id=VERSION["version"]+"-term", evidence_type=STUDY["evidence_type"],
                   status="reference_only", artifact_path="university/homewood/semester.json",
                   runtime_s=row["log"]["total_s"],
                   blocker="conditional_room_assignment_no_student_requests_or_space_authorization",
                   coverage=dict(demand=arm["demand"], capacity=arm["capacity"], identity=arm["identity"],
                       closed=arm["closed"], rooms=arm["rooms"], keys=panel["retained_keys"],
                       periods=panel["physical_intervals"], concurrent=panel["max_concurrent"],
                       instantaneous_bound=cut["peak_missing"], unassigned=original["missed_periods"],
                       missed_keys=original["keys_with_unplaced_meetings"], original_proven_maximum=False,
                       original_plan=original["assignment_hash"], virtual_plan=added["assignment_hash"],
                       extra_per_room=MAXIMUM, extra_lower=method["lower"], extra_constructed=method["upper"],
                       extra_exact=method["exact"], archive_hash=archive["hash"]))
