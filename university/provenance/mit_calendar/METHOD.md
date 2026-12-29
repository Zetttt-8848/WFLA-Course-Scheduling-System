# How to read and verify the MIT comparison

These are counts from recurring public tables. Each record refers to the Massachusetts Institute of Technology and its specified date. No student or instructor is identified. The comparison was checked on December 27, 2026 UTC. The Registrar series for 2024–26 uses the December 20 extraction. The collection contains small derived fact tables, source locators and checksums. No source HTML, publication PDF, complete request roster or teaching roster is distributed.

## Independent data paths

The [sources](sources.json) point to the independent total series, the separate International Students Office report, the two MIT announcements and the scheduling manuscript. [Historical tables](observed.json) cover Fall 2017 through Fall 2023. The [existing extraction](../../census/mit.py) supplies Fall 2024–26. The report uses the first published Registrar table on each page and does not add non-Institute or visitor sections.

- Each year has primary standing, second major standing and a separate major-count table. The metadata contains each URL, ordinal table number, number of rows and a checksum of the normalized table. Row numbers count header and spacer rows starting at one. The academic years are identified by the first fall. The page may gain a new footer without changing the table.
- The primary and secondary objects contain program code, title, school, standing, total, source row and the other school rows carrying the same count. Shared programs with asterisks are checked before excluding a duplicate from the institution total. A listed program in one term does not imply coverage of the entire directory or that it offered all requirements. Graduate-only primary rows are outside this count.
- Empty or dash cells remain null. A blank field in a program's standing is also flagged in blank_years. Adding displayed numeric values is checked against published subtotals. An omitted cell is never an observed zero. Program totals can include administrative fractions in the majors table. In 2017 a parenthesized department label distinguishes administrative shares. Only the separate reconciliation removes such labels. XXIV-1 and XXIV-2 may be reported under a single XXIV standing total. This comparison assigns no year to a split entry. The 2021 and 2022 code-level differences are shown without adjustment.
- Graduate columns are retained at institution level to check the all-student total. Special undergraduates have no standing on those historical tables. Undesignated sophomores are in the second-year column. The annual all_rows entries are undergraduate, graduate and total counts in that order. The ISO composition table is separately reconciled by rows and columns.
- The [faculty observation](staff.json) stores October year, following edition, source URL, exact byte digest and one-based PDF page numbers including the cover. The first two editions apply the date on the accompanying faculty table to the adjacent instructional table. The 2019 count predates appointments in the new computing college. No separate computing value is imputed for earlier years. For 2020–24 the publisher identifies one shared pair. In 2025 the official HTML shows five. Totals are checked both by rank and by affiliation. The 2022–24 PDFs were newly accessible and matched the earlier tabulation. A published headcount is neither full-time equivalence nor a contractual availability record.
- The calendar comparison records the six policy entries in Table 3 with their printed percent units and minutes. The published zero-minute entry does not establish zero elapsed time. An unreported gap is null. Missing grant and registration details keep the project-wide eligibility and acceptance fields empty. A study model, a separately implemented Sloan process, and an institutional decision are kept separate.

## Reproduction

~~~sh
python -m university.provenance.mit_calendar
python -m pytest -q university/provenance/mit_calendar
python -m university.provenance.mit_calendar --cache tmp/review-mit --online --extra
python -m university.provenance.mit_calendar --cache tmp/review-mit --online --pdf
~~~

The first two commands require no network. The third checks the 21 historical Registrar tables and a cross-year summary. The fourth additionally needs PyMuPDF for the eight editions and one manuscript. Both source checks passed against cached copies. A prefilled private cache works without the online flag. Use distinct folders for new source versions. Existing files are never overwritten by downloads. Year-specific page names follow `2019-primary.html`, `2019-secondary.html` and `2019-check.html`. Other names are `all.html`, `facts2020.pdf` by edition, and `scheduling.pdf`. Add `--out output/mit-check` to export to a new folder. With `--capture` it writes a separate candidate only after independent validation. Differences must be investigated before adding a new version.

The optional `--iso` flag reads a separate `iso.html`. On the observation date the [ISO composition table](https://iso.mit.edu/about-iso/statistics/general-statistics-2019-2020/) was readable via the public web index. Direct retrieval returned HTTP 403. The six transcribed rows were checked against the indexed table and reconciled in both directions. A fresh page download was unavailable. The original source remains authoritative if it changes.

## Ten-year workbook

[Download the workbook](mit.xlsx?raw=1) or use the reproducible commands below in a clean checkout. All linked cells point at the same 44 source locations as the index. Source links require internet access. The tables, formulas and verification work offline. Filtering changes visible rows only. The total checks always compare full annual records.

* **Enrollment.** The last seven columns compare year levels with undergraduate counts, institution totals with degree levels and major entries with people plus second majors. The remaining four differences test the standing and separate count tables against annual declared primary and second major totals. Each calculation uses a fall year or source key. Zero means agreement on that subtotal. It does not establish agreement on every program code.
* **Programs and Major counts.** The first gives the school of record, repeated school, source row, standing and program total. Shared copies are counted once. The second gives count-table codes before reconciliation. It preserves fractional entries and has no year-of-study imputations. In 2018 the 38 second-major records mark Year 2 as blank. The later data have no separate blank-year list.
* **Faculty and Affiliations.** The first compares roles with the faculty and instructional headcounts. The second calculates administrative affiliations less known overlaps and checks the headcount by year. Empty pre-2020 Computing cells remain empty. The series ends in 2025.
* **Composition and Calendar.** One compares two sources for 2019–20. The other uses shares of modeled requirements. These are separate units, each with its own arithmetic.
* **Sources and Notes.** Original URL, publisher, review date, location, available checksum, definitions and caveats.

~~~sh
python -m university.provenance.mit_calendar.workbook --out output/mit-index.json
python -m university.provenance.mit_calendar.release
python -m university.provenance.mit_calendar.release --out output/mit-replay.xlsx
~~~

The Python path validates all source data, static labels, table ranges, frozen panes, arithmetic expressions, cached values and URL targets using the checked-in workbook as the layout. It reconstitutes the hyperlink relationships without starting Node or editing a sheet. Output paths must be new. Replaying a changed snapshot requires a new review.

For an independent layout build, use Node 24 with `@oai/artifact-tool` available. Run `node university/provenance/mit_calendar/mit.mjs output/mit-index.json output/mit-design` and then `python -m university.provenance.mit_calendar.release --design output/mit-design/mit-design.xlsx --out output/mit-new.xlsx`. The layout build changes eight inputs one at a time, recalculates and verifies their effects, restores the originals and checks the final workbook. It tests blanks, changed role keys, both kinds of major counts, standing, faculty, shared appointments, composition and a policy percentage. A separate Python parser compares every recorded value, expression and source relationship without trusting the first engine's calculations. The release does not require the optional preview renderer.
