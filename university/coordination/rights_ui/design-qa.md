# Interface review for the enrollment comparison

**Scope** · This review covers presentation, interactions and rendering of the published synthetic study. Real university-wide scheduling remains unverified.

[Existing project gallery](../../../showcase/ithaca.html) · [Offline implementation](../../../showcase/rights/index.html) · [Browser test](browser.cjs)

## Layout and reading order

Both pages opened at their initial selections with no scrolling. The new page starts with Illinois and the Speech & Hearing Science alternative. The reference supplies typography, spacing, color and navigation. The question and chart change because this case asks who keeps a complete schedule.

| Viewport in CSS pixels | Reference pixels | Implementation pixels | Scale |
| --- | --- | --- | --- |
| 1280 × 990 | 1280 × 990 | 1280 × 990 | 1 |
| 390 × 844 | 390 × 844 | 390 × 844 | 1 |

Both page captures used the same browser with `deviceScaleFactor=1`. No scaling was needed. Comparing the full frames showed matching desktop gutters, a consistent project mark, two-column reading order and a single column on phones. The controls precede the chart on phones. The paired grids stay side by side to preserve the visual match.

The focused header comparisons used a 510 × 349 region at (48, 0) on desktop and a 390 × 230 region at (0, 0) on the phone. Both showed the same wordmark, two-line serif question, italic accent and small uppercase study label. Additional views at 1280 and 320 pixels checked line wrapping, table headings, the active group, add-only rules and changes in course counts. The synthetic warning stays visible while scrolling.

![Browser capture of matching totals and changing students](../../../showcase/rights/comparison.png)

## Findings and follow-up checks

| Review step | Finding and impact | Change and evidence |
| --- | --- | --- |
| Opening chart | P2 · The target could wrap awkwardly. A reader needed a way to interpret fill and shape without using color. | Gave the roster size and cutoff separate lines. Added a key in words, a dynamic accessible label and the four exact counts. The new desktop and phone captures show both numbers together. |
| Narrow controls | P2 · A native selector on the narrowest display could truncate a long choice. | Added the complete selection below the control under 360 pixels. Rechecked the 320-pixel layout and long labels with the major-and-year list open. |
| Academic outcomes | P2 · A stable total alone concealed fewer assigned courses. | Added the original request and required-unit denominators plus a comparison table. In the initial view, 316 of 384 fulfilled requests become 216 of 384. The browser check read all four academic outcomes for every menu choice. |
| Final review | No open P0, P1 or P2 issue in the tested states. | The [reproduction instructions](README.md) produce `desktop.png`, `phone.png`, `long-labels.png` and `qa.json` alongside the two article captures. |

![Browser capture of the student and instructor workload comparison](../../../showcase/rights/workload.png)

## Interaction checks

Chrome 159.0.8154.113 ran offline with Playwright 1.66.1. The script opened a standalone copy and observed zero HTTP requests, uncaught page errors or console errors. It checked 41 profiles, 294 plan entries, 1,108 menu choices, 2,829 group limits under three protections, 820 fixed-timetable objectives and 51,968 plotted mark centers. Each of 23 viewport widths from 320 to 1920 pixels was checked for overflow on Illinois, Texas and MIT.

The keyboard walk covered 52 forward and 51 reverse steps at 1280 pixels, then 49 forward and 48 reverse at 320 pixels. Each step checked DOM order, a visible outline and an unobstructed center. The test exercised the skip link, Space and Enter, tapping, school and year changes, protections, workload details, reset, and JSON downloads on desktop and an emulated phone. It did not cover physical phones, other browser engines or a screen reader.

final result: passed
