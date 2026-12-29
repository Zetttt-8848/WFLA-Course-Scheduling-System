# The five minutes that change a Berkeley timetable

**Keeping every previous recipient was possible in 38 of 54 published-data simulations. In each successful proposal, someone finished later and an instructor acquired 13 additional long breaks.** No option met every measured student and instructor preference at once.

These are retrospective fall 2026 Economics scenarios. Course counts and meeting records are public. Individual links are simulated. A repeated teaching label is a provisional match. The simulation keeps all 5,431 original lecture requests across six rosters, including unplaced students. Campus-wide demand, eligibility, room rights and staff availability are unknown. **Real university-wide feasibility remains unverified.**

[Design and primary sources](DESIGN.md) · [Earlier 15-minute failures](../linked_followup/README.md) · [Aggregate results](results.json) · [Independent checks](review.py) · [Flow certificates](certificate.py)

## Wednesday at 17:00

One teaching label appears in the [ECON 375 lecture in Evans 648](https://classes.berkeley.edu/content/2026-fall-econ-375-001-lec-001) and [ECON 100A in Wheeler 150](https://classes.berkeley.edu/content/2026-fall-econ-100a-001-lec-001). The first class reaches its booking end at 17:00. Teaching in the second normally starts at 17:10. The fifteen-minute cross-building assumption leaves a five-minute deficit on each of 13 Wednesdays. The actual walking and setup requirement has not been measured.

The later standard starts for 100A would leave 100 or 190 minutes. Either interval exceeds the 90-minute threshold for a long break. The teacher's other commitments are fixed. This proves that **changing the lecture clock within this grid cannot avoid 13 new long breaks**, even with complete freedom to reassign discussions. The earlier schedule already fails the transfer check. We use its measurements to quantify the tradeoff.

## A concrete comparison

Consider source row 222, the fixed, high-pairing simulation using the smaller conflicting room counts. It has 4,825 simulated people and 4,565 complete schedules before the additional staff check. All Monday meetings are unchanged in the Wednesday-only rows below. Times are local booking starts.

| Wednesday 100A / 140 | Transfer | Outcome | Original students finishing later | Students with more long breaks |
|---|---:|---|---:|---:|
| 17:00 / 18:30 | 10 min | Fails the transfer | — | — |
| 20:00 / 18:30 | 190 min | Keeps all 4,565 conditionally | 450 | 60 |
| 18:30 / 20:00 | 100 min | Keeps all 4,565 conditionally | 673 | 120 |
| 18:30 / 17:00 | 100 min | Short by 90 protected memberships | — | — |

The 20:00 move takes 100A to 21:30. All 450 of its earlier recipients finish later. Only 60 acquire more gaps of at least 90 minutes. A measure counting total minutes outside 09:00–17:00 alone would miss the later finish. The shared teacher trades 13 adjacent long classes for 13 long gaps. The longest continuous attendance span on that label decreases by 90 minutes. Preferences for making that trade are unknown.

Neither conditional alternative restores missing requests. Nine request groups remain below the descriptive 95% line, including ECON 100A + 141 at 19/47 and ECON 101A + 140 at 0/42. The unassigned remain in the denominator. The six fixed controls give 4,898 or 5,086 complete out of 5,431 at zero pairing, 4,685 or 4,873 out of 5,128 at half pairing, and 4,377 or 4,565 out of 4,825 at full pairing. In each pair the first count isolates disputed rooms and the second uses the lower published capacities.

## Why an exact exchange still fails

The [Registrar's switching process](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/) concerns entire weekly assignments. Both published lectures have a limit of 510 in Wheeler 150. A complete swap would require no additional lecture-room time. All 30 such comparisons failed to retain every person, with shortfalls of 30 in 20 cases, 60 in four and 90 in six. The 24 original time exclusions are linked to their 18:30 comparison rosters. All 24 still face a shortfall under the exchange. No prior outcome was overwritten.

In source row 53, every affected person has at least one compatible discussion. Yet a subset of 360 incumbents can reach only 11 sections with 330 seats. The [integer cut](certificate.py) proves the 30-person gap. No amount of individual selection among these same sections closes it. Across all 296 shortfalls, 96 include competition beyond the number who have no eligible option.

## Why sixteen earlier plans resisted every repair

In all 16, ECON 140 was already at 20:00 and the student pairing share was positive. Keeping 140 fixed leaves only 18:30 for 100A on Wednesday. The two 80-minute lectures would run from 18:40 to 20:00 and from 20:10 to 21:30. Each person attending both would gain at least 13 adjacent long classes, or 26 when Monday also changes. Their previous count was zero. No required discussion fits into the ten-minute interval. This rules out that particular move even if discussion assignments are unrestricted under the same durations. The [post-run check](obstruction.py) counts 60 such people in each of eight half-pairing plans and 167 in each of eight full-pairing plans. Other clock pairs are covered separately by the archived resource checks and flow cuts.

## Would changing only the room help?

- **Move 100A to Evans 648.** Monday conflicts with [ECON 271 in the fall 2026 departmental record](https://live-ucb-econ-drupal.pantheon.berkeley.edu/course/2026-fall-econ-271-001-sem-001). It lists 15:30–17:29, with room use to 17:30. The [general seminar list](https://econ.berkeley.edu/courses/seminars) instead ends that seminar at 17:00 and places ECON 291 in Evans 648 on Wednesdays. The [term-specific 291 record](https://econ.berkeley.edu/course/2026-fall-econ-291-001-sem-001) uses Evans 597. These December 29 checks corroborate the frozen term-specific rows. The 271 date range is unconfirmed and the conservative hold covers the regular term. The capacity of 648 is unknown. None of the 26 rooms in the separate [Evans inventory](https://odac.berkeley.edu/wayfinding/campus-buildings/evans-hall) has a listed maximum above 237.
- **Move 375 to Wheeler 150.** The known room holds leave the proposed interval clear and the building transition disappears. There are still only ten elapsed minutes. This proposal changes an outside course, and its 24 registrants' other commitments, site accessibility, instructor approval and booking authority are unverified. All 54 such records remain unresolved. No external course was moved in any conditional student result.

## All attempts are retained

| First reason or conditional outcome | Rows |
|---|---:|
| Room conflict, including holds in empty sections | 378 |
| Teaching transfer failure after the room check | 162 |
| Outside relocation with unresolved obligations | 54 |
| Cannot preserve all earlier recipients | 296 |
| Retains all earlier recipients under the modeled assumptions | 136 |
| **Total** | **1,026** |

The first two rows use ordered reasons. An additional 108 of the 378 room conflicts also fail the staff transfer. All 432 discussion-match comparisons received independent cut and cost checks. All 136 conditional outcomes retained original discussion memberships. Of those, 76 move only 100A and 60 change both lecture times. In the former, 450 people finish later and 60 have more long breaks in every row. In the latter, 673 to 840 finish later. The same simulated people recur across rows. Counts cannot be pooled to represent more students or schools.

[Code freeze](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/75a82b7004193de34c2f659c4c353c2c3d1e7fdf) · [Reproduction commands](DESIGN.md#reproduce)

The single attempts used one worker and stayed within the stated limits. Recorded construction and solution time totaled 9.37 seconds, including 0.31 seconds in the matching routine. The independent first-pass review totaled 9.23 seconds. Maximum proposal time was 2.88 seconds and process peak was 157.65 MiB. These component totals exclude startup and checkpoint I/O. Payload digest is `11b766e4bdf73d74c7c95384cce26060005d09ce7e231c10fc1ad41c1a88720e`.

~~~sh
python -m pytest -q university/berkeley/transfer_followup
python -m university.berkeley.transfer_followup verify
python -m university.berkeley.transfer_followup.obstruction
python -m university.berkeley.transfer_followup export --folder output/berkeley/transfer-review
~~~

Export recreates 1,026 cases, 432 cuts, 4,232 group comparisons and 34,860 paired distribution records. Use a new folder. A blank result for a blocked case is not a zero allocation. The teacher diagnostics on rejected calendars describe burden only and confer no assignment rights.
