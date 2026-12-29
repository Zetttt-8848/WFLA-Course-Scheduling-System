# UT Austin · Moody room closure experiment

This document fixes the interpretation of the [registered experiment](interruption.json)
before measuring its 369 policy cells. It leaves the registration and the earlier
[facility record](moody.json) intact. The question is how many dated teaching activities
could retain their entire original time interval after a hypothetical loss of space.
The evidence class is `public_simulation`. Student outcomes and actual booking authority
remain unknown.

## Sources and access

The University of Texas at Austin owns its original materials and does not endorse this
independent study. University pages, class listings, projections, names, label keys and
mapping tables stay outside this release. Links and attribution follow the university's
[website policies](https://tech.utexas.edu/about/it-policies/), reviewed on 2026-12-29 UTC.
No sign-in, booking request, server modification or bulk recollection is needed for the
public checks.

| Source | Scope and checks |
|---|---|
| [Fall 2026 course PDF](https://registrar.utexas.edu/schedules/269/print), retrieved 2026-12-26 UTC | [Printed components](../policies/AUSTIN_PRINT.md) and [supplementary dates](../policies/AUSTIN_NOTES.md), matched to frozen local projection hashes. The registrar directs readers to an authenticated system for current offerings. |
| [2026–27 calendar](https://registrar.utexas.edu/calendars/26-27), checked 2026-12-29 UTC | Local dates from August 24 through the December 7 last class day. Exclude Labor Day and November 23–28. The final exam period is outside the window. |
| [Moody facilities](https://moody.utexas.edu/about/facilities/room-overview), retrieved 2026-12-26 UTC | The index and all 38 detail pages agree byte for byte with the [frozen manifest](moody.json). A second parser inspects room type, unit, capacity, access positions, equipment and workstation platform. Descriptions are snapshots. |
| [Registrar room scheduling](https://registrar.utexas.edu/staff/rooms), checked 2026-12-29 UTC | Special events and restrictions on use can make a gap unusable. General purpose classroom reservations require institutional authority. Departmental control, after-hours access, media support and local approval remain unverified. |

Two source checks give the same occupied components in these buildings under both
[P85 rotation phases](../policies/AUSTIN_ROTATION.md). All 576 undergraduate-numbered
and 110 other printed components here have room, clock and ordinary projected dates.
Ranks describe course numbers. They do not identify who is enrolled. The program checks
each projected date against a separate calendar expansion. It refuses a changed edition
that would need new assumptions for the denominator.

### Equipment decisions made before timing

The original feature flag represents mention of a word. A new review distinguishes it
from a positive assertion in a detail field. Keep the original source requirement whenever
either description affirms it. A destination needs explicit detail support for that
feature. Review of the four discrepancies below used the original pages and the linked
official pages on 2026-12-29 UTC.

| Room | Interpretation |
|---|---|
| [DMC 2.106](https://moody.utexas.edu/about/facilities/room/dmc-2106-moody-auditorium) | Whiteboard detail is negative. This room cannot substitute for a room requiring one. |
| [DMC 3.208](https://moody.utexas.edu/about/facilities/room/dmc-3208-wendy-howard-berk-family-multimedia-newsroom-jou-computer-classroom) | The overview lists a board and the detail denies one. Preserve the requirement as a source, deny the feature as a destination. Preserve six peripheral workstations separately from 25 chairs. |
| [CMB 2.102](https://moody.utexas.edu/about/facilities/room/cmb-2102-moody-classroom) | Narrative indicates projection. The display field specifies an LCD. Require projection on departure and withhold projector credit on arrival. |
| [CMA 6.146](https://moody.utexas.edu/about/facilities/room/cma-6146-moody-classroom) | The count agrees but the unit changes from student to attendee. Exclude it in both directions and keep all its affected bundles in the denominator. |

A destination must preserve the recorded room type and seating unit, meet the original
unambiguous capacity, keep the same accessibility category and provide at least as many
specified positions. Match both number and named platform of student workstations.
Preserve required projection and board support. Exclude studios, missing or conflicting
capacities, layout alternatives and missing accessibility information in both directions.
An incomplete clock blocks reuse of that room. Equipment beyond these fields, software,
accessibility suitability, actual attendance, staff availability, in-transit time and
substitute-room approval are unverified. No 2013 room, new chair or spare enrolment slot
enters the resource set.

## Damage and recovery unit

For every one of the 38 rooms and separately each of CMA, CMB and DMC, close the selected
space from Monday October 12 through October 12, October 18 or December 7 inclusive.
Compute all three policies for each of the 123 incidents. Preserve earlier days and every
other occupied interval, including non-undergraduate and unresolved candidate holds.

On a given date and source room, take connected components under **strict overlap** of
printed half-open intervals at all levels. Keep every component containing an undergraduate
claim as one bundle. An overlapping graduate interval may connect claims. End-to-start
touching preserves two bundles. A relocation moves every member together at its own
unchanged time. Component counts remain separate and their nominal capacities are never
added. An ineligible source remains uncovered. Empty incidents are inapplicable.

The three policies permit no substitution, same-building substitution, or substitution
across the 38 audited rooms. The last policy assumes zero transfer time for a conditional
space-only scenario. A whole-building closure leaves no same-building option.

## Optimization and independent checks

Let `u_i` be the number of undergraduate component-dates in affected bundle `i`.
Every assignment variable chooses a single admissible room for one bundle. Each bundle
has at most one target. All replacement intervals at a destination on a date share
non-overlap constraints. For intervals with a common minute, the last starting interval
triggers a clique constraint covering the others.

CP-SAT maximizes a reward of `1 + sum(u_i)` per covered bundle minus `u_i` for each
cross-building relocation. One extra bundle always outweighs every possible crossing
penalty. There is no tertiary preference. Movements and teaching-label counts can vary
among equivalent optimal solutions.

The independent verifier rebuilds 1,440-bit occupancy masks from both print projections,
rechecks all candidate rooms and verifies every counterfactual ordinal against the
complete affected set. A second algorithm sweeps each day in start order. Its state is
the sorted set of occupied replacement rooms with their release times. It explores
leaving the bundle uncovered and every admissible placement, retaining the best
coverage and then least crossing cost per state. Equal states have the same possible
continuations. No decision spans dates, so their optima add. It reports the exact upper
bound and the least crossing cost at that bound. A timeout or state limit yields a
failure. It never proves infeasibility.

The room-only threshold is the integer comparison `100 × covered >= 95 × bundles`
on a nonempty incident within budget. No formal campus feasibility, student recovery,
faculty recovery, workload gain or actual conflict total is inferred. Distinct printed
teaching labels include all co-occupants, can overlap between losses and moves and
may conflate different people. Missing labels remain counted separately for
undergraduate components.

## Reproduction and rollback

Each policy gets one attempt with seed 261252, one search worker, 30 seconds and
1,024 MiB process peak. The time gate adds the full shared source and calendar setup
to each individual proposal and independent audit. Process import, Git verification,
checkpoint I/O and subsequent archive replay are outside that computational interval.
The machine, exact analysis commit, analysis digest, source digest, timestamps,
separate timings and high-water memory travel with the archive. A started cell with
no result is recorded as interrupted on recovery. Never rerun it to improve a score.

Public checks require the repository's Python environment.

~~~sh
python -m pytest -q university/longhorn/test_interruption.py
python -m university.longhorn.interruption check
~~~

For authorized local analysis, use the two checked projections and the 39 HTML files
described in the [source instructions](README.md). Set `WFLA_AUSTIN_PRINT`,
`WFLA_AUSTIN_NOTES` and `WFLA_AUSTIN_MOODY`. Use Beautiful Soup 4.14.3 and the
archived OR-Tools version. Stop if the source is restricted or permission is absent.
The source-aware verification command uses the independent audit without invoking
the CP-SAT optimizer. Where dynamic HTML bytes changed, the optional
`--equivalent-html` flag allows a separately labelled replay only when all original
and newly checked features still agree.

~~~sh
python -m university.longhorn.interruption sources --authorized-local
python -m university.longhorn.interruption verify --authorized-local
~~~

An independent reproduction uses a fresh private checkpoint directory and a new
archive filename. Supply the full analysis commit from the released session as
`FROZEN_SHA`. Keep the original measurements. After a process crash, first confirm
the old process has exited, remove only that private directory's stale `running.lock`,
and repeat the run command against the same checkpoint directory.

~~~sh
python -m university.longhorn.interruption run --authorized-local --freeze FROZEN_SHA --folder PRIVATE_CHECKPOINTS
python -m university.longhorn.interruption collect --folder PRIVATE_CHECKPOINTS --archive PRIVATE_REPLAY.json
python -m university.longhorn.interruption verify --authorized-local --archive PRIVATE_REPLAY.json
~~~

A public witness contains only the rank of a hypothetical replacement within each
independently reconstructed eligible room list. Zero represents no placement. The
archive has no printed component identifiers, dates of individual meetings, minute
boundaries, source mappings or instructor keys. No timetable is mutated. To roll
back, discard the hypothetical choices and return to the unchanged source projection
when the original room reopens. An unresolved closure still means lost activity.
