# New-term scheduling across 41 calendar profiles

**Synthetic demand, facilities and staff.** Each row represents a small artificial case. The institution names identify the calendar inputs. Four example streams do not represent a university's curriculum or enrollment. This regression reuses 29 development and 12 previously observed transfer cases. There is no new holdout and no schoolwide acceptance score.

The planner receives the complete offer menu in a deterministic scrambled order. It receives no published suggestions, prior student assignments or preferred rooms or staff. Hard locks remain intact. Optional requests and alternatives can require the global joint solver. Its remaining budget includes all offers, including any deferred during proposal construction.

## Complete awards in each fixed cohort

K includes one count per person completing the entire request package. H is an optimistic individual upper bound before resource competition. Published, coverage and balanced 1∶1 are independently replayed controls. A blank means unavailable or unresolved.

| Calendar | Split | N | Published | Coverage | Balanced | New K | H | Hard errors | Status | Proposal | Route |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mit.edu | development | 64 | 32 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| princeton.edu | development | 64 | 32 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| harvard.edu | development | 64 | 32 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| yale.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| caltech.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| stanford.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| upenn.edu | development | 96 | 72 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| duke.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| jhu.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| northwestern.edu | transfer | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| uchicago.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| columbia.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| dartmouth.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| cmu.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| cornell.edu | transfer | 96 | 48 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| brown.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| rice.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| vanderbilt.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| wustl.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| berkeley.edu | transfer | 128 | 64 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| ucla.edu | transfer | 128 | 64 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| nd.edu | development | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| emory.edu | transfer | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| georgetown.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| umich.edu | development | 128 | 64 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| virginia.edu | development | 96 | 72 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| unc.edu | transfer | 96 | 96 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| usc.edu | transfer | 96 | 48 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| gatech.edu | development | 96 | 96 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| ucsd.edu | transfer | 128 | 96 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| bc.edu | development | 96 | 72 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| nyu.edu | development | 128 | 96 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| tufts.edu | transfer | 64 | 64 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |
| bu.edu | development | 96 | 96 | 96 | 96 | 96 | 96 | 0 | observed_only | VARIABLE_DEMAND | joint |
| utexas.edu | transfer | 128 | 96 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| ucdavis.edu | transfer | 128 | 96 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| uci.edu | transfer | 128 | 96 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| ufl.edu | development | 128 | 128 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| illinois.edu | development | 128 | 64 | 72 | 72 | 72 | 128 | 0 | below_threshold | VARIABLE_DEMAND | joint |
| wisc.edu | development | 128 | 128 | 128 | 128 | 128 | 128 | 0 | observed_only | VARIABLE_DEMAND | joint |
| wfu.edu | development | 64 | 48 | 64 | 64 | 64 | 64 | 0 | observed_only | VARIABLE_DEMAND | joint |

## Eligibility and group denominators

Required and served are request units. Primary and substitute count awarded choices. Each group uses the integer test 100K ≥ 95N. The smallest share retains a real group denominator. The group counts overlap across campuses, majors, disciplines, years and major-year cells. H below the target excludes the target for a group even without competition. Assumed slots and end dates belong to the synthetic calendar.

