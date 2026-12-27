# A clock that starts when the emergency is disclosed

Eight synthetic incidents. Each algorithm gets one attempt. A/B observations reuse the same school size, roster, dated commitments and withdrawals. The local delivery target is 20 seconds. These are development measurements on a shared host. Other background processes and variable machine load can affect timings. The table cannot establish a general speedup. No real university is evaluated.

**A** reconstructs the whole incident from scratch. **B** prepares indexes without seeing an incident and repairs the affected appointments against the intact roster. Both must produce a complete timetable, an identity-level impact report and an independent full check. Only then does the delivery clock stop. The additional cold replay begins afterward.

## Service and exact resource ceilings

One block loses one room and its instructor, affecting two sections. Two blocks lose two rooms and two instructors. They have to share one authorized standby pair. The upper bound enumerates the remaining room and faculty combinations while relaxing selected additional constraints. A verified solution attaining that upper bound proves the count is sharp for frozen courses, meetings and the specified commitments.

| N | Blocks | Mode | Full rosters K | Affected | Ceiling | Restored offline | By 20 s | Intact lost | Section edits / limit | Instructors changed | Violations | Seconds | Local target |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 800 | 1 | A | 800 | 150 | 150 | 150 | 150 | 0 | 2 / 12 | 2 | 0 | 1.890 | yes |
| 800 | 1 | B | 800 | 150 | 150 | 150 | 150 | 0 | 2 / 12 | 2 | 0 | 0.304 | yes |
| 800 | 2 | B | 650 | 300 | 150 | 150 | 150 | 0 | 4 / 12 | 3 | 0 | 0.267 | no |
| 800 | 2 | A | 650 | 300 | 150 | 150 | 150 | 0 | 4 / 12 | 3 | 0 | 2.407 | no |
| 4000 | 1 | A | 4000 | 150 | 150 | 150 | 150 | 0 | 2 / 64 | 2 | 0 | 10.781 | yes |
| 4000 | 1 | B | 4000 | 150 | 150 | 150 | 150 | 0 | 2 / 64 | 2 | 0 | 1.790 | yes |
| 4000 | 2 | B | 3850 | 300 | 150 | 150 | 150 | 0 | 4 / 64 | 3 | 0 | 1.026 | no |
| 4000 | 2 | A | 3850 | 300 | 150 | 150 | 150 | 0 | 4 / 64 | 3 | 0 | 11.055 | no |
| 10000 | 1 | A | 10000 | 150 | 150 | 150 | 0 | 0 | 2 / 160 | 2 | 0 | 32.040 | no |
| 10000 | 1 | B | 10000 | 150 | 150 | 150 | 150 | 0 | 2 / 160 | 2 | 0 | 4.571 | yes |
| 10000 | 2 | B | 9850 | 300 | 150 | 150 | 150 | 0 | 4 / 160 | 3 | 0 | 3.941 | no |
| 10000 | 2 | A | 9850 | 300 | 150 | 150 | 0 | 0 | 4 / 160 | 3 | 0 | 29.497 | no |
| 50000 | 1 | A | 50000 | 150 | 150 | 150 | 0 | 0 | 2 / 800 | 2 | 0 | 332.454 | no |
| 50000 | 1 | B | 50000 | 150 | 150 | 150 | 0 | 0 | 2 / 800 | 2 | 0 | 46.086 | no |
| 50000 | 2 | B | 49850 | 300 | 150 | 150 | 0 | 0 | 4 / 800 | 3 | 0 | 40.272 | no |
| 50000 | 2 | A | 49850 | 300 | 150 | 150 | 0 | 0 | 4 / 800 | 3 | 0 | 564.419 | no |

The joint local target requires at least 95% overall and among affected students, zero hard errors, no loss of intact registrations, edits to at most 20% of sections, delivery by the deadline and peak process memory within 1,152 MiB. A late full roster contributes zero on-time recoveries. A dash indicates missing evidence.

## Delivery breakdown

