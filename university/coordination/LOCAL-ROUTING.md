# Local new-term and protected enrollment checks

This adapter reuses the [connected proposal](connected-offerings-protocol.json)
and [shared placement solver](PLACEMENTS.md). It has no score in any institutional
ledger. Keep inputs, plans, records and diagnostics in a private, access-controlled
directory. No network or school-system write is needed.

## Which operation to use

Use `new` only for a term without existing registrations. Published placement
suggestions are optional. The solver removes suggestions from the search,
honors actual hard locks and runs the full fallback within its frozen budget.
A constructive proposal must pass the original independent checker.

Use `supplement` for a pre-term approved timetable with registrations. Include
**all** students and their original requests in the same `campus-1` input for
both the baseline and the proposed allocation. Supply the validated raw
`input_hash`, `open`, and `assignments` object from the original schedule as
`--before`. Assignments include an empty object for each unassigned student.
Every existing opening and closure, meeting, instructor, room and size is fixed.
Every nonempty registration is preserved in full, including partial awards.
Only previously unassigned people can receive new places. This deliberately
restricts search. A failed attempt cannot rule out a different approved plan.
Neither operation handles an ongoing term or an incident. Use the separate
[incident workflow](../campus/INCIDENTS.md) once delivery has started.

~~~sh
python -m university.coordination.local_routing new --input term.json --record proposal.json
python -m university.coordination.local_routing verify --input term.json --record proposal.json
python -m university.coordination.local_routing supplement --input term.json --before current.json --record additions.json
python -m university.coordination.local_routing verify --input term.json --before current.json --record additions.json
python -m university.coordination.local_routing difference --input term.json --before current.json --record proposal.json
~~~

The private record retains the full plan, original enrollment denominator,
source and manifest hashes, coverage by subgroup, diagnostic reasons, search
status, verification digest and the original operational limits. To extract
a private raw plan in Python use
`university.coordination.study.read(Path("proposal.json"))["solver"]["plan"]`.
The default `development` budget and optional `--variant stress` use the
existing campus configuration, always one worker. Independent verification
takes its settings from the sealed record. Outputs are created once. Records
and raw plans may contain direct identifiers. The console prints aggregate
counts only. Exit codes are 0 for an audited allocation, 1 for an unresolved
solver attempt and 2 for a validation or file error. No exit code means
formal acceptance. Timings are local observations without a service claim.

`difference` compares a new-term proposal with a separately supplied valid
reference **after** the search. It has no mutation or publication path.
Its output includes physical changes, registration gains and losses, changed
student schedules and instructor exposure. For `supplement`, the same
comparison is mandatory during allocation and verification. Physical
differences require scheduled sections with ordinary room and teacher
assignments. Unknown or unsupported comparisons fail closed.

## Fixed adapter checks

Before running adapter tests, fix the following synthetic cases. Compare
the new-term and fallback methods with the existing exhaustive miniature
witnesses, including alternative courses, room access, reservations,
joint instructors and unavailable mandatory duties. For a three-person,
two-course instance, enumerate every complete-or-empty baseline, a
short-capacity variant and a partial prior registration. Compare the
protected method with exhaustive valid assignments that retain all old
awards and fixed appointments. Include the impossible attempt to move a
protected person, an unresolved proposal, changed documents, changed
baseline or plan, invalid history, duplicate keys, redacted output and
pre-existing destinations. All checks are unit tests. No new performance
experiment, held-out evaluation or institutional result is registered.
