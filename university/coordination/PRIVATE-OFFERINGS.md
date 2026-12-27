# Build a first timetable from available offers

Use this local workflow for a new registration cycle with a complete `campus-1`
document. The input describes available teaching options, course requests and
institutional restrictions. The solver has no argument for prior student awards.
It ignores the optional `published` map, keeps hard `locked` choices, and
constructs room, teaching team, meeting time and section assignments.

The resulting record contains student IDs and individual schedules. Keep it in
a private location under the institution's access rules. The program reads
local files, writes one new record and sends nothing to a public dashboard.
The terminal summary contains counts, status and the evidence category.

## Command line

Run the following from the repository root using the Python environment with
the project's dependencies. Replace each placeholder with an authorized local
file path. The record path must be unused. Verification takes the same input
and the record from the first command.

```sh
python -m university.coordination.new_offerings_cli solve --input "private/campus.json" --record "private/cycle.json" --variant stress
python -m university.coordination.new_offerings_cli verify --input "private/campus.json" --record "private/cycle.json"
```

The development budget is 20 seconds and 768 MiB. The stress budget is 120
seconds and 1152 MiB. Both use one worker. Search time and subsequent audit
time are recorded separately. Exit code 0 means the checker accepted a
schedule under the declared constraints. A safe partial allocation can also
have exit code 0. Inspect K and N before considering any use. Code 1 means
there was no witness. Code 2 indicates an invalid command, file or verification
failure. The CLI does not overwrite an old record.

A verified local record retains `pass_95 = null`. Even a complete synthetic
schedule cannot establish an institutional result. The local digest detects
changes to the inputs and recorded allocations. It cannot identify who
authorized a source or prove that a university supplied its complete population.

## What an offering must contain

The [input validator](../campus/schema.py) defines the accepted fields and
the [independent checker](../campus/audit.py) evaluates each assignment.
Supply one consistent institution, term and scenario with the original
evidence category and enrollment denominator.

- Include every in-scope person with program memberships, year, permitted
  courses, required counts, credit limits, accessibility needs and applicable
  enrollment restrictions. Represent unanswered demand explicitly.
- Identify physical courses, aliases, registered components, allowed linked
  groups, tags, seat pools, reserved places and prior occupancy. Define
  course-specific contact hours and effective meeting dates when applicable.
- Include the eligible teaching team and room for each authorized appointment.
  Provide real workload caps, availability, capacity, equipment and both travel
  directions for each relevant building pair. The system cannot manufacture
  unknown openings, instructors or missing travel authorizations.
- Encode each immutable appointment as a section lock. If a student already
  has an award that must survive an incident, use the repair workflow below.
  An optional map of suggested teaching positions cannot protect that award.

The [small exercises](new_offerings_audit.py) illustrate co-teaching, faculty
availability, room access, linked discussion sections, cross-listing, reserved
seats, shared pools, directed travel and mandatory locks. They are artificial.

## Python example without private files

```python
from university.coordination.new_offerings import execute
from university.coordination.new_offerings_audit import altered

campus = altered("directed")
bundle = execute(campus)
summary = bundle["summary"]
print(summary["K"], summary["N"], summary["hard_violations"])
print(bundle["solver"]["route"], bundle["solver"]["proposal"]["status"])
```

A physical proposal can be safe for staff while an individual student still
cannot attend it. In that case, the original joint model can change the
tentative positions and decide which classes to open. The two accessibility
exercises deliberately force this distinction. The fast route requires
complete first-choice service and tight seat and class-count bounds. Those
bounds do not establish optimal comfort or instructor workload.

## Protect an existing timetable

For an incident affecting current students, use
[`coordination.repair`](runner.py) on the original term, an independently
verified published schedule and the dated event. The new-offerings CLI
rejects an already projected teaching history. A repair report distinguishes
the number of affected students restored, continued intact service, edits,
deadline compliance and the independent hard-constraint audit.

```python
from university.coordination import repair
from university.coordination.new_offerings_cli import verify

def repair_local(original, published, event):
    if not verify(original, published):
        raise ValueError("A verified prior schedule is required")
    prior = published["solver"]["plan"]
    result = repair(original, prior, event, strategies=["global"])
    return result["methods"]["global"]
```

A feasible diagnostic repair may still miss the student, edit or deadline
requirements. Keep the original record and inspect the returned change report
before issuing any timetable.
