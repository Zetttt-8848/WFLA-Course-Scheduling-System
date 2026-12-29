# ECON 101A and 140 · One clock for every discussion

[Registered experiment](../linked.json) · [Earlier lecture study](../README.md) · [Room policy](../../policies/BERKELEY_BOOKING.md) · [Source files](source.py)

This development study uses UC Berkeley's fall 2026 published sections with hypothetical student links. It preserves the 18 original sets of requests, the identities of everyone who previously got the full schedule, section limits, room assignments, instructor labels and cumulative instructional minutes. The 5,431 lecture enrollments are registration counts. They do not establish individual requests, permissions, or a campus-wide service rate.

## Which schedules are compared?

Each of the 18 rosters has one fixed control. For each of six lecture pairs, try both protection rules in the [original protocol](../linked.json). The six pairs comprise the two ECON 101A choices and three ECON 140 choices, including the pair as printed. The two teachers have separate, otherwise fixed credit labels. The posted ECON 140 common final stays in place. The Monday 15:00 ECON 101A proposal uses the [group 8 guideline](../../census/faculty_detail/extension/berkeley_econ_finals.md) with its existing exam room. Authorization and actual exam seating remain unknown.

The six discussions are in distinct rooms, with no published instructor assignments to move. One discussion has 14 hourly start choices. Three are excluded by the prime-time rule. Five have three 90-minute choices each. Enumerate the full 20,412 tuples before assigning students. A section with zero assigned students still occupies its declared time. Record every exclusion and a digest in canonical order. A vetoed lecture pair keeps a row in every affected panel. No student solution is claimed for it.

We compare the fixed registration and [more recently checked dates](../../census/faculty_detail/extension/berkeley_econ_dates.md). Room occupancy starts at the reservation time. For a physical class, attendance starts ten minutes later. Registration end labels at :29 and :59 map to the next half hour. The three transition scenarios require 0, 10 or 15 minutes between different buildings. Online meetings follow the original v1 convention. The [room review](../../policies/BERKELEY_ROOM_AUDIT.md) and [multi-department records](../../policies/BERKELEY_MACHINE_STRUCTURES.md) supply additional occupied times. Undated outside classes reserve the full regular semester. External co-listed rows can refer to the same use. Their union blocks proposed ECON activity, without treating them as additional rooms or distinct enrollment rights.

## Why an earlier schedule may already be blocked

The [printed teaching groups](../../policies/BERKELEY_STAFF.md) link some undergraduate lectures to other teaching. These matches are provisional. No personal names or individual student records enter the release. A conservative check holds every matched commitment. For example, the existing 21966 and 21898 meet on Wednesdays in different buildings with ten minutes between them. Neither may move in this experiment.

We apply two checks to the same single proposal. The conditional count covers the original undergraduate teaching scope with all known room holds. The expanded audit also enforces the shared teaching commitments. A fixed transition failure blocks the expanded result before any decision over the six discussions. In this case `K` stays blank, the conflicting dates are counted, and the original-scope diagnostic remains in `conditional_K`. Changing a lecture outside the registered set, shortening travel or assuming two instructors would require a separate experiment. The aggregate diagnostic never supplies a pass under a failed constraint. One outside instructor location, individual discussion assignments, two untimed credit matches, one single-course exam and part of the campus occupancy remain uncertain.

## Optimization, protection and replay

One binary decision selects a clock for each discussion. A nonnegative integer counts each full route chosen by people who share the same requests and prior sections. Enrollment across routes using a discussion at a particular clock cannot exceed that discussion's limit multiplied by its selection indicator. Every lecture and each required component is charged once. A previous recipient must retain a full path. The other requests remain optional in the numerator and always stay in the denominator.

Both policies prohibit an increase in any prior recipient's or identified teaching label's daily peak minutes or adjacent long classes. The second also protects longest continuous attendance and total minutes outside 09:00–17:00. Classroom minutes have unit intensity. The comparison includes teaching days, long gaps, changes of building and lunch windows. Preferences, teaching preparation and assessment effort are unobserved.

For N students let B equal 2N + 7. Reward each extra complete schedule by (N + 1)B, charge B per incumbent with increased early or late minutes, then one per switched incumbent discussion or moved discussion section. At most 2N individual discussion changes and six shifted sections occur. The aggregate weights therefore preserve the registered priority order exactly. The two movable lectures have no other timed teaching credit on their labels and the available lecture options cannot increase their out-of-window minutes. The same check applies independently to every recorded teacher.

The primary CP-SAT run has a 60-second search limit, one worker, seed 261253 and a 1,024 MiB budget. Construction and independent audit times are recorded separately. An over-budget record remains in the archive and is excluded from scoring. The saved attempts contain aggregate route changes. The audit reconstructs deterministic simulated IDs within each equivalence class, checks every assignment and reconstructs all nine before/after distributions at individual level.

For every fixed resource or discussion-clock option use a nonnegative integer price measured in millionths. Subtract each route's prices from its scaled reward. For each group take the largest residual, adding a zero option only if the person was unserved. Multiply by group size. Add the fixed resource prices times their supplies and, for each movable discussion, the maximum across clocks of price times supply less any movement fee. This bounds the total reward because every selected route incurs only the prices of the resources it uses. Integer division downwards gives a valid upper bound. A second calculation can restrict residuals to each simultaneous clock selection and take the largest bound. GLOP suggests prices. Replay uses only integers and fresh assignment data. Any remaining bound gap stays open.

## Reproduce

~~~sh
python -m pytest -q university/berkeley/linked_followup
python -m university.berkeley.retime_run verify
python -m university.berkeley.linked_followup run --folder output/berkeley/v3b-replica
python -m university.berkeley.linked_followup collect --folder output/berkeley/v3b-replica --archive output/berkeley/replica.json
python -m university.berkeley.linked_followup verify --archive output/berkeley/replica.json
python -m university.berkeley.linked_followup export --archive output/berkeley/replica.json --folder output/berkeley/v3b-tables
~~~

A completed attempt is replayed when resuming. An interrupted attempt without output stops execution and preserves the checkpoint. Tied assignments, runtime and environment hashes can differ across replications. All `pass_95` fields remain null. The aggregate exports retain the selected, vetoed and budget-limited panels.
