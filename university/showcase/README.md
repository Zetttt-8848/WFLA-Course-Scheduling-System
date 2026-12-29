# Reproduce the offline case study

[Illustrated study](../../showcase/) · [Static source](../../showcase/src/) · [Evidence projection](data.py) · [Institutional table](../../showcase/schools.md) · [Interface review](design-qa.md)

The public edition is a read-only replay. It needs no credentials, hosted database, external fonts or network calls. Only following a citation opens a website. Both the cancellation and the university comparison can be saved as local JSON files.

## Build and verify

Use the repository’s Python 3.11+ environment from the repository root. A clean environment can install `requirements-dev.txt`. The publisher reads only versioned public inputs.

```sh
python -m university.showcase --check
python -m pytest -q university/showcase
```

To update the edition after editing the sources, run `python -m university.showcase` without `--check`. It writes `index.html`, `schools.md`, `week.svg` and `recovery.svg` in [showcase](../../showcase/). The check compares Unicode text after normalizing platform line endings. The generated page embeds the existing project mark, CSS, evidence and a single executable script. A content security policy allows that script by digest and denies network data requests.

The related [enrollment comparison](../../showcase/rights/) travels with the overview as a downloadable HTML file. It runs separately when opened. If its sources change, rebuild it first with `python -m university.coordination.rights_ui`. The publisher checks its evidence and rendering. The browser test compares the downloaded bytes with the standalone page after normalizing line endings and opens the saved copy with the network disabled.

An optional browser regression runs locally with Node, Playwright and a Chromium browser available. Set `WFLA_TEST_BROWSER=chrome` for a local Chrome channel, or omit the variable to use Playwright’s Chromium installation.

```sh
node university/showcase/browser.cjs output/showcase-review
```

## Scope

- [The split evidence ledger](../ledger.py) verifies the stored parts before projection. [The data builder](data.py) requires all seven reported strategies at every registered event. It rejects duplicate or missing events, reduced denominators, newly unserved students, late results, hard violations and formal scores in simulation rows.
- The [demand grid](../berkeley/econ_grid.py) holds 5,431 registrations fixed. Assigning 0, 303 or 606 econometrics registrations to people also taking theory produces 5,431, 5,128 or 4,825 distinct synthetic students. Each is counted once throughout a given panel. The other axes are transfer times of 0, 10 or 15 minutes and two treatments of ambiguous room limits.
- [The course replay](../web/economics.py) checks the archived assignments for the opening example. The builder compares all 23 restored identities across the initial approval and the two protected alternatives. It independently counts instruction minutes by date for the illustrated student and checks that the matched group shares these peaks and dates. No individual identifier is in the public page.
- The first comparison uses `econ-050-walk15-isolate-cancel-26166`. The nine protected measures in the [workload study](../berkeley/days.json) hold each student's initial approved assignment as the reference. The eight-measure alternative allows a change in class dates. Neither policy asserts a real student's preferences.
- The institutional snapshot joins the [working ranking](../baseline/ranking.json), [ranking review](../provenance/rank_audit/), [IPEDS counts](../census/institutions.json), [calendar profiles](../policies/profiles.json), [program directory](../catalogs/pathways/recovery/coverage.json), [request review](../provenance/request_supply/) and [source atlas](../provenance/ATLAS.md) by domain. An unknown count remains distinct from a reported zero. If the full-campus ledger gains measured evidence, this edition must be reviewed before regeneration.

## Compare two universities

The two menus cover all 41 institutions. Choosing the same university on the opposite side swaps the pair. The bars share a calendar-day axis from August through December 2026. They connect published boundaries, including any breaks in between. The University of Chicago has only a verified start in the study, so its display uses one mark and its exported end date stays null. Use the date links to check each calendar. Expand the statistics to compare reporting years and program coverage.

The directory links 4,327 of 4,332 admissions identifiers to material across multiple editions. It includes 3,074 entries with course lists, 1,419 with sample plans, 1,072 with a year and course code and 612 with codes in all four years of a single sample. Each of these last four measures was reviewed at 35 schools. The count for fall 2026 alone remains unknown. In the JSON export, `directory_counts.current_count` stays null.