| Calendar | Assumed slots | Inferred end | Required | Served | Primary | Substitute | Worst K/N | Groups | Below | H below | H zero |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mit.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| princeton.edu | 0 | False | 128 | 128 | 192 | 0 | 32/32 | 23 | 0 | 0 | 0 |
| harvard.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| yale.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| caltech.edu | 8 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| stanford.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| upenn.edu | 8 | False | 192 | 192 | 268 | 20 | 48/48 | 23 | 0 | 0 | 0 |
| duke.edu | 0 | False | 128 | 128 | 192 | 0 | 32/32 | 23 | 0 | 0 | 0 |
| jhu.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| northwestern.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| uchicago.edu | 0 | True | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| columbia.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| dartmouth.edu | 2 | False | 128 | 128 | 192 | 0 | 32/32 | 23 | 0 | 0 | 0 |
| cmu.edu | 0 | False | 128 | 128 | 192 | 0 | 32/32 | 23 | 0 | 0 | 0 |
| cornell.edu | 0 | False | 192 | 192 | 244 | 44 | 48/48 | 23 | 0 | 0 | 0 |
| brown.edu | 0 | False | 128 | 128 | 192 | 0 | 32/32 | 23 | 0 | 0 | 0 |
| rice.edu | 7 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| vanderbilt.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| wustl.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| berkeley.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| ucla.edu | 0 | False | 256 | 256 | 324 | 60 | 64/64 | 23 | 0 | 0 | 0 |
| nd.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| emory.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| georgetown.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| umich.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| virginia.edu | 4 | False | 192 | 192 | 268 | 20 | 48/48 | 23 | 0 | 0 | 0 |
| unc.edu | 0 | False | 192 | 192 | 268 | 20 | 48/48 | 23 | 0 | 0 | 0 |
| usc.edu | 0 | False | 192 | 192 | 244 | 44 | 48/48 | 23 | 0 | 0 | 0 |
| gatech.edu | 0 | False | 192 | 192 | 288 | 0 | 48/48 | 23 | 0 | 0 | 0 |
| ucsd.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| bc.edu | 8 | False | 192 | 192 | 268 | 20 | 48/48 | 23 | 0 | 0 | 0 |
| nyu.edu | 8 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| tufts.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |
| bu.edu | 0 | False | 192 | 192 | 268 | 20 | 48/48 | 23 | 0 | 0 | 0 |
| utexas.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| ucdavis.edu | 0 | False | 256 | 256 | 384 | 0 | 64/64 | 23 | 0 | 0 | 0 |
| uci.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| ufl.edu | 0 | False | 256 | 256 | 356 | 28 | 64/64 | 23 | 0 | 0 | 0 |
| illinois.edu | 0 | False | 256 | 200 | 300 | 16 | 0/32 | 23 | 11 | 0 | 0 |
| wisc.edu | 0 | False | 256 | 256 | 384 | 0 | 64/64 | 23 | 0 | 0 | 0 |
| wfu.edu | 0 | False | 128 | 128 | 180 | 12 | 32/32 | 23 | 0 | 0 | 0 |

## Gains, losses and workload

Each comparison is a prepublication alternative. No comparison grants permission to cancel a released registration. Each pair shows complete gains and losses relative to that reference. Student and faculty changes compare distinct people against balanced 1∶1. P95 uses the entire original roster. A smaller peak after losing students cannot establish improved comfort.

