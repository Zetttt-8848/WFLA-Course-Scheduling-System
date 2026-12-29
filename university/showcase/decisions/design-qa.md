# Interface review · Three scheduling decisions

**Review date** 2026-12-29 UTC. The [published article](../../../showcase/decisions/) uses three direct captures from the offline HTML. The [local replay](browser.cjs) regenerates them. The release review used Chrome 159.0.8154.113 and Playwright 1.66.1.

## Visual review

The default view puts a concrete decision next to its consequences. All three cases share the scheduling lab’s paper background, serif titles and teal charts. The Berkeley diagram shows elapsed time against the transfer assumption. Austin’s marks show which group each complete schedule comes from. Irvine keeps the archive comparison apart from February’s reservation experiment.

The first desktop review caught a cropped screen capture in the Irvine article and an isolated final legend entry in the Austin chart. The capture now scrolls to the seminar experiment before clipping. The legend fits across the reference desktop and wraps in two columns on narrow screens. A second review checked the three final 1,280-pixel article captures. The full Berkeley ledger was also inspected at desktop width. Mobile review included the Berkeley and Austin flows at 320 pixels and Irvine at 390 pixels.

## Local results

| Check | Result |
| --- | --- |
| Layout | Three cases at 24 widths from 320 to 1,920 CSS pixels. All 72 initial views passed the page-width and content-overflow checks. |
| Keyboard | At 320 and 1,280 pixels, each run visited 36 Berkeley, 16 Austin and 11 Irvine tab stops with visible focus. Radio arrows, the range endpoints, the skip link and case navigation responded. |
| Pointer and touch | Desktop clicks and an emulated 390-pixel touch browser completed representative choices, resets, case transitions and six comparison downloads. |
| Berkeley | All 1,026 proposals were selected through clock or room controls. The expected ledger row, elapsed time, first finding, headline result and missing outcome treatment matched. |
| Austin | All 864 stage selections and 440 ticket sensitivities matched the embedded comparisons. Recovered workload sums and counts matched the visible table. |
| Irvine | Both methods on all four dates matched. The 55 possible slider values preserved all 180 open-section places and produced the interval 36–90. |
| Offline behavior | A separate copy of the HTML worked with networking disabled. No external requests, page exceptions or console errors were observed. |

These checks concern the browser and the recorded comparisons. Only representative screenshots received direct visual review. The touch run used emulation. Safari, Firefox, hardware touch devices and screen readers were outside this run. The tests cannot certify real-world course availability, campus approval or a university-wide feasibility rate.
