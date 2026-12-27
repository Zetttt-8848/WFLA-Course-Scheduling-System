# Runtime context for the four fresh timetables

These observations used one scheduling worker on a shared machine on 27 December 2026.
The complete run began at 12:21 UTC. The four immutable records had been written by
12:22:54 UTC. The last reconstruction check continued after the measurement interval.
See the [original timing controls](fresh-protocol.json) and [observations](fresh-results.json).

Other tasks could contend for CPU and memory. A separate collector was configured for
approximately one request every two seconds. At 12:23:02 UTC two other Python processes
started around 12:21:12 and 12:21:51 were observed with about 108 and 15 cumulative CPU
seconds respectively. Their work and any effect on the benchmark were not measured.
No result was discarded, adjusted or rerun to improve its time. The elapsed values are
individual observations and do not support a claim about speedup on dedicated hardware.

The fresh runs start without student awards. They use the existing offered timetable
as a candidate for the full-demand proof. Their affected populations are constructed,
and the experiment cannot establish formal acceptance by any university.
