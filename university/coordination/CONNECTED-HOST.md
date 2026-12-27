# Resource component measurement context

The four registered cases ran sequentially on 27 December 2026 from
13:55:48 to 13:57:57 UTC. Each subject used one solver worker on a shared
Windows machine. Other applications and background processes could also use the host.
A spot check at 13:56:33 saw only the four most recent Python processes
associated with the serial launchers and active worker. This observation
does not establish exclusive use. The effect on wall-clock time is unknown.
No trial was removed, repeated for a better result, or adjusted for
contention.

The [recorded proposal](connected-offerings-protocol.json) shares one
20-second physical-search budget across all blocks, one 90-second
proposal budget, and one 120-second solve budget. These phases overlap
by design. The final enrollment and the checker both cover the full
roster. The administrative setup, independent review of the blinded
offer set and second review on the original source are all reported
separately. The published results keep the earlier [blind
method](NEW-OFFERINGS.md) and its unavailable 50,000-person result.

No observation estimates a real institution's scheduling success or
establishes a latency guarantee on another host.

For 50,000 people, the full solve took 34.288 seconds. The first global
audit took 29.861 seconds, with 65.198 seconds elapsed from the start of
manifest construction through that review. Setup before the manifest took
6.199 seconds. The same independent campus checker was applied again on
the original source, outside the search, in 26.781 seconds. The two
reviews used the same checker implementation with separate input
documents. All audited fields matched, including original student IDs,
dated events and resource assignments. The observed process peak was
385.004 MiB.

The subsequent prospective-workload exercise used a separate process
from 13:58:10 to 13:58:23 UTC. It supplied no resource or appointment
to the preceding search.
