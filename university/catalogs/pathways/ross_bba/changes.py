"""Local implications of Ross's published Winter 2027 swaps. No student inputs."""
from __future__ import annotations

from collections import Counter
from itertools import product

from ...verify import require

CONFLICTS = ("bcom_only", "acc_involved")


def classify(pairs, start, target, conflict):
    """The issue concerns the starting pair. Other conflicts and seats are unknown."""
    require(conflict in CONFLICTS, "Specify which course is affected")
    require(start in pairs, "The starting pair is outside the published crosswalk")
    if target not in pairs:
        return "unlisted_link"
    if start == target:
        return "unchanged"
    if start[0] == target[0]:
        return "bcom_only_request" if conflict == "bcom_only" else "acc_still_affected"
    return "both_request"


def screen(pairs, start, conflict):
    """Rank possible request shapes by number of changed sections, without allocating seats."""
    counts = Counter(classify(pairs,start,target,conflict) for target in pairs)
    alternate = [b for a,b in pairs if a == start[0] and b != start[1]]
    require(len(alternate) == 1, "Each published ACC number has one alternate BCOM")
    return dict(acc_300=start[0], bcom_250=start[1], conflict=conflict,
                alternate_bcom=alternate[0] if counts["bcom_only_request"] else None,
                single_requests=counts["bcom_only_request"], paired_requests=counts["both_request"],
                section_change_lower_bound=1 if counts["bcom_only_request"] else 2,
                available_seats=None, actual_swap=None, remaining_time_conflicts=None, pass_95=None)


def review(pairs):
    rows = [screen(pairs,start,issue) for start,issue in product(pairs,CONFLICTS)]
    accounting,communication = (sorted(set(column)) for column in zip(*pairs,strict=True))
    proposed = tuple(product(accounting,communication))
    counts = Counter(classify(pairs,start,target,issue)
                     for start,target,issue in product(pairs,proposed,CONFLICTS))
    return dict(accounting_numbers=len(accounting), communication_numbers=len(communication),
                listed_pairs=len(pairs), candidate_number_combinations=len(proposed),
                hypothetical_transitions=counts.total(), transition_categories=dict(sorted(counts.items())),
                hypothetical_start_conditions=len(rows), seats=None, approved_moves=None,
                actual_disruptions=None, actual_recovery=None, pass_95=None), rows


def sophomore_request(*, accounting_changes, strategy_changes):
    """A two-course request is necessary. No sophomore number mapping is inferred."""
    require(type(accounting_changes) is bool and type(strategy_changes) is bool, "Two change flags required")
    if accounting_changes != strategy_changes:
        return "incomplete_pair"
    return "pair_identity_unverified" if strategy_changes else "unchanged"
