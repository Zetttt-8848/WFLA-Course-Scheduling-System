# Reproduce the offline case study

[Illustrated study](../../showcase/) · [Static source](../../showcase/src/) · [Evidence projection](data.py) · [Institutional table](../../showcase/schools.md)

The public edition is a read-only replay. It needs no credentials, hosted database, external fonts or network calls. Only following a citation opens a website. Saving a selected event writes a local JSON file.

## Build and verify

Use the repository’s Python 3.11+ environment from the repository root. A clean environment can install `requirements-dev.txt`. The publisher reads only versioned public inputs.

```sh
python -m university.showcase --check
python -m pytest -q university/showcase
```

To update the edition after editing the sources, run `python -m university.showcase` without `--check`. It writes `index.html`, `schools.md`, `week.svg` and `recovery.svg` in [showcase](../../showcase/). The check compares Unicode text after normalizing platform line endings. The generated page embeds the existing project mark, CSS, evidence and a single executable script. A content security policy allows that script by digest and denies network data requests.

An optional browser regression runs locally with Node, Playwright and a Chromium browser available. Set `WFLA_TEST_BROWSER=chrome` for a local Chrome channel, or omit the variable to use Playwright’s Chromium installation.

```sh
node university/showcase/browser.cjs output/dec27/showcase
```

## Scope

- [The split evidence ledger](../ledger.py) verifies the stored parts before projection. [The data builder](data.py) requires all seven reported strategies at every registered event. It rejects duplicate or missing events, reduced denominators, newly unserved students, late results, hard violations and formal scores in simulation rows.
- The [demand grid](../berkeley/econ_grid.py) holds 5,431 registrations fixed. Assigning 0, 303 or 606 econometrics registrations to people also taking theory produces 5,431, 5,128 or 4,825 distinct synthetic students. Each is counted once throughout a given panel. The other axes are transfer times of 0, 10 or 15 minutes and two treatments of ambiguous room limits.
- [The course replay](../web/economics.py) checks the archived assignments for the opening example. The builder compares all 23 restored identities across the initial approval and the two protected alternatives. It independently counts instruction minutes by date for the illustrated student and checks that the matched group shares these peaks and dates. No individual identifier is in the public page.
- The first comparison uses `econ-050-walk15-isolate-cancel-26166`. The nine protected measures in the [workload study](../berkeley/days.json) hold each student's initial approved assignment as the reference. The eight-measure alternative allows a change in class dates. Neither policy asserts a real student's preferences.
- The institutional snapshot joins the [working ranking](../baseline/ranking.json), [IPEDS counts](../census/institutions.json), [calendar profiles](../policies/profiles.json) and [program directory](../catalogs/pathways/reach12/coverage.json) by domain. An unknown count remains distinct from a reported zero. If the full-campus ledger gains measured evidence, this edition must be reviewed before regeneration.

## Read an exported case

The browser saves the selected cancellation, assumptions and four outcomes. The no-repair row removes the canceled meeting. The affected-only and unrestricted reassignment rows keep original registration limits. The final row tests the 95% or 100% recovery goal with only the canceled discussion replaceable and hypothetical extra registrations within modeled limits.

- `cohort.n` counts the simulated students before and after the event. `cohort.affected` counts previously complete students displaced by the cancellation.
- `complete` equals the pre-event complete count minus affected students plus restored students plus any newly complete students. Only the broader reassignment policy can add a previously incomplete student in this comparison.
- `recovery_threshold` is null when nobody was displaced. `sample_threshold` concerns this simulated departmental cohort. Both use integer comparisons. `pass_95` remains null.
- `conditional_room_upper` limits recoveries when only the canceled discussion changes. `minimum_extra_for_target` is null if the target is unattainable or nobody is affected.
- `paired_approval` compares the restored people to themselves. The burden count flags a higher peak day or more adjacent long meetings than before cancellation. The comparison keeps their restored set and the seat cost fixed.
- The compact page archive stores each panel as section-aligned integer rows. The section list provides the position and source URL. `matrix.headers` gives each column name and `matrix.reasons` decodes the bound index. The [browser code](../../showcase/src/study.js) expands these into the named JSON fields.

The publisher checks agreement with the archived experiment. Rerunning it does not re-optimize every event or establish a real university-wide result. See [the experiment package](../berkeley/) for solver and independent audit commands.
