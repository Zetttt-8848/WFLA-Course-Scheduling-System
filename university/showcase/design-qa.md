# Interface review for the program directory

[Open the overview](../../showcase/) · [Read the institutional table](../../showcase/schools.md) · [Run the checks](README.md)

The comparison uses the existing [Berkeley overview](../../showcase/index.html) before and after the directory update. The browser captures are local test outputs. The previous version used `output/dec27/showcase/v15final/`. The updated version used `output/dec29/showcase/runB/`. The [browser script](browser.cjs) writes the same filenames in a new output folder.

| State | Browser capture | CSS viewport | Reference pixels | Updated pixels |
| --- | --- | --- | --- | --- |
| Berkeley opening week | `desktop.png` | 1280 × 900 | 1280 × 900 | 1280 × 900 |
| Berkeley opening week | `mobile.png` | 390 × 844 | 390 × 844 | 390 × 844 |
| Berkeley sources | `school-sources.png` | 1280 × 900 | 1280 × 900 | 1280 × 900 |
| Berkeley sources | `sources-390.png` | 390 × 844 | 390 × 844 | 390 × 844 |

Both versions used a device scale factor of 1. No resampling was needed. The two opening week captures were byte-identical across versions. Comparing the full source panels showed the same heading, university switch, missing-data notice and evidence hierarchy. The new registration source appears below the missing-data notice, with the previously listed observations intact.

## Focused review

- **Directory finder.** At 320 pixels the earlier row of citations could wrap with a dangling separator and push the action below the viewport. The final `directory-320.png` shows three distinct links, the complete selected title and the action in one view. The desktop `directory-1280.png` keeps the selector adjacent to the distinction between current and mixed editions.
- **Terms and references.** In the first pass, the last PDF page number and part of a course code could wrap separately on a phone. The updated `penn-390.png` keeps the page controls grouped, preserves each complete code and separates the term loads from the examples listed in requirements.
- **Missing values.** The emulated touch captures `touch-history-320.png` and `touch-history-390.png` show two blank course selections in year two as dashes. The table explains why they cannot be read as zero credits. The archived example remains labeled 2025–26.
- **Offline companion.** The download opens independently when only the overview has been copied. The browser verified the saved HTML against the standalone file and checked the Illinois comparison, including all 41 profile options.

## Browser results

Chrome 159.0.8154.113 reported no automatic HTTP requests, console errors or page exceptions in this offline run. The script exercised 17 widths, keyboard navigation and emulated touch at 390 and 320 pixels. Checks included all 1,640 ordered campus pairs, 41 registration sources, all 115 directory items, 127 credited references, nine earlier leads, 28 newly reviewed term cells, all eight filters and 6,228 cancellation and target combinations.

The review covers rendered behavior in the tested browser. Physical devices, other engines, screen readers and live availability of university websites were outside this run. All campus-wide acceptance fields remain unverified.

final result: passed
