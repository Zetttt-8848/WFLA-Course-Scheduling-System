# Why the same registration totals can put a school on either side of 95%

**A constructed example with no connection to a real university.** All quantities below are invented. The [test](test_irvine.py) rebuilds both request files, verifies the assignments against the frozen inputs, and compares exact enumeration with the joint CP-SAT solver. No result counts towards real acceptance.

## Identical observations in both cases

There are 20 people, numbered 0 to 19, all with positive demand. Each course earns three credits and consists of one lecture. A single instructor is qualified for all three. Classes use the same room on different days, with every appointment fixed. All eligible applicants can attend their requested classes. Each person requires the credits for exactly their own bundle. The two instances differ in one request owner and the corresponding individual credit targets.

| Course | Capacity | Requests | Enrolled | Occupants |
| --- | ---: | ---: | ---: | --- |
| A | 20 | 20 | 20 | Everyone |
| B | 1 | 2 | 1 | Person 18 |
| C | 1 | 2 | 1 | Person 19 |

Both cases have 24 requested course units, 22 awarded and two still unfilled. The roster, frozen input for each run, assignments, teaching load limit, rooms, seats, dates, eligibility and individual credit requirements are checked throughout each case. The two frozen input hashes differ. No request is discarded or changed during a solve.

## The unobserved overlap

| Case | B applicants | C applicants | People missing something in the displayed solution | Best attainable complete count | Arithmetic only |
| --- | --- | --- | --- | ---: | ---: |
| Shared applicant | 0 and 18 | 0 and 19 | 0 | 19 of 20 | 95% |
| Different applicants | 0 and 18 | 1 and 19 | 0 and 1 | 18 of 20 | 90% |

At least one B applicant must miss B in either case. In the first case the displayed allocation reaches 19 completions by leaving both unmet requests with person 0. In the second case the two sets of applicants are disjoint. Someone must miss B and someone else must miss C. At most 18 can finish, and the displayed allocation attains 18.

Each allocation of B and C can give every person A without creating a conflict or exceeding a credit limit. It suffices to check all three options for each scarce seat, including leaving it unused. The [independent campus audit](../../campus/audit.py) checks all nine combinations per case. The maximum agrees with the intersection argument and a separate [joint optimization](../../campus/solver.py). The original classroom and instructor limits remain fixed. Partial awards do not count as complete.

The example assumes more data than most public reports provide, including a known demand denominator, exact class request counts, distinct applicants within each class and complete enrollment lists. A system still needs the original links between people and unserved requests to assess the threshold.

~~~sh
python -m university.provenance.request_supply.counterexample --solve
python -m pytest -q university/provenance/request_supply/test_irvine.py
~~~

The two ledger rows use a fictional school identifier and the synthetic evidence label. The arithmetic comparison is reported separately, with formal acceptance left unset.
