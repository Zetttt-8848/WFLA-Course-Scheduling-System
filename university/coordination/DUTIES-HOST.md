# Measurement context for the teaching upper bounds

The [registered sweep](duty-protocol.json) began at 13:33:47 UTC on
27 December 2026. All eight cases ran sequentially until 13:43:36 UTC with one worker on
a shared Windows host. Independent applications were active. A separate
process that began at 13:34:21 showed about 14 CPU seconds at 13:35:15.
At 13:38:18 two other processes, started at 13:37:23 and 13:38:09, had
approximately 54 and 8 CPU seconds respectively. Other processes were also visible at 13:42:06,
including one that began at 13:39:40 and had used about 44 CPU seconds.
Their effects on elapsed time and resource contention are unknown.
These are spot observations.
No timing was adjusted or replaced based on these readings.

The study rebuilds the entire previously observed event, validates the
original enrollment and reconstructs the archived response before starting
the teaching bound. The recovery deadline and the response credited under
that deadline are historical observations from the [online study](ONLINE.md).
The later proof has its own 120-second ceiling and cannot substitute for an
on-time student schedule. The 1,152 MiB peak refers to the observed subject
process. The reported host observations contain no account, device or
directory identifiers.

For 50,000 people the single and double incidents required 247.68 and
250.37 seconds respectively to reconstruct the old history and replay the
response. The teaching proofs then took 0.16 and 0.24 seconds. Subject
peaks were 628.73 and 628.62 MiB. Both plans recovered 150 people offline
and neither received on-time credit in the original indexed trials. The
separate [read-only audit study](READONLY.md) reports its own measurements
against the same deadline.
