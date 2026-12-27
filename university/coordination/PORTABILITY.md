# When can scheduling decisions be shared?

The [new-term entry point](LOCAL-ROUTING.md) plans one proposed term at a
time. It can use separate academic calendars, locations and offering rules.
A calendar or a catalog alone cannot establish enrollment, staffing,
student demand or capacity. The [local input review](LOCAL-REVIEW.md)
identifies some missing fields before a planner uses a file.

## Where symmetry is valid

| Shared representation | What remains distinct | When the reduction is safe |
| --- | --- | --- |
| Student paths | Every original person and every overlapping group | The same permitted path has the same consequences for each person in its block. Enrollment, eligibility and prior commitments must agree. |
| Academic section choices | Each actual teacher, meeting date, room and capacity decision | The labels refer to the same physical section and its student-visible meeting conditions agree. Selecting a path still requires enough seats under one actual placement. |
| Independent physical blocks | Contracts, rooms, seat pools and final enrollment | A proposed block has no retained resource or compulsory enrollment link to another block. The combined assignment still undergoes the global checks. |
| Repeated person-days | Every date, attendee, course order, room and transfer | The same daily protection table applies to every counted occurrence. The objective uses its original multiplicity. |

### Student paths and double majors

[Allocation blocks](allocation.py) retain every field except the local
identifier and the reporting dimensions of campus, year, majors and
disciplines. The key also includes the prior assignment, individual locks,
retention obligation, incident status, new-entry status and mandatory
minimum. Any eligibility rule that depends on a major, campus, discipline
or year must be encoded in the actual permissions, for example an
authorized tag and an applicable registration rule. A label alone has no
power to grant a reserved seat. If the campus policy requires a constraint
the schema cannot express, the planner needs an explicit extension and
new checks before use.

For each distinct combination of memberships, the integer solution keeps
the number of full and incomplete packages. The decoder matches the original
people to the corresponding terminal paths. It neither grants extra seats
nor changes the number of complete awards. A double major can appear in
two major totals and two major-by-year totals. In the schoolwide count
that person appears once. Deterministic order among otherwise equivalent
IDs provides reproducibility. It provides no evidence of a lottery,
priority policy or individual entitlement.

### Similar positions and shared resources

The [physical planner](placements.py) can share a path for the same
section, meeting dates, contact duration, mode, campus, building and
features while keeping distinct placement variables. A common clock does
not make two instructors or rooms interchangeable. Their contracts,
collisions, occupancy, reserved seats and qualification checks remain
attached to the physical decision.

The [connected proposal](connected_offerings.py) identifies rooms and
teachers with many eligible sections. In this proposal only, a section may
temporarily set aside an option using such a resource if another option
for that same section gives identical dated meetings, seat supply,
duration, campus, building, mode and room features. Hard locks and
positive minimum teaching commitments are protected. This operation
can remove the only globally successful combination. The tiny restore
case in [the results](CONNECTED-OFFERINGS.md) therefore exercises the
fallback that restores the complete original domain. A failed local
proposal cannot certify infeasibility.

Even without common resources, personal access or timing can couple
students across tentative blocks. A successful proposal must support a
single combined enrollment and meet the original verification checks.
Variable demand, optional or alternative requests, and other cases
outside the complete-placement certificate take the general joint path.
Both branches share the same overall solve budget. Time spent on a
proposal leaves less for a fallback. An unresolved search has no
verified K.

### What transfers between institutions

The [calendar exercise](calendar-routing-protocol.json) preserves all 41
earlier synthetic input definitions, including assumed templates and
the former transfer split. Every roster is small and artificial. Labels
for four programs and an artificial class year do not cover a school's
programs or establish its enrollment mix. There is no new holdout from
that exercise. The 50,000-person network is a separate repeated-block
stress test. Uniform courses, repeated local structures, fixed requests
and a limited number of cross-block resources help decomposition. Tightly
interconnected electives or assignments with individualized permissions
can leave a single large block. Solving one network supplies no lower
bound on another school's coverage or runtime.

A verified timetable applies to its specific term, demand, permissions
and deadlines. An independent reviewer must re-establish the denominator,
availability and authorization for a real school. New-term proposals do
not override approved enrollment. The protected supplement workflow
preserves issued assignments, and the [incident workflow](../campus/INCIDENTS.md)
preserves delivered teaching and original affected identities.
