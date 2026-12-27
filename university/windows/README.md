# What changes if a school authorizes different hours?

[See the 112 measured policy scenarios and their costs](RESULTS.md) · [Reconstruct the comparisons](comparison.py) · [Check all 224 rows](publication.py)

The [post-trial room-time check](hall.py) accounts for obligations sharing a single replacement room. It retains the original searches, loose upper bounds and every invalid or empty outcome in the archive. Its extra proof changes no timetable. A single command verifies the compact publication without a fresh optimization.

~~~sh
python -m university.windows.publication
~~~

Four **synthetic** policies cross two possible scheduling permissions with two opening timetables. The [registration](../relief/windows.json) was written after the [94 original measurements](../relief/FINDINGS.md). Every original result stays intact. The identifiers in this experiment refer to synthetic participants only.

| Policy | Additional rights on the same physical inventory | Opening before any shock |
| --- | --- | --- |
| home / published | Allow T1 and W1 in each class's own room | Keep both meetings on Monday |
| home / separated | Same | Move each laboratory to Tuesday |
| west / published | Home rights plus three Monday patterns in the matching spare room | Keep both meetings on Monday |
| west / separated | Same | Move each laboratory to Tuesday |

All four retain the ten linked lecture and lab pairs, 100 original students, 11 teachers, 22 rooms, capabilities and contact minutes. Every added appointment still needs an approved teacher, an eligible room, a valid time and available duty minutes. A free room does not imply this permission. Each of 22 original incidents is replayed under each policy. For six incidents involving arrivals, repeat with the same separate commitment of a 10-seat late lecture and lab, requiring four one-hour meetings for the new group. Those alternatives cannot replace their original controls.

## What is measured

The supplied opening is audited before the event. We freeze the people actually injured under that calendar, the history of who taught each class in week one and the newly arriving roster before optimizing any new booking. This lets us distinguish prevention from recovery. Both victim lists remain available for comparison to the prior controls. Future-only costs use the remaining term in both arms. All opening differences are reported separately, including the extra on-campus days the separated calendar may require.

A single-worker CP-SAT model searches two views per incident, first enforcing the prescribed edit ceiling and then removing only that ceiling for diagnosis. Higher priority wins regardless of the lower priorities. Protect intact students, recover affected students, maximize the total complete, minimize changed sections, minimize unused teaching duties and finally minimize the combined number of people with two or more high-intensity meetings on a day. An instructor and a student have equal weight at that last stage. All meetings are synthetic hour-long sessions with proxy intensity four. No homework or preparation dates are imputed.

The six integer priorities are encoded with successive bases 111, 111, 23, 23 and 122. Each exceeds the full variation of the next place. The ranges are valid only for this roster. A positive assignment requires both components and protects the incumbent history. Each eligible cohort has the same request within that group and fits in either approved component. A partially served cohort could be filled without a new class, so a coverage optimum can take the entire group or none. The code rejects smaller component capacities.

[An independent bound](bound.py) checks all subsets of the original cohorts and possible late service under deliberately optimistic teacher, room and change counts. Unavailable placements or an interrupted journey require edits even if a section closes. New arrivals require two new openings. A witness matching the first four priorities of this bound certifies its retained, recovered and total counts and edit minimum in that order. The separate absolute upper bound ignores those priorities. An empty relaxed set certifies no plan under the edit ceiling. A gap is left open. A witness is eligible only after the campus audit, late-start eligibility, occupancy, history and personal metrics agree. A late delivery cannot count as timely.

## Reproduce and inspect

~~~sh
python -m pytest -q university/windows/test_windows.py
python -m university.windows.experiment run --out output/windows/my-run
python -m university.windows.experiment pack --out output/windows/my-run --archive output/windows/my-receipts.json
python -m university.windows.experiment replay --solve-again --archive output/windows/my-receipts.json
python -m university.windows.experiment expand --archive output/windows/my-receipts.json --out output/windows/my-export
~~~

Each of 112 incidents gets a single 20-second budget including both searches, upper bounds, audits and serialized delivery. Each search is limited to seven seconds. The memory limit is 768 MiB high water. Setup is timed separately. A checkpoint marks each start before dispatch. Resume in the same directory after interruption. A started trial with no receipt remains unscored. Start a fresh replication only in a new folder. A fresh replay verifies receipts independently of observed wall times. The optional solver comparison can be sensitive to software version or hardware when a search reaches its deadline.
