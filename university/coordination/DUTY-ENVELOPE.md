# Can moving other classes save faculty workload?

**Synthetic, hypothetical and offline.** These four previously registered systems lose two instructors and their rooms at the same time. The original staffing limits remain the operational baseline. The following tests ask whether existing qualified instructors could take additional work if an institution explicitly authorized higher maximum loads. No instructor gains a new qualification, availability interval, daily limit, room or equipment.

Workload permissions count the sum of individual increases in distinct teaching assignments, term contact minutes and maximum weekly minutes. A person who taught part of an earlier class still counts that assignment. Replacing the rest of the class cannot refund it.

## What a decision means

A negative cell excludes every surviving arrangement in a relaxation that frees other future teachers, rooms and clocks. The relaxation ignores unrelated student conflicts and capacity competition. An appointment contributes to the staff floor only if every affordable option requires it. The minutes for each teacher, day and week use separate optimistic minima. These minima may be mutually incompatible, which can leave a cell unresolved.

A witness means the actual hypothetical assignment passed the unmodified whole-roster audit with the exact prior history and the original edit ceiling. The available witness comes from the earlier 800-person exercise and is checked again against each full input. No hypothetical schedule changes an earlier deadline result. The standby row permits unlimited changes to only that instructor's three workload caps while preserving all other constraints.

| System | Previously served | Previously recovered | Affected target | Overall target | Necessary classes | Necessary damaged | Examined combinations | Excluded | Witness | Unresolved |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 650 | 150 | 285 | 760 | 32 | 4 | 256 | 27 | 1 | 0 |
| 4000 | 3850 | 150 | 285 | 3800 | 160 | 4 | 256 | 27 | 1 | 0 |
| 10000 | 9850 | 150 | 285 | 9500 | 400 | 4 | 256 | 27 | 1 | 0 |
| 50000 | 49850 | 150 | 285 | 47500 | 2000 | 4 | 256 | 27 | 1 | 0 |

Each system has 300 directly affected students. The other students must retain complete service. Counts of necessary classes are conservative. The projection can miss some necessary classes if there are alternative registrations.

## All workload budgets

| Duties | Term | Week | 800 | 4,000 | 10,000 | 50,000 |
| ---: | ---: | ---: | --- | --- | --- | --- |
| 0 | 0 | 0 | excluded | excluded | excluded | excluded |
| 0 | 0 | 59 | excluded | excluded | excluded | excluded |
| 0 | 0 | 60 | excluded | excluded | excluded | excluded |
| 0 | 359 | 0 | excluded | excluded | excluded | excluded |
| 0 | 359 | 59 | excluded | excluded | excluded | excluded |
| 0 | 359 | 60 | excluded | excluded | excluded | excluded |
| 0 | 360 | 0 | excluded | excluded | excluded | excluded |
| 0 | 360 | 59 | excluded | excluded | excluded | excluded |
| 0 | 360 | 60 | excluded | excluded | excluded | excluded |
| 1 | 0 | 0 | excluded | excluded | excluded | excluded |
| 1 | 0 | 59 | excluded | excluded | excluded | excluded |
| 1 | 0 | 60 | excluded | excluded | excluded | excluded |
| 1 | 359 | 0 | excluded | excluded | excluded | excluded |
| 1 | 359 | 59 | excluded | excluded | excluded | excluded |
| 1 | 359 | 60 | excluded | excluded | excluded | excluded |
| 1 | 360 | 0 | excluded | excluded | excluded | excluded |
| 1 | 360 | 59 | excluded | excluded | excluded | excluded |
| 1 | 360 | 60 | excluded | excluded | excluded | excluded |
| 2 | 0 | 0 | excluded | excluded | excluded | excluded |
| 2 | 0 | 59 | excluded | excluded | excluded | excluded |
| 2 | 0 | 60 | excluded | excluded | excluded | excluded |
| 2 | 359 | 0 | excluded | excluded | excluded | excluded |
| 2 | 359 | 59 | excluded | excluded | excluded | excluded |
| 2 | 359 | 60 | excluded | excluded | excluded | excluded |
| 2 | 360 | 0 | excluded | excluded | excluded | excluded |
| 2 | 360 | 59 | excluded | excluded | excluded | excluded |
| 2 | 360 | 60 | witness | witness | witness | witness |
| Standby | Any | Any | excluded | excluded | excluded | excluded |

Cells cover only the indicated budgets. A statement about what is necessary with at most two additional distinct assignments does not extend to larger teaching pools or arbitrary changes to the available offerings.

## Independently verified hypothetical schedules

| System | Prior plan index | Added workload caps | Total K | Affected K | Unserved | Intact lost | Edited appointments | Edit limit | Violations |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 53 | 2 / 360 / 60 | 800 | 300 | 0 | 0 | 4 | 12 | 0 |
| 4000 | 53 | 2 / 360 / 60 | 4000 | 300 | 0 | 0 | 4 | 64 | 0 |
| 10000 | 53 | 2 / 360 / 60 | 10000 | 300 | 0 | 0 | 4 | 160 | 0 |
| 50000 | 53 | 2 / 360 / 60 | 50000 | 300 | 0 | 0 | 4 | 800 | 0 |

## Why an unrelated class may matter

In the three-person checks an affected class needs a substitute instructor. If another qualified teacher can take the substitute's existing class, its remaining minutes may move elsewhere. Holding those minutes fixed would overstate the necessary increase. The rows show componentwise minimal sufficient budgets from independent enumeration. Team teaching continues to charge every instructor who must attend.

| Example | Submitted timetables | Valid | Full service | Minimal budgets |
| --- | ---: | ---: | ---: | --- |
| only | 1728 | 232 | 2 | 1 / 60 / 60 |
| spare | 2592 | 520 | 20 | 1 / 0 / 0 |
| capped | 2592 | 376 | 11 | 1 / 60 / 60 or 2 / 0 / 0 |
| team | 2592 | 392 | 4 | 1 / 60 / 60 |

[Protocol](duty-envelope-protocol.json) · [Full certificates](duty-envelope-results.json) · [Fixed appointments](DUTY-SENSITIVITY.md) · [Earlier upper bounds](DUTIES.md)

```sh
python -m university.coordination.duty_envelope_study verify
python -m university.coordination.duty_envelope_study run --out tmp/dec27/coordination/new-envelope
python -m university.coordination.duty_envelope_study export --out tmp/dec27/coordination/new-envelope --archive tmp/dec27/coordination/envelope.json --table tmp/dec27/coordination/envelope.md
python -m university.coordination.duty_envelope_study verify --archive tmp/dec27/coordination/envelope.json --table tmp/dec27/coordination/envelope.md
```
