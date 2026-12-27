# Who received a complete schedule?

The [placement archive](PLACEMENTS.md) has 51 distinct scenarios, each attempted by two formulations. The command below expands their audited assignments into row-level group reports. No new people, admissions decisions or physical options are generated. Every formal `pass_95` is null. The results describe synthetic student requests, including those paired with selected public course or room records.

## Reproduce four contrasting examples

Run from the repository root. First create the per-scenario JSON and CSV ledgers. The second command replays the original independent audit and requires every published field and CSV row to match. These checks load existing solutions without rerunning optimization.

```sh
python -m university.coordination.attribution_cli --case fig-reference --case multi-800-2 --case multi-4000-0 --case multi-10000-0 --out tmp/dec27/coordination/attribution
python -m university.coordination.attribution_cli --case fig-reference --case multi-800-2 --case multi-4000-0 --case multi-10000-0 --out tmp/dec27/coordination/attribution --verify
```

| Scenario | Observation | What the accounting reveals |
| --- | --- | --- |
| UW–Madison FIG reference | Both formulations served 880 of 1,320 fictional students. | All 840 earlier recipients retained their packages. Forty more succeeded. The remaining 440 lacked a complete path under this restricted representation. |
| 800 people, two incidents | Both recovered 150 of 300 affected students before the deadline. | All 500 intact registrations survived. The full count was 650. Every student had an individual path in the relaxation. Shared resources limit simultaneous recovery. |
| 4,000 people, fresh | The direct model served 3,913 and the shared model served all 4,000. | The direct model exceeded 95% overall while 14 of 80 majors and 42 major-by-year groups remained below it. The difference involved 87 people. They accounted for 166 memberships in groups crossing the threshold, including 79 people in multiple such groups. |
| 10,000 people, fresh | The direct model returned UNKNOWN. The shared model produced a complete timetable. | All 10,000 direct outcomes remain unresolved. A paired improvement count is undefined. No one is recorded as denied because the direct search timed out. |

In the direct 4,000-person exercise, majors `B0-Program1` and `B5-Program7` each had 47 full awards among 50 students. Reaching 95% requires 48. The report distinguishes the single additional complete award required by arithmetic from evidence that a particular student could actually be admitted. For a group of 20 with 19 full awards, losing one would cross the same threshold in the other direction.

## Read the files

Each JSON file stores the report under `record` and includes a digest. The CSV contains an overall row and separate rows for campus, year, major, discipline, major by year and directly affected students. Empty numeric cells are unavailable. A literal zero is a measured count.

* **Complete, partial, unassigned and unresolved** are mutually exclusive. Partial means the student received at least one requested unit without completing the full package. Unresolved means no verified timetable was available. The original demand remains in N in either case. K is undefined for a missing witness.
* **H** counts students with at least one course-flow path capable of reaching a complete terminal under the tested model and its protections. A terminal can still be blocked by competing students, a room, teaching limits or another coupled condition. H is an optimistic ceiling. When known, the two counts N − H and H − K partition the observed shortfall N − K. They do not diagnose a unique causal bottleneck. H is blank if graph construction failed.
* **Reason counts** can overlap. Missing two courses and insufficient credits can all apply to one student. Each exclusive reason signature is counted once, so the total of its person counts recovers N − K. Separate request-unit columns reconcile primary choices, approved alternatives, missing units and unmet mandatory units.
* **Overlap** is calculated from identity sets. Per-axis membership totals reconcile to unique participants plus extra memberships. A double major contributes one person to overall N. The transition matrix checks both methods' row and column totals, including unresolved searches. Gained and lost refer only to a comparison between proposals.
* **Recovery** reconciles still unserved, restored late or over budget, and restored by the deadline against all directly affected students. The separate intact-loss count avoids treating unaffected people as successful repairs.

## Additional cases

```sh
python -m university.coordination.attribution_cli --list
python -m university.coordination.attribution_cli --all --out tmp/dec27/coordination/attribution
python -m university.coordination.attribution_cli --all --out tmp/dec27/coordination/attribution --verify
python -m pytest -q university/coordination/test_attribution.py
```

The full replay reconstructs every incident, including the 50,000-person cases. The unit tests also cover a 40-person example with one partial and one empty allocation. A single additional award crosses three overlapping group thresholds in that example.