All times are seconds, rounded for display. Preparation excludes input generation. The independent audit is included in the solve-and-check interval. Effects and serialization complete the delivery interval. Preparation, generation and the last three cold-replay columns are separate. The full cold replay additionally recomputes the report, optimistic ceiling and identity digests.

| N | Blocks | Mode | Generation | Prepare | Detect | Solve and check | Of which audit | Effects | Serialize | Delivery | Peak MiB | Cold impact | Cold audit | Cold total |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 800 | 1 | A | 0.023 | 0.168 | 0.970 | 1.882 | 0.230 | 0.003 | 0.005 | 1.890 | 99.660 | 0.986 | 0.189 | 1.201 |
| 800 | 1 | B | 0.028 | 0.708 | 0.000 | 0.296 | 0.229 | 0.002 | 0.006 | 0.304 | 96.832 | 1.312 | 0.219 | 1.563 |
| 800 | 2 | B | 0.025 | 0.577 | 0.000 | 0.261 | 0.188 | 0.002 | 0.004 | 0.267 | 97.020 | 0.986 | 0.176 | 1.190 |
| 800 | 2 | A | 0.023 | 0.168 | 0.949 | 2.401 | 0.216 | 0.003 | 0.004 | 2.407 | 100.680 | 1.004 | 0.172 | 1.203 |
| 4000 | 1 | A | 0.140 | 0.951 | 6.011 | 10.741 | 1.319 | 0.014 | 0.026 | 10.781 | 140.895 | 5.405 | 1.229 | 6.758 |
| 4000 | 1 | B | 0.145 | 3.730 | 0.001 | 1.740 | 1.513 | 0.011 | 0.039 | 1.790 | 134.379 | 5.739 | 0.931 | 6.783 |
| 4000 | 2 | B | 0.104 | 2.661 | 0.000 | 0.995 | 0.850 | 0.007 | 0.023 | 1.026 | 134.148 | 5.793 | 1.354 | 7.261 |
| 4000 | 2 | A | 0.138 | 0.933 | 5.646 | 11.012 | 1.381 | 0.016 | 0.027 | 11.055 | 143.234 | 5.466 | 1.267 | 6.872 |
| 10000 | 1 | A | 0.590 | 3.303 | 20.400 | 31.909 | 4.603 | 0.047 | 0.084 | 32.040 | 215.164 | 14.207 | 2.557 | 17.053 |
| 10000 | 1 | B | 0.519 | 9.640 | 0.001 | 4.455 | 3.613 | 0.037 | 0.080 | 4.571 | 198.664 | 15.623 | 3.915 | 19.995 |
| 10000 | 2 | B | 0.456 | 9.243 | 0.001 | 3.844 | 3.016 | 0.032 | 0.065 | 3.941 | 198.684 | 16.155 | 3.014 | 19.497 |
| 10000 | 2 | A | 0.506 | 2.651 | 16.294 | 29.392 | 3.758 | 0.044 | 0.062 | 29.497 | 214.785 | 16.173 | 3.003 | 19.492 |
| 50000 | 1 | A | 2.267 | 30.843 | 192.648 | 331.963 | 45.291 | 0.185 | 0.306 | 332.454 | 691.539 | 216.701 | 48.361 | 266.684 |
| 50000 | 1 | B | 2.865 | 125.436 | 0.003 | 45.629 | 43.239 | 0.152 | 0.305 | 46.086 | 625.289 | 211.771 | 42.032 | 255.243 |
| 50000 | 2 | B | 3.390 | 131.174 | 0.005 | 39.790 | 37.721 | 0.179 | 0.303 | 40.272 | 630.676 | 193.875 | 39.178 | 234.930 |
| 50000 | 2 | A | 4.448 | 38.450 | 353.141 | 563.763 | 59.919 | 0.288 | 0.369 | 564.419 | 688.098 | 326.879 | 66.500 | 396.175 |

The full records retain event construction times, operating environment, solver traces, every changed appointment, complete victim lists, identity hashes and the exact reconstruction instructions for each serialized roster.

[Protocol](online-protocol.json) · [Records](online-results.json) · [Reproduction](REPLAY.md)
