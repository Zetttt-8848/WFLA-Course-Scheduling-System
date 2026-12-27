# One-call validation indexes

This is an eight-incident synthetic development experiment. Every arrival time is paired with the full original cold replay. A match covers every field, including the complete student ledger, groups, violations, offerings, locations, affected identities, faculty, history and preferences. No timing measurement establishes performance at an actual campus.

The audit comparison also covers 408 exhaustive placement and enrollment combinations, 22 additional 400-person inputs and 4 integrity challenges. Reuse is confined to stable dictionary keys during one synchronous call. The original functions and source files remain unchanged.

## Delivery and recovery

A and B are the original full-rebuild and indexed observations. C changes only the handling of repeated key lookups in the initial full validation. Times in seconds start at event disclosure and include complete solution serialization. The additional cold replay is timed separately. Each row is one observation on a shared host.

| N | Blocks | A s | B s | C s | All fields equal | Original verified | Cold s | Affected | Restored offline | By 20 s | Exact ceiling | Local target |
| ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 800 | 1 | 1.890 | 0.304 | 0.277 | yes | yes | 1.315 | 150 | 150 | 150 | 150 | yes |
| 800 | 2 | 2.407 | 0.267 | 0.350 | yes | yes | 1.222 | 300 | 150 | 150 | 150 | no |
| 4000 | 1 | 10.781 | 1.790 | 1.439 | yes | yes | 6.997 | 150 | 150 | 150 | 150 | yes |
| 4000 | 2 | 11.055 | 1.026 | 1.398 | yes | yes | 7.061 | 300 | 150 | 150 | 150 | no |
| 10000 | 1 | 32.040 | 4.571 | 3.899 | yes | yes | 20.789 | 150 | 150 | 150 | 150 | yes |
| 10000 | 2 | 29.497 | 3.941 | 3.741 | yes | yes | 20.677 | 300 | 150 | 150 | 150 | no |
| 50000 | 1 | 332.454 | 46.086 | 16.846 | yes | yes | 272.199 | 150 | 150 | 150 | 150 | yes |
| 50000 | 2 | 564.419 | 40.272 | 15.015 | yes | yes | 232.948 | 300 | 150 | 150 | 150 | no |

The joint local target checks 95% overall and among affected students, zero hard violations, no loss of unaffected students, a 20% section-edit cap, the 20-second deadline, the 1,152 MiB peak process limit and original replay agreement. An invalid or late delivery receives no on-time credit. Every case keeps the original staff, authorized appointments, commitments and seats.

## Cost and integrity

Input and source guards are included in the online audit. A hit counts one redundant conversion of a dictionary into a membership set. The nominal avoided key count sums the sizes of these dictionaries. These are operation counts. They do not measure saved seconds.

| N | Blocks | Prepare s | Indexed audit s | Of which guards s | Full field match | Cold audit s | Indices | Hits | Nominal key reads | K | Intact lost | Edits | Peak MiB |
| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 1 | 0.534 | 0.223 | 0.044 | yes | 0.190 | 3 | 4031 | 180192 | 800 | 0 | 2 | 97.312 |
| 800 | 2 | 0.593 | 0.264 | 0.053 | yes | 0.175 | 3 | 4031 | 180192 | 650 | 0 | 4 | 97.559 |
| 4000 | 1 | 3.364 | 1.208 | 0.199 | yes | 1.229 | 5 | 22099 | 4740180 | 4000 | 0 | 2 | 134.062 |
| 4000 | 2 | 3.269 | 1.175 | 0.200 | yes | 1.242 | 5 | 22099 | 4740180 | 3850 | 0 | 4 | 133.723 |
| 10000 | 1 | 9.933 | 2.997 | 0.479 | yes | 3.122 | 5 | 55249 | 29619450 | 10000 | 0 | 2 | 198.699 |
| 10000 | 2 | 9.121 | 2.880 | 0.455 | yes | 3.187 | 5 | 55249 | 29619450 | 9850 | 0 | 4 | 199.875 |
| 50000 | 1 | 133.413 | 14.227 | 2.144 | yes | 57.778 | 5 | 276249 | 740397250 | 50000 | 0 | 2 | 641.695 |
| 50000 | 2 | 126.844 | 12.653 | 2.055 | yes | 40.656 | 5 | 276249 | 740397250 | 49850 | 0 | 4 | 642.215 |

[Protocol](single-pass-protocol.json) · [Records](readonly-results.json) · [Earlier controls](ONLINE.md) · [Reproduction](README.md)
