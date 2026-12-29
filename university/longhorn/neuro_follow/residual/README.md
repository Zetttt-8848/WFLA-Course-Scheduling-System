# Are there more places after protected repair?

This [prospective development study](protocol.json) follows the [earlier event and exam review](../events/RESULTS.md). It tests an unexplained difference of 140 repeated student positions in one UT Austin fall 2026 advising simulation. **The school has supplied no verified enrollment requests or net availability.** Every number in this folder refers to conditional scenarios.

The earlier study preserved 832 unaffected and 652 recovered assignments. It then gave 1,400 previously unserved requests their first complete placement. A count of remaining shared computer science seats and unserved requests allowed up to 1,540 such placements. That count did not consider every laboratory, registration number and room intersection.

## Frozen population

Retain the same 12,960 applicant positions across all 216 earlier cohorts. Each must take the original six requested course choices totaling 17 credits. Keep the same four evidence editions, two laboratory rotations, three transfer requirements, three cohort sizes and three uniform hypothetical quotas. All 2,764 earlier unresolved requests remain visible. None can be counted as a new first service. The 8,712 originally unserved positions include the 1,400 first placements. Every arm must retain those 1,400 specific people.

Both arms preserve the exact courses of all 1,484 returning incumbents. Their comparisons against v1 first and v1b all therefore remain paired. The new comparison is against the previous v1c residual outcome for every returning assignment. An originally blank timetable supplies no previous workload.

* **Locked** keeps all 2,884 earlier complete schedules unchanged.
* **Protected** also retains all 2,884 completions. It allows only the 1,400 earlier first-service people to move. Each must keep or improve their own eight workload measures from v1c. These cover long gaps, missed lunches, longest continuous stretch, minutes outside 09:00–17:00, building changes, days on campus, busiest-day minutes and adjacent long meetings.

Any new placement must have a 270-minute peak and zero close long pairs. Earlier P92, P95, P97, P98 and P99 checks still apply. P95 is the [lecture-series evidence number](../../../policies/AUSTIN_EVENTS.md). The conservative model grants no new event admissions. Their actual availability stays unknown. Every number and simultaneous room interval still has at most q modeled seats after external uses. Staff and third-party reservations stay fixed.

## Measurement and upper bounds

Let K₀ be the previous number placed, W the number still waiting from the original v1b unserved group and N the complete demand. Each person occupies one of three shared C S 312 pools. Additional placements cannot exceed **min(W, min(N, 3q) − K₀)**. The bound is zero in 192 cohorts. Their complete schedules and workload claims still receive the same source and public checks. The remaining 24 cases are from the syllabus edition with either 10 or 15 extra transfer minutes.

In each open case two groups of q have already been placed. One group stays fixed in both arms. The other stays fixed only in the locked arm. The extra count can be at most q. A frozen group exhausts its registration and overlapping physical claims, including aliases. Remove those alternatives from the available set. If a six-slot combination remains under locked placements, up to q new people can use that same combination subject to demand. If no combination remains, additional service is impossible in this arm.

The protected arm tests every complete time pattern and preserves all its concrete registration variants. For each pattern, the model counts old and new applicants separately. For each class of equivalent registrations, the total seat flow through its physical numbers must equal the number of applicants choosing that class. Every number and each maximal simultaneous occupancy set has capacity q. The model can split the flexible group across numbers. It cannot assign another person's service to a formerly unserved request. The objective maximizes additional completions first, then unchanged prior assignments.

Within any selected pattern the six clocks are mutually compatible. Each concrete registration in a given class has the same course slot, dated meetings, buildings, final requirement and principal pool. Distributing the allocated numbers within each class therefore keeps the full pattern legal. The verifier still expands every assignment, checks all room and number seats and recomputes individual workloads.

### Why integer prices can certify a shortfall

Give each number or simultaneous room group an arbitrary nonnegative integer weight. A registration consumes the sum of weights of the claims it occupies. A protected old timetable has a minimum cost a. A complete new one has a minimum cost b. Both minima range over every legal full pattern after removing fixed claims. Different slots take their cheapest available variants within each pattern.

If d flexible old positions must be served, and the weights sum to T, any proposed x additional people satisfy **d a + x b ≤ q T**. With positive b this yields an integer upper bound. The computation first prices unavoidable resources, then, if needed, uses a continuous relaxation to suggest other weights. Independent exact integer checks validate the inequality for every pattern. A numerical objective value alone is insufficient. Witnesses that leave a gap are published as lower bounds with the remaining uncertainty.

## Reproduction and verification

The [public checker](audit.py) recomputes each count, upper bound, change, ordinal placement and time limit. The extra source replay re-forms all concrete alternatives from raw calendar dates, rebuilds independent room conflicts and verifies every representative. The number and histogram of distinct valid patterns must agree with the earlier independently enumerated v1c set. An equal count is useful only after checking distinctness, validity and membership.

Use one worker with seed 291292 and one attempt per panel. Panel preparation has 180 seconds. Both arms and their placement checks share 60 seconds per cohort. The integer solve has at most 32 seconds and optional relaxation at most 12 seconds inside that budget. Host process peak memory is capped at 1,024 MiB. Interrupted attempts stay visible. An incomplete archive cannot be collected. A separate replay reads the original projections and verifies the stored claims without rerunning optimization.

~~~sh
python -m pytest -q university/longhorn/neuro_follow/residual
~~~

For an independent local replication use the same authorized P82, P83 and P87 projections as [v1b](../README.md). Set `WFLA_AUSTIN_PRINT`, `WFLA_AUSTIN_NOTES` and `WFLA_AUSTIN_HB`, set numerical worker counts to one, and choose a fresh local output directory. Raw data and personal files stay out of the publication.

~~~sh
python -m university.longhorn.neuro_follow.residual run --revision <full-code-commit> --folder output/local-texas/residual-checkpoints
python -m university.longhorn.neuro_follow.residual collect --folder output/local-texas/residual-checkpoints --archive output/local-texas/residual.json
python -m university.longhorn.neuro_follow.residual check --archive output/local-texas/residual.json
python -m university.longhorn.neuro_follow.residual verify --archive output/local-texas/residual.json
~~~
