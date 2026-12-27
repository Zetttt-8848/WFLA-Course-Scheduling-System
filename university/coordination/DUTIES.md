# Can changing the meeting time recover more registrations?

Eight synthetic scenarios use the original enrollment and course ledger. The optimistic check can move future classes, drop other future duties and ignore rooms, seat competition, travel and student conflicts. It still charges instructors for distinct classes already taught, including those before a withdrawal. No institutional permission or additional resource is inferred.

Each successive column keeps the previous restrictions. Count uses distinct teaching duties. Term also enforces term minutes. Week adds daily and weekly caps. Clock removes simultaneous assignments to the same instructor. The original verified solution supplies the offline lower bound. Equality makes that count sharp. The earlier deadline observation stays unchanged.

| Students | Closures | Affected | Required | Count | Term | Week | Clock | Offline | By 20 s | Unavoidable classes | Necessary extra duties |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 1 | 150 | 143 | 150 | 150 | 150 | 150 | 150 | 150 | 2 | 0 |
| 800 | 2 | 300 | 285 | 150 | 150 | 150 | 150 | 150 | 150 | 4 | 2 |
| 4000 | 1 | 150 | 143 | 150 | 150 | 150 | 150 | 150 | 150 | 2 | 0 |
| 4000 | 2 | 300 | 285 | 150 | 150 | 150 | 150 | 150 | 150 | 4 | 2 |
| 10000 | 1 | 150 | 143 | 150 | 150 | 150 | 150 | 150 | 150 | 2 | 0 |
| 10000 | 2 | 300 | 285 | 150 | 150 | 150 | 150 | 150 | 150 | 4 | 2 |
| 50000 | 1 | 150 | 143 | 150 | 150 | 150 | 150 | 150 | 0 | 2 | 0 |
| 50000 | 2 | 300 | 285 | 150 | 150 | 150 | 150 | 150 | 0 | 4 | 2 |

One affected person can need more than one disrupted class. The required count is ceil(95% of the original affected group). If missing one section alone would exclude more people than this target tolerates, that section is necessary. Additional duties count a lower bound on distinct-section permissions across qualified staff. They do not represent an approved staffing change, a number of new hires or a sufficient recovery budget.

The 14 small systems span 696 complete combinations of open or closed classes, teaching options, and admissions. They include linked sections, course alternatives, team teaching, calendar conflicts and an immutable teaching history.

| System | Audited combinations | Actual maximum | Count | Term | Week | Clock |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| safe | 32 | 3 | 3 | 3 | 3 | 3 |
| room | 48 | 3 | 3 | 3 | 3 | 3 |
| teacher | 48 | 3 | 3 | 3 | 3 | 3 |
| both | 48 | 3 | 3 | 3 | 3 | 3 |
| short | 32 | 2 | 3 | 3 | 3 | 3 |
| linked | 200 | 3 | 3 | 3 | 3 | 3 |
| alternative | 48 | 3 | 3 | 3 | 3 | 3 |
| cancellation | 32 | 2 | 2 | 2 | 2 | 2 |
| sections | 32 | 2 | 2 | 2 | 2 | 2 |
| term | 32 | 2 | 3 | 2 | 2 | 2 |
| weekly | 32 | 2 | 3 | 3 | 2 | 2 |
| daily | 32 | 2 | 3 | 3 | 2 | 2 |
| collision | 32 | 2 | 3 | 3 | 3 | 2 |
| history | 48 | 2 | 2 | 2 | 2 | 2 |

The short-seat example shows why an optimistic limit alone cannot certify a timetable. An unavailable value is shown as a dash. Timing and memory measurements are in the raw record.

[Protocol](duty-protocol.json) · [Certificates](duty-results.json) · [Earlier windows](ONLINE.md)

```sh
python -m university.coordination.duty_study verify
python -m university.coordination.duty_study run --out tmp/dec27/coordination/new-duties
python -m university.coordination.duty_study export --out tmp/dec27/coordination/new-duties --archive tmp/dec27/coordination/new-duties.json --table tmp/dec27/coordination/new-duties.md
python -m university.coordination.duty_study verify --archive tmp/dec27/coordination/new-duties.json --table tmp/dec27/coordination/new-duties.md
```
