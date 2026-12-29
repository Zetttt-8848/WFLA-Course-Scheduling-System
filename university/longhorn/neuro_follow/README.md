# UT Austin · Protecting students from longer gaps

**Pre-registered development experiment.** The [original six-slot study](../README.md) concerns one 17-credit Neuroscience and Computer Science sample term. The [follow-up protocol](../neuro_followup.json) locks the same P82–P93 decisions, same projected meetings, original course alternatives, unserved students and hypothetical net quotas. No unlisted seat, registration authority, instructor, room or available hour is added. Every full-campus result stays unknown.

## Frozen comparison

The study uses each combination of the four course evidence editions, both laboratory rotations and all three transfer requirements. Each panel tests all nine previous population and net-quota combinations. Each policy starts from the same [original protected allocation](../neuro_results.json). Each student must retain the original completion status. An empty assignment retains its place in the denominator.

* **gaps** protects each person's busiest day, number of adjacent long meetings and number of gaps lasting at least 90 minutes.
* **all** protects all eight metrics, including days on campus, longest continuous stretch, missed lunches, time outside 09:00–17:00 and building changes.

Among admissible assignments the objective minimizes, in order, total long gaps, missed lunches, sum of individual continuous peaks, minutes outside 09:00–17:00 and building changes. Each term occurrence counts. Waiting for 90 minutes is a gap even when a student might use it productively. A lunch requires 30 free minutes inside 11:30–14:00. Long meetings last at least 75 minutes and are adjacent with under 20 minutes between them. Continuous stretches bridge at most 10 minutes. Metrics refer to reserved class time. No course difficulty, commuting preference or staff availability was measured.

## Search space

The v1 daily lower bound and zero adjacent pairs hold for every previously protected person. The new search builds profiles meeting those two conditions. It combines equivalent dates only if every candidate clock and site agree, multiplies the term objective by frequency, and checks the room rotations on the actual dates. Residual daily budgets prune whole branches. Different registration numbers with equivalent calendars and final-exam restrictions stay separate resource choices.

For each injective CS pool mapping and every original block order, pick one route per block. The first surviving sorted profile minimizes the block's objective at its turn. Registration and room variants use the first remaining identifier in sorted order. Lock all corresponding resources before selecting the next block. Cache identical conditioned searches within the panel. Keep the entire incumbent if the new objective fails to improve. This is a greedy block search. It may miss gains requiring smaller groups or revisiting earlier choices. A time limit or a failed order gives no impossibility proof.

## Separate capacity question

Each complete student occupies one of c shared C S 312 lecture pools. For a uniform hypothetical quota q, K ≤ min(N, cq). Test q = ceil(ceil(95N / 100) / c) and the preceding integer for every N. Replicate the simultaneous unit-quota witness from the smallest v1 cohort, truncate at N and retain all empty assignments. The check rebuilds every course and room claim. The minimum uniform quota may be reported only when the lower quota is ruled out, the upper witness meets the exact target, and checks and timing pass. This is a boundary on a common net quota. It does not identify physical seat additions or guarantee 100% service.

## Verification and replay

The preparation limit is 180 seconds per panel. Both policies and their audits share 60 seconds per original cohort. Both sensitivity points and their audits share 60 seconds per N. Search stops at the deadline or at a conservative 90% memory guard during enumeration. The operating-system high-water mark must remain at most 1,024 MiB. Each panel runs once with one worker. The recorded seed is 261254. Search order is deterministic. A started panel cannot be overwritten. Process startup, reading the pinned projections and the follow-up independent replay are separate.

Run the small independent examples without any private projection.

~~~sh
python -m pytest -q university/longhorn/neuro_follow
~~~

To reproduce the prospective experiment, set WFLA_AUSTIN_PRINT, WFLA_AUSTIN_NOTES and WFLA_AUSTIN_HB to the authorized local P82, P83 and P87 projections. Supply the reviewed code commit and choose a fresh local output folder. The analysis checks all three file hashes before loading. The public branch never distributes those projections.

~~~sh
python -m university.longhorn.neuro_follow run --revision <40-character-code-commit> --folder output/local-texas/follow-checkpoints
python -m university.longhorn.neuro_follow collect --folder output/local-texas/follow-checkpoints --archive output/local-texas/follow.json
python -m university.longhorn.neuro_follow check --archive output/local-texas/follow.json
python -m university.longhorn.neuro_follow verify --archive output/local-texas/follow.json
~~~

The public check uses anonymous registration ordinals, repeated route classes and physical overlap pairs. It verifies the original paired statistics, individual protection, identity, credit and quota arithmetic, resource conflicts and budgets. The local verification rebuilds actual dated components, eligibility and shared resource claims from the projections, independent of the optimizer. [P95 events](../../policies/AUSTIN_EVENTS.md), [P97 delivery modes](../../policies/AUSTIN_UGS_DATES.md), [P98 changes](../../policies/AUSTIN_EXCEPTIONS.md) and [P99 biology finals](../../policies/AUSTIN_BIO_FLEX.md) are separate diagnostics. They do not alter frozen choices or release any capacity. Unknown teaching identities, incomplete final and activity schedules and unavailable seat rights remain unresolved.
