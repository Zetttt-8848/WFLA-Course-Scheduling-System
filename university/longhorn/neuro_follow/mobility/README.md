# Can moving existing schedules open a complete place?

**UT Austin development simulation.** This extension asks whether a particular choice to keep earlier timetables fixed caused the [previous shortfall](../residual/RESULTS.md). The [frozen protocol](protocol.json) introduces one new comparison on the same 216 conditions. Full-campus feasibility remains unknown.

All 12,960 repeated positions keep the same demand for six courses totaling 17 credits. Every previously complete position must remain complete. Each person retains all eight of their earlier workload ceilings. This includes 832 unaffected positions, 652 recovered positions and 1,400 first placements. The 2,764 earlier unresolved positions still count in demand. Their separate [recovery bound](../events/RESULTS.md) has already been reached. They cannot be relabeled as newly served. The other 7,312 requests are waiting for a first placement.

## What may change

Every earlier course choice may now move among the original admissible alternatives. Each person's number of long gaps, missed lunches, longest continuous stretch, minutes outside 09:00–17:00, building changes, days on campus, busiest day and adjacent long meetings must each stay the same or improve. New assignments satisfy the same 270-minute daily peak and zero close long pairs. The v1 first and v1b all comparisons remain matched on the previous 1,484 incumbents. No previously attained set of guarantees against both controls can be lost.

The same editions, travel assumptions, laboratory phases, first examinations, unresolved holds and event restrictions apply. The model grants zero new event admissions. Actual event stock is unknown. All instructor periods, room intervals and external commitments remain reserved. Each registration number and maximal overlapping interval has the same hypothetical net quota q. No new class, special permission or physical seat is created.

## Why only four panels need a new search

In 192 of the 216 cohort conditions, either the three shared C S 312 pools already reach their arithmetic limit or no first-service demand remains. Retain and recheck the earlier dated assignment there. In the other 24 conditions, the [independently enumerated registration alternatives](../residual/README.md) are available under both lab rotations with 10 or 15 extra minutes of transfer time in the syllabus edition. These cells contain two groups of q previously placed people with identical earlier commitments within each group. Every opportunity for more service in this study lies in a cohort where even 3q is below the 95% threshold. Additional placements would improve coverage without changing the conditional threshold count.

The solver counts protected returning placements, protected earlier first services and new placements separately. Each count selects a full admissible clock pattern. Each group must then obtain the matching number of concrete registrations for every component. All groups share each physical constraint. The checker expands the resulting choice counts to actual compatible registration and dated room assignments. Earlier positions remain identifiable across all proposals.

The primary objective maximizes additional first services. Among equal totals, the objective first retains as many exact returning assignments as possible, then as many unchanged earlier first services as possible and finally as many individual registration choices as possible. Multipliers q + 1 and 12q + 1 exceed the lower-order counts. These priorities guide the optimizer. No proof of minimum movement follows solely from the best solution found.

## Checking the upper bound

Assign nonnegative integer weights to registration and simultaneous room capacity claims. Every legal option has a cost equal to the sum of the weights it consumes. Compute the least cost of a complete assignment independently for each of the two protected groups and the new group. Write these three minima as a, b and c. The sum of all weights is T. Any way of assigning x additional people must satisfy **q(a + b) + cx ≤ qT**. Each of the q people in the original two groups must still receive service.

Start by pricing every claim unavoidable for at least one protected group. When that leaves room for improvement, one integer solve may supply a witness. If necessary, a linear relaxation can suggest different integer weights. The checker separately recomputes every minimum and tests the inequality on each possible headcount. A floating-point objective or missing search result cannot certify a shortfall. A positive gap remains unresolved.

## Reproduction

Run the small tests without local projections.

~~~sh
python -m pytest -q university/longhorn/neuro_follow/mobility
~~~

For a new local replication, use the same three authorized projections as the [initial follow-up](../README.md). Set `WFLA_AUSTIN_PRINT`, `WFLA_AUSTIN_NOTES` and `WFLA_AUSTIN_HB` and limit numerical libraries to one thread. Choose a fresh private checkpoint folder.

~~~sh
python -m university.longhorn.neuro_follow.mobility run --revision <full-code-commit> --folder output/local-texas/mobility-checkpoints
python -m university.longhorn.neuro_follow.mobility collect --folder output/local-texas/mobility-checkpoints --archive output/local-texas/mobility.json
python -m university.longhorn.neuro_follow.mobility check --archive output/local-texas/mobility.json
python -m university.longhorn.neuro_follow.mobility verify --archive output/local-texas/mobility.json
~~~

One worker, one attempt, seed 291293. Preparation and earlier source checks share 180 seconds per panel. Each cohort gets 60 seconds for allocation and audit including any integer solve of up to 32 seconds and an optional pricing relaxation of up to 12 seconds. Peak process memory is limited to 1,024 MiB. Keep failed and interrupted attempts. A separate replay validates concrete course dates, physical claims and all prior placements from the projections. Public checks work with anonymous class memberships, occupancy sets and individual workload values.
