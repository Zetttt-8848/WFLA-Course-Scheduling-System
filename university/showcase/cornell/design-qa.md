# Cornell interface review

**Reviewed 2026-12-30 UTC** using Chrome 159.0.8154.113 and Playwright 1.66.1. [Regenerate the browser report](browser.cjs) independently of pytest.

The [GitHub article](../../../showcase/cornell/) uses three browser captures from the offline HTML. A single study links the slot-merger counterexample, the seat calculation, the version history and a local audit. The two registration scopes remain selectable throughout. The earlier gallery stays intact.

## Direct visual review

The initial desktop review identified an ambiguous crossed-arrow symbol, a first-slot marker that could be mistaken for an ordinary bar and crowded tick labels near 21 and 31 slots on narrow screens. The updated view uses a single converging arrow, a line with a diamond and adaptive tick spacing. Exact values remain available through the slot menus and numerical readouts. The review covered the three final desktop captures at 1,280 CSS pixels, the joint mobile page at 390 pixels and an undergraduate mobile view at 320 pixels.

## Automated replay

| Area | Observed result |
| --- | --- |
| Responsive layout | Both scopes at 24 widths from 320 to 1,920 pixels. All 48 layouts passed the content and document overflow checks, including expanded tables. |
| Interactions | All 2,360 unordered mergers, 153 capacity settings at and around load changes, 16 repair budgets and 28 shortcut selections agreed with the underlying comparisons. |
| Accounting checks | The original figures passed. Four changed copies were rejected for a missing registration, an extra overlap, an overstated floor and a suppressed conflict. |
| Keyboard | At 320 and 1,280 pixels, the skip link, scope switch, native menus, bar chart arrows and endpoints, range control, disclosures and download control were reachable. Focus visibility was checked at each step. |
| Pointer and touch | Representative desktop and emulated 390-pixel touch actions exercised both scopes. Four exports were downloaded and parsed, including the null campus fields. |
| Isolation | The single file ran with browser networking disabled. No external requests, page exceptions or console errors were observed. |

Only representative images received direct visual review. A simulated touch viewport cannot establish behavior on physical devices. Safari, Firefox and screen readers were outside this run. Neither the interface tests nor the source replay establish actual university-wide scheduling feasibility.
