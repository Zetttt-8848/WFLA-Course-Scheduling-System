# Reproduce the three scheduling decisions

[Read the illustrated cases](../../../showcase/decisions/) · [Inspect the release checks](test_decisions.py) · [Read the browser review](design-qa.md)

The build uses only the Python standard library and five pinned aggregate archives. It requires no API key, running service, solver or student records. Run from the repository root with Python 3.12 or 3.13.

~~~sh
python -m university.showcase.decisions
python -m university.showcase.decisions --check
python -m pytest -q university/showcase/decisions
~~~

The first command regenerates [index.html](../../../showcase/decisions/index.html) and [README.md](../../../showcase/decisions/README.md). The second compares both text files without writing. The tests additionally check the three committed screen captures, the source links and the content security policy. Browser tests run separately.

## Compare the same records

| Case | Pinned evidence | Arithmetic checked in the build |
| --- | --- | --- |
| UC Berkeley | [v3c trials](../../berkeley/transfer_followup/results.json) | Generate each of 19 alternatives for each of 54 parents. Recompute gap, crossing, room conflicts, ordered outcome and flow shortage. Preserve multiple failures, earlier exclusions and null student scores. |
| UT Austin | [v1b controls](../../longhorn/neuro_follow/results.json) and [v1c stages](../../longhorn/neuro_follow/events/results.json) | Match each simulated position across all four stages. Recount recoveries, pending cases, switches, missed final times and first schedules. Check individual protections, pool cuts and event assignments. |
| UT Austin | [v1e follow-up](../../longhorn/neuro_follow/mobility/RESULTS.md) | Match all 216 cells to the earlier grid. Recalculate the three-resource bound from the recorded minimum claims. The source replay separately verifies those minima. |
| UC Irvine | [Spring 2014 snapshots](../../provenance/irvine_term/snapshots.json) | Sum the 124 page entries at each date, distinguish absent waitlist values from numeric zeros, check reciprocal group sizes and enumerate possible reservation totals. |

[The extractor](data.py) pins the SHA-256 of each canonical JSON payload. Updating a source requires reviewing the changed evidence, assumptions and tests. It never reads applicant records or downloads pages. Only aggregate projections enter the HTML. Route blocks used to match simulation positions remain outside the browser file.

### Interpreting a comparison

- The unchanged Berkeley pair appears once under Mon + Wed. Selecting the same two starts in Wednesday-only mode returns that reference. The two room moves are distinct proposals. Changing a time returns to the original rooms. Select an entry in the full ledger to inspect the first finding and related costs.
- The Austin quota applies to each of three shared CS pools. Access to six slots changes the set of permitted repairs. The last stage fixes every returning applicant’s placement before it considers first service. Marks are grouped by outcome. They do not identify people. The separate ticket sensitivity has no effect on the allocation. A mandatory event can fit the clock while exceeding the earlier personal limits.
- The two Irvine sums cover only reciprocal groups with equal limits. The dated demand and enrollment totals cover the broader undergraduate academic subset. The slider always represents the February 28 seminar sample, independently of the selected archive date. Each mark stands for one pooled place across the open sections.

The JSON download records the current comparison, scope and archive hashes. Berkeley times use local minutes after midnight. Austin’s workload arrays follow the exported metric order. For each measure, `first`, `before` and `after` are sums for the same recovered positions in v1, v1b and the repaired schedule. `worse` and `better` count comparisons with v1. `improved` counts improvements against v1b. These workload arrays describe the returning positions in stages three and four. Earlier stages have no recoveries.

The displayed results are finite comparisons. A publication is evidence of the schedule as printed. It cannot establish individual eligibility, available rooms, staffing permission or full demand. Every real university-wide result remains blank.

### Local browser replay

Use Node.js with Playwright and an installed Chromium browser. A local installation outside the repository is sufficient. If Playwright has its own Chromium browser installed, omit the browser override. This PowerShell example uses Google Chrome.

~~~powershell
$env:WFLA_TEST_BROWSER = 'chrome'
node university/showcase/decisions/browser.cjs output/decisions-review
~~~

The browser test copies only the HTML into a separate directory, opens it as a local file and disables networking. It runs layout, pointer, touch, keyboard, download and exhaustive selection checks. It writes PNG captures and a JSON report in the output directory. Append `--quick` after the output directory for a three-width preview without the full interaction checks.

Inspect the three article captures before replacing them. The following command copies them without editing pixels.

~~~powershell
foreach ($name in 'berkeley.png','austin.png','irvine.png') {
    Copy-Item -LiteralPath (Join-Path 'output/decisions-review' $name) -Destination 'showcase/decisions'
}
~~~

The browser test checks that the controls faithfully display the approved inputs. Replaying study-specific resource checks, solver certificates or original calendar construction is a separate task. See the [Berkeley protocol](../../berkeley/transfer_followup/DESIGN.md), [Austin protocol](../../longhorn/neuro_follow/events/README.md) and [Irvine archive method](../../provenance/irvine_term/METHOD.md) for the independent research checks and data requirements.
