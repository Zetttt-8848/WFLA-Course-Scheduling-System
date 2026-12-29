# Rebuilding the enrollment comparison

[Read the illustrated study](../../../showcase/rights/) · [Check the underlying bounds](../CONDITIONAL-GROUPS.md) · [Review the interface tests](design-qa.md)

The explorer compares complete schedules for the **same synthetic roster**. It starts with a case in which 72 of 128 students receive a complete schedule in each plan and 64 change status. The 95% cutoff is 122. The schedule archive contains simulated requests and resources. Every field concerning real university-wide acceptance stays unknown.

## What the page reads

| Source | Information used |
| --- | --- |
| [Calendar routing](../CALENDAR-ROUTING.md) | Fall dates, assumed time patterns, reference results, six comparison methods and paired workloads |
| [Capacity diagnosis](../CALENDAR-DIAGNOSIS.md) | Individual possibility, shared capacity bounds and unresolved counts |
| [Conditional groups](../CONDITIONAL-GROUPS.md) | Membership indices, exact group maxima, fixed-timetable limits and the schedules that attain them |

[The data adapter](data.py) pins the three archive digests. It reconciles the academic totals, completion changes, denominators and personal workload counts before rendering. Each plan has zero reported hard violations in the **synthetic** audit. The interface never computes a real pass flag.

The original routing comparisons ran from each older method to the reference solver. This page starts with the reference, so it reverses the paired changes from that archive. The opening grid shows the four possible outcomes for the same students. Positions match across the two grids within a comparison. They have no identity across comparisons.

Some labels describe identical or overlapping sets of students. Each row points to a membership index. Its maximum must have a corresponding checked schedule under the selected protection. The five objectives for each of four fixed-timetable rules also have separate results. Whenever the reference attains a maximum the page can reuse it. Menu choices can therefore point to the same recorded plan.

**Save this comparison** writes one JSON file with the selected school’s aggregate results, selected plan, group protection, fixed-timetable objective and source digests. The HTML and the download omit schedules for individual students, identifiers and solver payloads. The page needs no server. The external evidence links open GitHub only when selected.

## Rebuild and check

Use the project’s Python environment at the repository root. Generate into a separate directory for comparison or omit `--out` to update the two text files in `showcase/rights/`.

~~~sh
python -m university.coordination.rights_ui --out output/rights-ui
python -m university.coordination.rights_ui --check
python -m pytest -q university/coordination/rights_ui
~~~

The check reconstructs the HTML and article, compares them with the published files and reads the complete embedded dataset back. The tests include altered denominators, reversed gains, a missing group, a swapped objective, an unauthorized removal and an invented acceptance result. The [gallery styles](../../ithaca/gallery/paper.css) and [project mark](../../web/static/mark.svg) are inlined during generation.

For independent reconstruction of the study evidence, run these separate checks. They can take substantially longer than rebuilding the page.

~~~sh
python -m university.coordination.calendar_routing_study verify
python -m university.coordination.calendar_diagnosis_study verify
python -m university.coordination.conditional_groups_study verify
~~~

## Browser verification and screenshots

Make the Node package `playwright` available to Node, for example through `NODE_PATH` pointing at a separate workspace’s `node_modules`. Install its Chromium build or select a local Chrome installation with `WFLA_TEST_BROWSER=chrome`. Only the browser test needs Node.

~~~sh
node university/coordination/rights_ui/browser.cjs output/rights-ui-browser
~~~

The test copies the single HTML file into an isolated folder and opens it with the network disabled. It exercises every offered comparison and protection, reads the rendered totals and chart pixels, walks the controls in both keyboard directions and saves two sample exports. The output includes `qa.json` and viewport captures. For the article, use `comparison.png` and `workload.png` directly from a successful run. These are browser clips at 1280 CSS pixels wide. Font metrics and rasterization can vary across systems.
