# Shared academic choices and group coverage

These experiments use **fictional requests and resources**. Every formal `pass_95` field stays null. No result establishes operational feasibility at a real institution. 学生、选课和资源均为合成数据，未达真实全校验收条件。

## What changed

A single timetable coordinates dated meetings, open sections, authorized teachers, rooms and complete student packages. Students with identical academic permissions can share one course-choice graph. Integer counts then determine how many complete packages go to each distinct combination of demographic memberships. The decoder reconstructs the original IDs from terminal flows. The independent campus auditor recomputes every award and resource conflict. Tags, prior allocations, accessibility needs, graduation status, reservations, individual locks, commitments, affected status and entrant status remain in the eligibility calculation.

The public API accepts the existing `campus-1` input.

```python
from university.campus.disrupt import design
from university.coordination import execute, repair
from university.coordination.fixtures import recovery_system

doc, incumbent = recovery_system()
normal = execute(doc, mode="fair_flow")
incident = design(doc, incumbent, "lab_closure", "light", cutoff="2026-09-14")
result = repair(doc, incumbent, incident, strategies=["global"])
print(normal["summary"]["K"], normal["summary"]["N"])
print(result["methods"]["global"]["change"]["all_service_tests"])
```

Use `repair` for an incident. It freezes the baseline, affected identities and same-term teaching history before solving. An incumbent who stays complete must keep that status. Existing faculty, dates, permitted section options, maximum loads and campus travel continue to constrain the search. The service objective includes the disruption edit ceiling. If simultaneous recovery fails, the solver may return a hard-feasible diagnostic witness. Check `change.all_service_tests`, which includes service among new entrants when present, the recovery deadline and the number of section changes.

## Reading fairness results

For each group, N includes every registered member, K counts full awards and H counts members with at least one individually eligible bundle when competition is ignored. The actual target always equals ceil(95 N / 100). We first optimize the true worst K/N, including structurally unserved groups. Later tiers use the largest and summed positive shortfall from min(H, target), then the number of groups below the true target. H can substantially overestimate the number simultaneously serviceable. Multiple majors create overlapping groups. Counts of group shortfalls should never be reported as counts of unique students.

The [registered design](preregistration.json) contains all inputs, objectives and budgets. The [compact release](campus-results.json) contains 44 cases with 88 independently replayable synthetic timetables. The underlying assignments use the existing campus run-length certificate format.

| Frozen development comparison | Existing fair flow | Pooled graphs |
| --- | ---: | ---: |
| Complete awards in the 64-person case | 52 | 52 |
| Worst raw group share | 0/4 | 0/4 |
| Largest capped shortfall | 1 | 1/8 |
| Groups below 95% | 8 | 14 |
| Complete awards at 50,000 people | 47,000 | 47,000 |
| Course graph arcs at 50,000 | 40,500 | 3 |
| Worst group at 50,000 | 2/3 | 0 |

These exposed cases show a tradeoff. On the 64-person case, reducing the largest avoidable deficit spread unmet demand across more groups. All three large pooled runs timed out before proving the complete objective sequence. At 50,000 the worst-share phase returned UNKNOWN, and the best earlier witness had a zero group floor. The stress fixture increases demographic diversity while holding the number of physical resources fixed. It measures demographic scaling only. The separately [registered follow-up](aggregation-protocol.json) keeps all these results.

### Incident outcomes

All strategies start from the same 100-person timetable. The new global method met every synthetic recovery test in 5 of 21 standard incidents. Mild teacher loss and mild or medium single-facility closures recovered all affected students. For the medium instructor outage only 10 of 20 affected people recovered. All three midterm demand surges left every new student unserved because no late entry into already started sections was authorized. In the extreme all-sites-closed diagnostic the best safe offer served zero people. No previously intact completer was newly lost across the global attempts.

## Reproduction from the project root

Use the repository Python environment with OR-Tools and pytest. Set `PYTHONHASHSEED=0` before starting Python. A single worker handles each run. Every command below is local and needs no institutional credentials.

```sh
python -m pytest -q university/coordination
python -m university.coordination.ledger verify
python -m university.coordination.study run --out tmp/dec27/coordination/new-campus
python -m university.coordination.study verify --out tmp/dec27/coordination/new-campus
python -m university.coordination.ledger compare --from-dir tmp/dec27/coordination/new-campus
```

The first verification command reconstructs all 88 archived plans against regenerated fixtures, checks individual upper limits using a separate enumerator, and recomputes the incident outcomes without solving. The full study command solves all registered units, persists the local certificates and replays each. An interrupted run resumes at the same path after validating the existing records. Use a new directory for a separate repeat. To package a new trial, run `python -m university.coordination.ledger export --from-dir tmp/dec27/coordination/new-campus --archive tmp/dec27/coordination/new-release.json`.

The comparison prints every row, including changes to witnesses, stages and resource measurements. It exits unsuccessfully if any scored outcome changes. Wall-clock cutoffs and solver versions can change incumbent quality or optimal ties. Recorded elapsed times and memory are observations from the original run. Replaying a certificate validates its allocation and score given those observations.

### Whole-package sensitivity

[Read the 82 school-level comparisons](SCHOOLS.md). The retained baseline is the default in every row. The [compact certificates](scale-results.json) include every exchange pair, losses against each earlier allocation, and the denominators and individual service ceilings of all groups whose ceilings miss their targets.

[The second protocol](scale-protocol.json) fixes every assigned classroom, time, instructor, section and four-section package in the existing 41 × 2 synthetic v3 comparisons. Keeping all v3 recipients fixes every group count. Two separate prepublication studies can transfer a whole package from a prospective awardee to a compatible unserved student without increasing the 95% deficit of any group. One protects the original pre-redesign recipients, while the other assumes no prior release. Every transfer is a hypothetical loss for one original v3 awardee. These are **never** incident repairs. The combined budget inherited hypothetical rooms from the earlier experiment.

Keeping the earlier schedule allocations is also decisive under a wider redesign. In all 82 cases the v3 complete count equals the independently confirmed laboratory-section upper bound that protects every v1 enrollee. Requiring the larger v3 set cannot increase that bound. Every group K is therefore fixed under full v3 retention. The delayed-time setting has 2,049 groups below target, each already at its individual service ceiling. No group has zero individually possible students on either budget.

Across the 41 separate combined-budget comparisons, the original-protected prepublication study reduced group shortfalls below the threshold from 10,984 to 10,202. It displaced 1,446 prospective v3 recipients and no original-source recipients. The unrestricted prepublication study left 9,309 groups below target and displaced 2,979 prospective v3 recipients, including 2,184 original-source recipients. These figures describe overlapping group counts and hypothetical exchanges. Formal acceptance is determined separately for each university and incident using actual authorized data.

```sh
python -m university.coordination.scale_ledger verify
python -m university.coordination.scale_study run --out tmp/dec27/coordination/new-scale
python -m university.coordination.scale_study verify --out tmp/dec27/coordination/new-scale
```

The compact verification reconstructs the existing synthetic baselines, all transfer decisions and full student assignments. It independently checks every reused package, preference status, excess peak, overlapping group, and conservative upper bound. To build an alternate archive and table from a new run, use `python -m university.coordination.scale_ledger export --from-dir tmp/dec27/coordination/new-scale --archive tmp/dec27/coordination/new-scale.json --table tmp/dec27/coordination/new-scale.md`.