| Calendar | Published +/− | Coverage +/− | Balanced +/− | Students changed | Faculty changed | Student P95 | Instructor P95 | Classes | Teachers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mit.edu | 32/0 | 0/0 | 0/0 | 8 | 2 | 930 | 840 | 11 | 10 |
| princeton.edu | 32/0 | 0/0 | 0/0 | 64 | 5 | 600 | 650 | 11 | 10 |
| harvard.edu | 32/0 | 0/0 | 0/0 | 20 | 4 | 675 | 600 | 11 | 9 |
| yale.edu | 0/0 | 0/0 | 0/0 | 64 | 10 | 610 | 760 | 11 | 9 |
| caltech.edu | 16/0 | 0/0 | 0/0 | 64 | 11 | 525 | 600 | 11 | 10 |
| stanford.edu | 16/0 | 0/0 | 0/0 | 64 | 12 | 560 | 640 | 11 | 9 |
| upenn.edu | 24/0 | 0/0 | 0/0 | 78 | 6 | 525 | 600 | 11 | 9 |
| duke.edu | 0/0 | 0/0 | 0/0 | 64 | 6 | 525 | 600 | 11 | 10 |
| jhu.edu | 16/0 | 0/0 | 0/0 | 64 | 12 | 525 | 600 | 11 | 9 |
| northwestern.edu | 16/0 | 0/0 | 0/0 | 64 | 8 | 560 | 640 | 11 | 9 |
| uchicago.edu | 16/0 | 0/0 | 0/0 | 64 | 4 | 560 | 640 | 11 | 9 |
| columbia.edu | 0/0 | 0/0 | 0/0 | 52 | 10 | 675 | 750 | 11 | 9 |
| dartmouth.edu | 0/0 | 0/0 | 0/0 | 0 | 0 | 845 | 440 | 11 | 9 |
| cmu.edu | 16/0 | 0/0 | 0/0 | 32 | 5 | 470 | 520 | 11 | 9 |
| cornell.edu | 48/0 | 0/0 | 0/0 | 72 | 7 | 450 | 500 | 11 | 8 |
| brown.edu | 16/0 | 0/0 | 0/0 | 16 | 2 | 560 | 500 | 11 | 10 |
| rice.edu | 16/0 | 0/0 | 0/0 | 64 | 11 | 525 | 600 | 11 | 10 |
| vanderbilt.edu | 0/0 | 0/0 | 0/0 | 52 | 10 | 525 | 600 | 11 | 9 |
| wustl.edu | 16/0 | 0/0 | 0/0 | 64 | 11 | 560 | 520 | 11 | 10 |
| berkeley.edu | 64/0 | 0/0 | 0/0 | 16 | 2 | 630 | 720 | 11 | 9 |
| ucla.edu | 64/0 | 0/0 | 0/0 | 128 | 6 | 815 | 600 | 11 | 10 |
| nd.edu | 0/0 | 0/0 | 0/0 | 64 | 6 | 525 | 600 | 11 | 9 |
| emory.edu | 0/0 | 0/0 | 0/0 | 64 | 11 | 525 | 600 | 11 | 10 |
| georgetown.edu | 16/0 | 0/0 | 0/0 | 64 | 11 | 525 | 600 | 11 | 10 |
| umich.edu | 64/0 | 0/0 | 0/0 | 0 | 0 | 810 | 720 | 11 | 10 |
| virginia.edu | 24/0 | 0/0 | 0/0 | 78 | 6 | 525 | 600 | 11 | 9 |
| unc.edu | 0/0 | 0/0 | 0/0 | 72 | 9 | 525 | 600 | 11 | 9 |
| usc.edu | 48/0 | 0/0 | 0/0 | 96 | 9 | 770 | 760 | 11 | 9 |
| gatech.edu | 0/0 | 0/0 | 0/0 | 48 | 5 | 525 | 600 | 11 | 9 |
| ucsd.edu | 32/0 | 0/0 | 0/0 | 128 | 12 | 560 | 640 | 11 | 9 |
| bc.edu | 24/0 | 0/0 | 0/0 | 78 | 6 | 525 | 600 | 11 | 9 |
| nyu.edu | 32/0 | 0/0 | 0/0 | 128 | 11 | 525 | 600 | 11 | 10 |
| tufts.edu | 0/0 | 0/0 | 0/0 | 64 | 10 | 675 | 600 | 11 | 10 |
| bu.edu | 0/0 | 0/0 | 0/0 | 80 | 6 | 645 | 720 | 11 | 10 |
| utexas.edu | 32/0 | 0/0 | 0/0 | 108 | 6 | 525 | 600 | 11 | 9 |
| ucdavis.edu | 32/0 | 0/0 | 0/0 | 128 | 6 | 560 | 640 | 11 | 9 |
| uci.edu | 32/0 | 0/0 | 0/0 | 128 | 12 | 560 | 640 | 11 | 9 |
| ufl.edu | 0/0 | 0/0 | 0/0 | 128 | 9 | 450 | 500 | 11 | 8 |
| illinois.edu | 40/32 | 38/38 | 6/6 | 96 | 6 | 860 | 620 | 10 | 8 |
| wisc.edu | 0/0 | 0/0 | 0/0 | 128 | 5 | 450 | 500 | 11 | 10 |
| wfu.edu | 16/0 | 0/0 | 0/0 | 52 | 8 | 525 | 600 | 11 | 9 |

