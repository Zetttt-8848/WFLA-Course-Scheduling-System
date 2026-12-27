# Shared academic choices and group coverage

These experiments use **synthetic enrollments**. Selected program exercises also use published course or room information under explicit assumptions. Every formal `pass_95` field stays null. No result establishes operational feasibility at a real institution. 这里使用合成选课需求，部分案例结合公开课程与设施资料，均未达到真实全校验收条件。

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

### Follow-up after the zero group floor

For single-major systems with repeated demographic patterns, `from university.coordination.aggregation import execute` enables a second, exact method. It preserves the same course network, faculty and facility constraints. Repeated sets of local integer allocations are counted by multiplicity, then expanded back to all original student IDs. A double-major input or a profile above the enumerator budget uses the original pooled method. The [bound derivation](aggregation-bounds.md) describes the conditional search and fallback. The public [follow-up release](aggregation-results.json) covers all eight normal and three stress inputs. It never overwrites the first study.

| N | Complete | First pooled worst | Follow-up worst | Original campus solver seconds | First pooled seconds | Follow-up seconds | Follow-up groups below 95% |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 940 | 2/3 | 2/3 | 0.58 | 119.76 | 0.23 | 94 |
| 10,000 | 9,400 | 2/3 | 2/3 | 9.67 | 119.79 | 1.63 | 909 |
| 50,000 | 47,000 | 0 | 2/3 | 73.42 | 119.83 | 6.06 | 4,505 |

All follow-up solves reported optimality. The independent checker uses exact rational arithmetic to prove that the observed worst share, largest capped deficit and capped sum attain their conditional bounds whenever that shortcut applies. At 50,000 students it reduced 5,000 majors to 18 repeated types and 60 admissible profile patterns. Some three-person groups include one student unavailable for the only permitted meeting, so no schedule can exceed a 2/3 worst share. The 47,000 authorized seats are a hard 94% ceiling. The first pooled solution had only 2,231 groups below target because it concentrated losses in fewer groups, including zero service for some. The improved solution gives worst share priority. These are single-run solver times on the study host and exclude independent audit time.

The initial follow-up run stopped before case four when the fixture named registration shared a checkpoint filename with the suite manifest. The [checkpoint record](checkpoint-note.json) binds all three completed first attempts. They were retained and replayed after disambiguating the filenames.

```sh
python -m university.coordination.aggregation_study verify
python -m university.coordination.aggregation_study run --out tmp/dec27/coordination/new-aggregation
```

### What one more seat changes

The [capacity boundary study](capacity-protocol.json) is a separate counterfactual. With one shared course and a mandatory request per person, a complete timetable cannot serve more than the minimum of individual eligibility, room capacity and approved section size. The [12 audited extensions](capacity-results.json) keep every prior student in exactly the same package. Each attains that upper bound. The two rightmost columns require a **hypothetically larger physical room**. No added capacity is assumed in the original benchmark.

| N | Original | Authorization alone | Physical capacity alone | Both, one authorized seat short | Both at the threshold |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 940 | 940 | 940 | 949 | 950 |
| 10,000 | 9,400 | 9,400 | 9,400 | 9,499 | 9,500 |
| 50,000 | 47,000 | 47,000 | 47,000 | 47,499 | 47,500 |

The integer test fails at 47,499 even though rounding the displayed percentage to two decimal places could show 95.00%. Run `python -m university.coordination.capacity verify` to regenerate the rosters, room and authorization changes, prior allocations and raw audits.

### Independent recovery ceiling

[A separate finite calculation](recovery-bounds.json) enumerates all possible linked lecture and lab pairs per cohort, including closures. It carries shared backup instructor assignments, travel and spare-room slots in a dynamic program. Every maximum requires an independently audited matching timetable. The [22 event certificates](recovery-results.json) expose the best attainable K for each edit count, the minimum changes at maximum K, and the best K within the registered edit limit. The two global solvers achieved the maximum and minimum edit count for that maximum in every case. For this specific fixture only five standard events can meet all student goals before timing is considered. Run `python -m university.coordination.recovery_bounds verify` to reconstruct the bounds.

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

### Multiple physical appointments for one course

[All 102 observations](PLACEMENTS.md) compare two representations of exactly the same authorized options. The shared representation merges student-facing arcs only when one section's effective dates, times, building, campus, contact, synchronous status and accessibility features agree. The physical decisions retain every room, capacity, instructor, qualification, load, reserve, dated conflict and walking rule. Decoding still identifies one specific appointment. The [registered design](placements-protocol.json) and [conditional resource bounds](placement-cuts.md) describe the finite search. The two methods use identical solver limits. The table distinguishes solver seconds from emergency delivery times.

* In the 4,000-person fresh case, the direct model produced a verified roster for 3,913 people. The shared representation produced a complete roster for all 4,000. At 10,000 the direct method returned UNKNOWN and the shared method supplied a complete feasible witness. At 50,000 neither supplied a fresh witness under the budget. The direct formulation exhausted 120,000 flow arcs. Search in the shared formulation reached its time limit.
* In the 50,000-person single-outage case, both methods eventually restored every affected registration and retained all 49,850 intact awards. Both missed 20 seconds. Their by-deadline recovery count is zero. Each double outage retains all 300 affected people in the denominator.
* In the UW–Madison FIG reference exercise, two room moves increased complete synthetic awards from 840 to 880 of 1,320 while retaining the incumbent enrollments, instructor duties, meeting times and previous walking limits. Every one of the 30 zero-increment USC panels kept its earlier full count, including background registrations when present. These program-level experiments share some underlying data and must be read separately.

Each released [compact record](placement-results.json) contains losslessly compressed timetable and solver data. The companion [host registry](placement-hosts.json) restores the observed environment for each run and checks the digest of each original checkpoint. This batch ran during other development on the same computer. The recorded Git revision can differ across observations. Its working-tree indicator covers the campus package and policy entry point only. Use the registered method digests to check the code. Single-host timings support no general speed claim.

Verify the historical record without rerunning timed search. The second command replays the complete original incidents and rosters, including a cold reconstruction of affected people. It may take several minutes.

```sh
python -m university.coordination.placement_hosts verify
python -m university.coordination.placement_ledger verify
```

For a fresh run, use an empty destination. Existing checkpoints are checked on resume. A new host can produce different times and bounded-search outcomes. The archive comparison tests the released witnesses directly without depending on a timing match.

```sh
python -m university.coordination.placement_study run --out tmp/dec27/coordination/new-placements
python -m university.coordination.placement_study verify --out tmp/dec27/coordination/new-placements
python -m university.coordination.placement_ledger export --from-dir tmp/dec27/coordination/new-placements --archive tmp/dec27/coordination/new-placements.json --table tmp/dec27/coordination/new-placements.md
python -m university.coordination.placement_hosts export --from-dir tmp/dec27/coordination/new-placements --archive tmp/dec27/coordination/new-placements.json --hosts tmp/dec27/coordination/new-hosts.json
python -m university.coordination.placement_hosts verify --archive tmp/dec27/coordination/new-placements.json --hosts tmp/dec27/coordination/new-hosts.json
python -m university.coordination.placement_ledger verify --archive tmp/dec27/coordination/new-placements.json --table tmp/dec27/coordination/new-placements.md
```

[Rebuild group-level results](ATTRIBUTION.md) for any placement pair. The four examples include a solution meeting the overall count while missing 14 major targets and an unresolved 10,000-person comparison. CSV and JSON outputs reconcile overlapping memberships by distinct person.
