"""Eight necessary teaching conditions with the original dispatch kept separate."""
from . import faculty_cut as cut, faculty_cut_study as study
from .study import read


def rows():
    packet = read(study.ARCHIVE)
    study.validate(packet)
    for item in packet["results"].values():
        prior, proof = item["prior"], item["proof"]
        diagnostics = {}
        if proof:
            for mode, value in proof["methods"].items():
                certificate = value["proof"]
                diagnostics[mode] = dict(considered=proof["considered"], matched=value["max_assigned"],
                                         cut_size=len(certificate["sections"]),
                                         teachers_in_cut=len(certificate["faculty"]),
                                         minimum_closed=certificate["deficit"], limits=value["limits"])
        coverage = dict(proof_only=True, original=prior, conditions=diagnostics, failure=item["failure"],
                        preparation_s=item["preparation_s"], peak_mib=item["peak_mib"])
        yield dict(school_id="dated-enrollment.example", term="2026-fall",
                   scenario_id=f"online_{prior['N']}_{prior['exposure']}", run_id=cut.ID,
                   evidence_type="synthetic", N=prior["N"], K=None, hard_violations=None,
                   affected=prior["affected"], recovered=None, newly_unserved=None, pass_95=None,
                   runtime_s=item["proof_s"], coverage=coverage,
                   status="conditional_upper_bound" if proof else "unresolved",
                   blocker="synthetic_bound_only", artifact_path="university/coordination/faculty-cut-results.json")


progress_rows = rows
