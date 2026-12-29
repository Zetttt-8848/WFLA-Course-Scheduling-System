# Can a timetable preserve an instructor's connection and every previous recipient?

[Registered grid](design.json) · [Prior outcomes](../linked_followup/README.md) · [Source projections](evidence.py) · [Integer check](certificate.py)

This is a development study of 13 Wednesdays in fall 2026. It follows the [v3b archive](../linked_followup/results.json). All its failures were known before choosing this grid. The university did not supply individual demand, assignment approvals, comprehensive calendars or individual travel requirements. Records use a provisional shared teaching label. Evidence is classified as `public_simulation`. Every real service count, approval and pass field stays unknown.

## The constraint

Assume the same teacher holds [ECON 375](https://classes.berkeley.edu/content/2026-fall-econ-375-001-lec-001) and [ECON 100A](https://classes.berkeley.edu/content/2026-fall-econ-100a-001-lec-001). Wednesday instruction in Evans 648 ends at 17:00, followed by 17:10 in Wheeler 150. This leaves ten minutes. Keeping both bookings in those buildings cannot satisfy a fifteen-minute inter-building requirement. No rearrangement of discussion memberships changes that inequality.

Under [Registrar classroom policies](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/), room use begins at the assigned clock. Teaching customarily begins ten minutes later. Those minutes also serve classroom setup. We retain the parent assumption, with no extra setup allowance and the full fifteen-minute stress buffer for cross-building travel. Whether an actual individual can make the connection remains unknown. The same-building alternative removes a building transition under this specific rule. It does not produce fifteen elapsed minutes.

The approved-block table offers three 90-minute starts on Monday and Wednesday. Each class retains all 26 dates and 80 minutes of instruction per meeting. A five-minute shift does not fit the general-assignment grid. We do not shorten instruction, displace outside users, move exams, authorize an overflow room or exempt students from attending.

## What can be requested

The Registrar permits a departmental scheduler to request an exchange within a department or cluster if the complete day, time and room assignments transfer intact. Additional policies still apply. Both 100A and [ECON 140](https://classes.berkeley.edu/content/2026-fall-econ-140-001-lec-001) have a 510-person enrollment limit in the same auditorium. The published blocks are Monday/Wednesday 17:00 and 18:30, respectively. Exchanging these preserves the weekly room-use union. A 20:00 slot in a predecessor is hypothetical. A Wednesday-only change is a split booking requiring separate review. Other moves also need specific authorizations. Under the week-count convention the ordinary and switching deadlines work out to September 4 and 11. These are retrospective comparisons.

The [final groups](https://www.registrar.berkeley.edu/calendars/final-exam-groups/) are guidelines and course changes can affect exams. The [term table](../../census/faculty_detail/extension/berkeley_econ_finals.md) places all three 100A choices in group 19, with 140 in common group 3. Retain the actual December 18 and December 14 exams, respectively, both 15:00–18:00, including their posted rooms. No claim of exam seating, approval or a rule about mixed daily patterns follows. An inherited Monday ECON 101A move retains its parent's separate, provisional group 8 exam.

## Source audit

On December 29 UTC we compared registration numbers, meeting days, dates, time, mode, seats, counts, units and final fields with three individual class pages. The projection stores only course information and counts. The access times in `PAGES` are request starts in UTC. Term-effective timestamps are unavailable. Observed enrollments and limits are 510/510, 489/510 and 24/50 for 100A, 140 and 375. There is no posted final field for 375 in this check. Public enrollment does not establish attendance or rights to any other section.

- The [Evans inventory](https://odac.berkeley.edu/wayfinding/campus-buildings/evans-hall) at 23:08:55 UTC listed 26 rooms with a maximum of 237 persons. A maximum occupancy cannot justify more instructional seats. The [department identifies 648 separately](https://econ.berkeley.edu/grad/current/new-arrivals). Its capacity is unknown. Moving 100A bodily into 648 also encounters [ECON 271](https://econ.berkeley.edu/courses/courses?term_reference=29&page=2) on Monday 15:30–17:30. Attempts to confirm that seminar's dates from its individual page returned HTTP 504. Hold the entire regular term for all eight additional 648 observations beyond the parent's scope. An overlap under that rule is a conservative veto.
- The [Wheeler listing](https://odac.berkeley.edu/wayfinding/campus-buildings/wheeler-hall) at 23:08:56 UTC showed 744 maximum and 741 standard for the auditorium. The [classroom database](https://classrooms.berkeley.edu/classroom-database/wheeler-auditorium-0150) gives 744 seats. All exceed the existing limits. Moving only 375 into the auditorium at 15:00 on Wednesdays still needs its 24 students' other paths, accessibility and instructor clearance, a complete calendar and a booking. It is an outside-class sensitivity with no service score.
- The [two-room review](../../policies/BERKELEY_ROOM_AUDIT.md) and [staff comparison](../../policies/BERKELEY_STAFF.md) establish observed uses only. The 301 location, individual identities, untimed duties, 173 uncredited discussions, outside exam locations, qualification decisions and campus permissions remain unresolved. Unknown data never unlock an actual booking. The dates are instructional dates, excluding breaks and review week.

## Fixed finite grid

Keep all 78 v3b records at fifteen minutes. The 54 with an assignment include six controls and 48 optimized conditional allocations. For each, consider the full product of the three starts for 100A and 140. First apply them on both weekdays. Then apply them to Wednesday only, keeping Monday fixed and suppressing the identical unchanged control. Add the two one-way physical moves separately. This yields 19 rows per origin, including collisions and unchanged failures, or 1,026 rows. Every one of the 24 earlier room exclusions has a distinct link to the full exchange of its 18:30 sibling with the same 101A pattern and protection. The sibling contributes a genuine comparison roster. The excluded source keeps no score. No roster is pooled across trials.

Keep every lecture request, credit, seat limit, discussion clock and prior completed ID. Originally missing schedules remain in their original groups and denominators. This isolates retention. No pair of unmatched people may be exchanged to hide displacement. First check the unchanged discussion assignments. For every clock pair surviving the independent resource and instructor screens, allow one additional comparison. A recipient of 140 may switch to another one of its 17 linked discussions. All non-140 components stay fixed. Meetings with zero users still occupy their rooms. Instructor contact times for discussions cannot change. Eligibility for a discussion switch is hypothetical. All other users and calendar commitments are frozen.

## Burden and certificates

The prior policy protects each person's peak and adjacent long classes. The fixed and edge-guard variants also protect continuous span and minutes outside 09:00–17:00. These ceilings now apply to every conditional recipient, including additions, and all observed teaching labels. The invalid reference is measured only to describe burden. The fifteen-minute condition is checked independently before admitting any candidate. Compare the nine parent measures and latest daily finish over the term. Report improvement and deterioration counts, means, median, nearest-rank P90 and P95, and largest values and changes. A weakly nonworsening result requires zero individual increases across all ten measures for both populations.

Each group with the same requests and incumbent path supplies its count to an integer flow. Each available edge consumes a single constrained discussion seat. A 100A recipient without 140 has only the original discussion edge. Other paths stay unchanged. First maximize retained memberships. Any positive shortfall rejects the proposal. Among maximum flows, minimize the number of people with any deteriorating measure, then the number changing discussions. A penalty of N + 1 dominates all possible switches. This pins the priorities without a survey-based utility claim.

An independent reader reconstructs each edge, its integer cost, capacity and assignment from the published inputs. The residual source reachability set certifies a cut equal to the achieved flow. Its requests minus neighboring seats give the exact shortfall in this limited model. A zero-price source reaching all nodes provides integer potentials checked against every residual arc. Nonnegative reduced costs exclude a cheaper circulation at the same cardinality. A successful assignment is reconstructed ID by ID. A failed flow's unmatched counts are evidence of a bottleneck and never a replacement timetable.

## Reproduce

~~~sh
python -m pytest -q university/berkeley/transfer_followup
python -m university.berkeley.linked_followup verify
python -m university.berkeley.transfer_followup.evidence
python -m university.berkeley.transfer_followup run --folder output/berkeley/repair-run
python -m university.berkeley.transfer_followup collect --folder output/berkeley/repair-run --archive output/berkeley/repair.json
python -m university.berkeley.transfer_followup verify --archive output/berkeley/repair.json
python -m university.berkeley.transfer_followup export --archive output/berkeley/repair.json --folder output/berkeley/repair-tables
~~~

Append `--fetch` to the evidence command for a fresh online comparison. Run and export paths must be new, except that a resumed run can independently verify completed records. An interrupted solve with a start marker and no attempt is preserved without retry. The single-threaded integer flow algorithm has no seed. A proposal exceeding 60 seconds including construction or a process high-water mark of 1,024 MiB is recorded and excluded from scoring. Independent audit time is separate. Environment and elapsed times can change across reproductions.
