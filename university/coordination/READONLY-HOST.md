# Runtime conditions for read-only validation

The eight registered trials began at 12:29:24 UTC on 27 December 2026. They used one
solver worker at a time on a shared Windows machine. The timing window covers disclosure
through the complete serialized repair and change report. Event-independent work and the
unmodified original replay appear in separate columns in the [results](READONLY.md).
The original replay is required before a deadline observation can receive credit.

Other processes were active. During the first 50,000-person run, a separate Python
process started around 12:31:17 UTC showed about 59 cumulative CPU seconds at 12:32:23.
Another started around 12:32:40 and showed about 70 cumulative CPU seconds by 12:33:53.
Other Python processes continued during later checking. The tasks and degree of
contention were not established. No individual result was replaced or adjusted.

For the second 50,000-person case, a separate process beginning around 12:39:00 UTC
showed about 14 cumulative CPU seconds by 12:39:15. Another beginning around 12:44:00
showed approximately 41 CPU seconds at 12:44:43. These observations cover preparation
and cold replay as well as the delivery interval. They do not measure overlap with
any individual instruction or establish a cause for a timing difference.

Treat each number as one observation, without a repeated timing distribution or
guaranteed service time on other equipment. Historical runs are retained unchanged
in [the two earlier controls](ONLINE.md). The eight synthetic cases cannot establish
an institutional service rate or a real school's ability to meet a deadline.