## Shared host and timing

One worker per child process. Durations are in seconds and peak process memory in MiB. Candidate time measures solution delivery to the solver, with a 20-second development or 30-second transfer limit. Full solve, blinded audit, original audit with individual paths, six control replays, comparisons and full elapsed time are separate. The limit is 768 MiB. The host record covers the measured process. Other applications may share the machine.

| Calendar | Prep | Candidate | Solve | Blind audit | Original and H | Controls | Elapsed | Peak MiB | Failure |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mit.edu | 0.064 | 0.433 | 0.438 | 0.010 | 0.070 | 0.438 | 1.042 | 111.105 | – |
| princeton.edu | 0.062 | 0.572 | 0.579 | 0.010 | 0.040 | 0.233 | 0.945 | 107.660 | – |
| harvard.edu | 0.060 | 0.767 | 0.774 | 0.011 | 0.078 | 0.453 | 1.397 | 112.035 | – |
| yale.edu | 0.067 | 0.756 | 0.762 | 0.011 | 0.076 | 0.494 | 1.432 | 111.789 | – |
| caltech.edu | 0.064 | 0.733 | 0.739 | 0.011 | 0.069 | 0.370 | 1.276 | 109.684 | – |
| stanford.edu | 0.063 | 0.622 | 0.627 | 0.011 | 0.058 | 0.348 | 1.130 | 110.246 | – |
| upenn.edu | 0.063 | 0.703 | 0.709 | 0.014 | 0.100 | 0.565 | 1.472 | 113.883 | – |
| duke.edu | 0.059 | 0.564 | 0.570 | 0.011 | 0.074 | 0.467 | 1.204 | 112.297 | – |
| jhu.edu | 0.063 | 0.639 | 0.644 | 0.011 | 0.077 | 0.468 | 1.284 | 112.402 | – |
| northwestern.edu | 0.067 | 0.680 | 0.686 | 0.010 | 0.058 | 0.346 | 1.188 | 110.594 | – |
| uchicago.edu | 0.056 | 0.748 | 0.754 | 0.010 | 0.056 | 0.322 | 1.219 | 109.934 | – |
| columbia.edu | 0.061 | 0.666 | 0.672 | 0.011 | 0.062 | 0.369 | 1.196 | 110.941 | – |
| dartmouth.edu | 0.056 | 0.503 | 0.508 | 0.010 | 0.061 | 0.339 | 0.996 | 110.125 | – |
| cmu.edu | 0.064 | 0.577 | 0.583 | 0.010 | 0.072 | 0.459 | 1.211 | 112.707 | – |
| cornell.edu | 0.116 | 1.197 | 1.206 | 0.022 | 0.163 | 0.906 | 2.447 | 113.117 | – |
| brown.edu | 0.086 | 1.020 | 1.038 | 0.020 | 0.126 | 0.712 | 2.012 | 111.746 | – |
| rice.edu | 0.094 | 0.967 | 0.974 | 0.015 | 0.114 | 0.743 | 1.973 | 112.539 | – |
| vanderbilt.edu | 0.095 | 0.970 | 0.980 | 0.017 | 0.111 | 0.726 | 1.964 | 111.953 | – |
| wustl.edu | 0.085 | 1.015 | 1.026 | 0.017 | 0.122 | 0.746 | 2.029 | 111.574 | – |
| berkeley.edu | 0.104 | 0.762 | 0.773 | 0.023 | 0.140 | 0.766 | 1.840 | 112.547 | – |
| ucla.edu | 0.133 | 1.204 | 1.214 | 0.026 | 0.128 | 0.682 | 2.212 | 111.793 | – |
| nd.edu | 0.083 | 1.189 | 1.197 | 0.015 | 0.116 | 0.680 | 2.123 | 111.387 | – |
| emory.edu | 0.088 | 1.013 | 1.024 | 0.016 | 0.112 | 0.813 | 2.086 | 112.828 | – |
| georgetown.edu | 0.106 | 1.028 | 1.042 | 0.018 | 0.131 | 0.852 | 2.180 | 110.641 | – |
| umich.edu | 0.105 | 0.643 | 0.653 | 0.029 | 0.119 | 0.647 | 1.589 | 111.070 | – |
| virginia.edu | 0.101 | 1.107 | 1.120 | 0.023 | 0.179 | 0.913 | 2.369 | 115.402 | – |
| unc.edu | 0.102 | 1.033 | 1.043 | 0.023 | 0.183 | 0.961 | 2.350 | 114.164 | – |
| usc.edu | 0.110 | 1.174 | 1.183 | 0.021 | 0.162 | 0.872 | 2.387 | 113.383 | – |
| gatech.edu | 0.104 | 0.857 | 0.868 | 0.021 | 0.173 | 1.061 | 2.271 | 114.363 | – |
| ucsd.edu | 0.099 | 1.123 | 1.133 | 0.022 | 0.145 | 0.838 | 2.267 | 113.176 | – |
| bc.edu | 0.097 | 1.082 | 1.095 | 0.029 | 0.188 | 0.930 | 2.375 | 113.957 | – |
| nyu.edu | 0.116 | 1.489 | 1.498 | 0.026 | 0.195 | 1.092 | 2.967 | 116.785 | – |
| tufts.edu | 0.100 | 0.912 | 0.919 | 0.018 | 0.104 | 0.627 | 1.803 | 110.895 | – |
| bu.edu | 0.082 | 1.167 | 1.179 | 0.024 | 0.176 | 0.944 | 2.436 | 113.832 | – |
| utexas.edu | 0.113 | 1.314 | 1.326 | 0.040 | 0.252 | 1.212 | 2.977 | 115.508 | – |
| ucdavis.edu | 0.119 | 0.939 | 0.949 | 0.022 | 0.161 | 0.871 | 2.160 | 112.430 | – |
| uci.edu | 0.109 | 1.133 | 1.144 | 0.021 | 0.139 | 0.817 | 2.259 | 113.402 | – |
| ufl.edu | 0.110 | 0.967 | 0.974 | 0.026 | 0.188 | 0.989 | 2.321 | 114.758 | – |
| illinois.edu | 0.085 | 1.080 | 1.087 | 0.023 | 0.182 | 1.013 | 2.429 | 114.828 | – |
| wisc.edu | 0.109 | 0.923 | 0.931 | 0.027 | 0.192 | 0.989 | 2.278 | 114.672 | – |
| wfu.edu | 0.097 | 1.108 | 1.116 | 0.019 | 0.122 | 0.706 | 2.093 | 111.691 | – |

## Reproduction and audit

The detailed record contains each group's numerator, denominator, reasons, individual bounds, all six controls, physical changes, unknown values, paired workload changes and full-population distributions. All original names in the synthetic certificates are anonymous generated codes. The verification command reconstructs all historical and new timetables without optimizing. Use run and export in a separate directory for a new replication. Solver timings may vary.

~~~sh
python -m pytest university/coordination/test_calendar_routing.py
python -m university.coordination.calendar_routing_study verify
python -m university.coordination.calendar_routing_study show --school mit.edu
python -m university.coordination.calendar_routing_study run --out output/calendar-repeat
python -m university.coordination.calendar_routing_study export --out output/calendar-repeat --archive output/calendar-repeat/results.json --table output/calendar-repeat/summary.md
python -m university.coordination.calendar_routing_study verify --archive output/calendar-repeat/results.json --table output/calendar-repeat/summary.md
~~~

See the [registration](calendar-routing-protocol.json), [scope](PORTABILITY.md) and [separate local source review](LOCAL-REVIEW.md).
