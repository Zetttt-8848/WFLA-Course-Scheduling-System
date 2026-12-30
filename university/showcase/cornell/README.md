# Replaying the Cornell slot comparison

[Read the illustrated study](../../../showcase/cornell/) · [Earlier gallery](../../../showcase/ithaca.md) · [Browser review](design-qa.md)

The original gallery compares objectives on the same historical population. This companion asks what happens when an entire slot must disappear. It preserves earlier successful schedules and earlier failures, including those superseded by later evidence.

## Offline build

Run these commands from the project root. The build uses the Python standard library. The tests use pytest. Neither requires a browser, access to registrations or a network connection.

~~~sh
python -m university.showcase.cornell
python -m university.showcase.cornell --check
python -m pytest -q university/showcase/cornell
~~~

[The extractor](data.py) pins the canonical JSON digests of the [initial study](../../ithaca/evidence.json), [refinement](../../ithaca/refinement.json), [weight calculations](../../ithaca/weight-results.json), [cluster repairs](../../ithaca/cluster-results.json) and the [new aggregate recount](replay.json). It reconciles all result receipts, case order, populations, slot loads, integer bounds, pairing changes and occurrence totals. The four historical releases contain 72, 28, 16 and 16 rows respectively. Each population retains 55 scheduling attempts in the explorer, including failed attempts. Clique searches and integer calculations have separate roles in the bounds.

The generated [HTML](../../../showcase/cornell/index.html) contains no external execution dependencies. The page’s deliberately damaged inputs act only on temporary copies. They test its accounting checks independently of the Python build. Original registrant baskets and individual slot labels are absent, so the browser cannot verify the underlying coloring itself.

## Optional source replay

The separate source replay requires network access to [the public source](../../provenance/cornell_enrollment/), the project Python environment and Node.js. It was exercised using Python 3.13.5 and Node.js 24.19.0. A normal replay compares the reconstructed aggregate with the tracked output without writing. Run the following command from the project root.

~~~sh
python -m university.showcase.cornell.replay
~~~

[The replay](replay.py) calls the existing checksum-pinned public incidence reader. The input is verified before parsing. It recreates the control starts and invokes the original local worker with each archived stopping point. It checks the control digests, worker trace, repaired assignment digest, balance counters and final assignment digest against the published record. This is a repeat of the published search and an independent recount of the resulting labels. It is outside the original timed experiment.

For the recount, a separate projection from the incidence lists forms the selected baskets. The counter does not call the original audit routine. It checks for duplicate labels within every basket, sums attendance and class counts by slot and reconstructs gains and losses against the exact selected control. It also reconciles the affected counts for every enrollment-code and class-count group.

No identities, baskets, graph edges, class-to-slot arrays or source rows are written. The optional `--export` flag replaces only the derived [replay.json](replay.json) after all 16 trials agree. The offline build pins the aggregate digest. A future evidence change requires review before adjusting that pin. Source-to-assignment hashes support reproducibility. A hash alone cannot demonstrate that a coloring is correct.

## What the merger proves

Let *Sᵢ* be the set of people registered in slot *i*. In a clear plan, each person has at most one class per slot. Combining *i* and *j* without moving other classes therefore affects exactly |*Sᵢ* ∩ *Sⱼ*| people. Each contributes exactly one conflicting class-pair occurrence. Different people can contribute the same pair of classes.

The replay checks each of the 2,360 unordered slot pairs two ways. It intersects slot membership bit sets and separately counts pairs within each original basket. Every occurrence must agree. The distinct-class-pair total is counted separately. The upper triangular order of `mergers` is (1,2), (1,3), …, (1,k), (2,3), …, (k−1,k). Each entry is [people affected, distinct conflicting class pairs]. The arrays `occupancy` and `simultaneous` count registrations and class nodes respectively. Slot positions are one-based in the interface and JSON export. Ties use the earliest pair in that order.

For a starting plan with a clash, the intersection identity can fail. Such a plan has a null merger table. The seven clear starting plans are the complete set of successful [cluster repair](../../ithaca/CLUSTERS.md) trials. The merger exercise is a retrospective sensitivity analysis. A direct merger tests one narrowly specified change. Failure of all direct mergers cannot exclude an arrangement that moves individual classes.

At a hypothetical per-slot capacity *C*, the chart sums max(0, load − *C*) over the **unmerged** slots. A separate arithmetic floor compares total registrations with the number of slots times *C*. Neither quantity identifies how many different people lack acceptable academic schedules. No institutional enrollment permissions or real room capacities are inferred. All formal campus counts and the acceptance verdict stay null.

## Local browser review

Use Node.js and Playwright with a local Chromium installation. The example below selects installed Google Chrome in PowerShell. With Playwright’s bundled Chromium the override can be omitted.

~~~powershell
$env:WFLA_TEST_BROWSER = 'chrome'
node university/showcase/cornell/browser.cjs output/cornell-review
~~~

The [browser replay](browser.cjs) copies only the generated HTML into an isolated folder and opens it offline. It produces a JSON report and screenshots. Its optional `--quick` mode is a layout preview for three widths. The full run verifies both scopes, every pair, capacity thresholds, keyboard, touch, navigation, exports and the damaged-input checks.

After reviewing the live captures, copy them without editing their pixels.

~~~powershell
foreach ($name in 'merge.png','versions.png','loads.png') {
    Copy-Item -LiteralPath (Join-Path 'output/cornell-review' $name) -Destination 'showcase/cornell'
}
~~~

The original studies also supply their own [refinement replay](../../ithaca/RESOLUTION.md), [integer verification](../../ithaca/WEIGHT-METHOD.md) and [cluster protocol](../../ithaca/CLUSTER-METHOD.md). The new source recount covers the 16 cluster trials. It preserves the published older proofs and checks their arithmetic offline.