The [first review](../catalogs/pathways/reach14/evidence.md) found evidence for 105 of 115 gaps across 14 universities. A [second review](../catalogs/pathways/reach15/evidence.md) found one more. The [latest nine checks](../catalogs/pathways/recovery/) added one Penn entry for fall 2026 onward and three historical Carnegie Mellon entries. All nine earlier leads remain accessible. Four conflicting identities and one graduate entry stay uncredited.

Use **Which catalog applies?** to open any of these 115 entries. The 110 linked entries include 22 with a fall 2026 or 2026–27 source, 32 with historical sources, four with entry cohort conditions, three with future programs and 54 with undated sources. Five entries have more than one period. A filter selects programs by the presence of a corresponding source. All references remain visible when the entry opens. Each lookup opens the school already selected on either side or replaces the first school.

Choose **Try USC’s ten-minute gap**. The [architecture example](../catalogs/pathways/reach15/fall.md) places ARCH 588 and ARCH 470A in the same semester. If both classes meet on the same Monday in fall 2026, one ends ten minutes before the next starts. Compare assumed walks of five, ten and fifteen minutes. The page cannot establish any student's route, permission to count a graduate course or a free seat. The comparison export includes `conditional_walk` only as a hypothetical calculation and sets it to null when the example is closed.

The [other two architecture plans](../catalogs/pathways/reach15/college.md) illustrate why semester headings need checking. Across the three programs, 23 headings agree with the listed units, one falls within an elective range and two differ by one unit. The examples show numbered semesters. The separate fall schedule cannot convert those numbers to named seasons.

Select **Dance (BFA)** at USC to trace one course per term from an undated sample plan. The [first review notes](program_notes.json), [follow-up](../catalogs/pathways/reach15/) and [identity checks](reviews.py) maintain 127 credited references. The ten examples include 54 selected course codes tied to years and terms. The Penn example supplies loads only. An empty term in a Carnegie Mellon sample means no course code was selected, leaving actual enrollment unknown.

The selected university’s source panel explains specific data gaps. The [English notes](source_notes.json) are project summaries of the archived observations. Each annotation is bound to the atlas digest, school, source ID and topic by [the publisher](sources.py). The publisher checks all 202 original HTTPS addresses and 203 observations. Michigan’s LARC page serves two topics and appears once. The 28 observations on registration measures are a supplementary review of 13 schools. Their absence elsewhere says nothing about a university’s own data. The browser test checks all 1,640 ordered pairs, both downloads, the unknown end date, keyboard access, narrow screens and the absence of automatic network requests.

**Save comparison** exports both institutions with every reviewed page, including collapsed notes, the scenario list and directory version. Each school’s `formal` fields for demand, students served, hard violations and the 95% decision remain null. These public observations cannot establish permission to use student-level records or confirm a complete resource inventory.

## Read an exported case

The browser saves the selected cancellation, assumptions and four outcomes. The no-repair row removes the canceled meeting. The affected-only and unrestricted reassignment rows keep original registration limits. The final row tests the 95% or 100% recovery goal with only the canceled discussion replaceable and hypothetical extra registrations within modeled limits.

- `cohort.n` counts the simulated students before and after the event. `cohort.affected` counts previously complete students displaced by the cancellation.
- `complete` equals the pre-event complete count minus affected students plus restored students plus any newly complete students. Only the broader reassignment policy can add a previously incomplete student in this comparison.
- `recovery_threshold` is null when nobody was displaced. `sample_threshold` concerns this simulated departmental cohort. Both use integer comparisons. `pass_95` remains null.
- `conditional_room_upper` limits recoveries when only the canceled discussion changes. `minimum_extra_for_target` is null if the target is unattainable or nobody is affected.
- `paired_approval` compares the restored people to themselves. The burden count flags a higher peak day or more adjacent long meetings than before cancellation. The comparison keeps their restored set and the seat cost fixed.
- The compact page archive stores each panel as section-aligned integer rows. The section list provides the position and source URL. `matrix.headers` gives each column name and `matrix.reasons` decodes the bound index. The [browser code](../../showcase/src/study.js) expands these into the named JSON fields.

The publisher checks agreement with the archived experiment. Rerunning it does not re-optimize every event or establish a real university-wide result. See [the experiment package](../berkeley/) for solver and independent audit commands.
