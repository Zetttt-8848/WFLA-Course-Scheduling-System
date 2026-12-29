# Boston University · When a sample semester needs a closer look

**One credit remains unexplained.** The [BA in Music](https://www.bu.edu/academics/cfa/programs/school-of-music/music/) specifies a minimum of 128 units. Under *Global Music Studies*, each of the eight printed term totals matches its line items. Together they add to 127. The discrepancy remains open for an advisor. Adding a convenient elective or assuming transfer credit would conceal it.

| Global Music Studies | First position | Second position | Year total |
| --- | ---: | ---: | ---: |
| Year 1 | 15 | 13 | 28 |
| Year 2 | 17 | 16 | 33 |
| Year 3 | 17 | 15 | 32 |
| Year 4 | 18 | 16 | 34 |
| **Four years** | **67** | **60** | **127** |

[Compare all 25 degree totals](degree_credits.csv) · [Inspect individual terms](positions.csv) · [Follow exceptions](calendar_notes.csv) · [Find an official page by program](programs.csv)

## Scope of the evidence

The [original directory](../../programs/bu.edu.jsonl) contains 202 identifiers. They lead to 194 archived addresses and 192 distinct canonical pages. The count includes aliases and joint programs. The [archived page manifest](../data/bu.edu/pages-01.jsonl) is dated December 20, 2026. This follow-up reviewed the public [Bulletin](https://www.bu.edu/academics/bulletin/), the annual tables, entry notices and selected policies on December 27, 2026.

* **149** records point to bachelor's pages used for literal code counts. Of those, 147 have a qualifying code. **48** joint or ambiguous records and **two** general indexes stay outside those counts. For **two** additional combined paths, only the designated undergraduate years enter the calendar.
* **One** directory record for Ancient Greek resolves to the [combined Ancient Greek and Latin degree](https://www.bu.edu/academics/cas/programs/classical-studies/ba-ancient-greek-latin/). Its course count is blank. The combined degree retains its own identifier. The archive also has a trailing quote in the linguistics and computer science address. The public table uses the [canonical link supplied by the page](https://www.bu.edu/academics/cas/programs/linguistics/ba-in-linguistics-computer-science/). Original hashes and IDs remain unchanged.
* **19** records explicitly close admission to new students. Ten [Wheelock](https://www.bu.edu/academics/wheelock/programs/deaf-studies/bs/) pages place that change in fall 2022. [Teaching of Chemistry](https://www.bu.edu/academics/cas/programs/chemistry/ba-teaching/) and eight [Metropolitan College](https://www.bu.edu/academics/met/programs/art-history/) pages provide no start date in those notices. No notice means **unknown**, including for older students.
* BU applies the 2026–27 Bulletin to students admitted for a start during that year. Earlier cohorts need departmental permission to switch. [Prior Bulletins](https://www.bu.edu/academics/bulletin/archive/) and the [publication cutoff](https://www.bu.edu/academics/bulletin/about-the-bulletin/) matter. The live family label stays separate from the archive's unprinted page edition and each student's applicable rules.

[Observations](observations.jsonl) count literal, fully prefixed codes in the page content. The [registrar's ranges](https://www.bu.edu/reg/registration/abbreviations/) permit advanced undergraduate **or** graduate use at 500–599. We include mentions from 100–599 using the listed school abbreviations in [extract.py](extract.py). For example, [Physics](https://www.bu.edu/academics/cas/programs/physics/ba/) lists CAS PY 581. Each mention may indicate an alternative, an example or a policy note. These counts do not establish course access, offerings, unique requirements or a full inventory. The 6,656 references yield 2,434 distinct text codes across the 143 eligible pages with matches.

## What changes the timetable

Twenty-three sources yield 33 distinct outlines across 26 identifiers. Twenty-five identifiers have at least one explicit code somewhere in each of four years. Five have at least one code tied to a printed season in some year, and three have that evidence in all four. A person looking for availability still needs the term schedule.

| Source | Treatment |
| --- | --- |
| [Physics BA, graduate preparation option](https://www.bu.edu/academics/cas/programs/physics/ba/) | Three math elective lines in years 2, 3 and 4 each allow movement to either of the other years. Keep the three printed references. Their repetition alone does not establish how many electives a person owes. The PY 351 fall restriction cannot be copied to the PY 313 alternative. PY 352 is optional. |
| [Speech, Language & Hearing Sciences](https://www.bu.edu/academics/sar/programs/speech-language-hearing-sciences/bs/) | The outline puts SAR SH 240 in junior spring. A planned junior spring abroad moves it to sophomore spring. Without a travel decision the function leaves the placement open. |
| [Behavior & Health](https://www.bu.edu/academics/sar/programs/bs-in-behavior-and-health/) | SAR HP 405 requires senior standing, with no single season in that line. Students choose the 20-unit specialty with an advisor during junior year. |
| [Nutrition](https://www.bu.edu/academics/sar/programs/nutrition-dietetics/bs/) | BI 114 and HS 230 can coincide. The science outline places both in year 3, the other two in year 2. Entry to dietetics requires a 2.3 average across BI 107/108 and CH 171/174. External courses need equivalence approval. A failed gateway allows only one repeat per course. The screen consumes a confirmed mean and assumes no repeat or grade replacement. |
| [Human Physiology BS/MS](https://www.bu.edu/academics/sar/programs/human-physiology/bsms/) | Include only years 1–4. CH 421/422 belong in the BS. Thesis work starts in senior year. The master's year is out of scope and senior references above the code cutoff remain flagged. |
| [Health Studies BS/DPT](https://www.bu.edu/academics/sar/programs/physical-therapy/bs-dpt/) | Keep the three pre-professional years. A cumulative 3.0 is required **both** at the end of sophomore spring and at the end of junior spring. The GPA screen covers those two checkpoints only. Further prerequisites include C or better in HS 369, C– in the listed prerequisite set and preapproval of up to eight outside prerequisite units. |
| [Acting](https://www.bu.edu/academics/cfa/programs/school-of-theatre/acting/) | A 16-unit third-year second position allows study abroad or other work. Transfer students are exempt from FA 100. In the Music BA the first-year fall rule for FA 100 instead calls for an advisor-selected substitute for transfers. A separate note retains that fall requirement without relabeling ordinal table columns. |
| [Music Education](https://www.bu.edu/academics/cfa/programs/school-of-music/music-education/bm/) | The final position has 10 units. Its eight-unit student teaching line selects two of ME 411, 412 and 413, with off-campus teaching and a weekly campus meeting. The full-time practicum carries an ensemble exemption. The low printed total alone cannot determine enrollment status. |

[Research options](research_options.csv) preserve 13 rows from each of six biology programs. [Biochemistry and Molecular Biology](https://www.bu.edu/academics/cas/programs/biochemistry-molecular-biology/ba/) requires a major GPA of 2.7. Two senior research terms can satisfy the advanced lab elective. A four-unit research term can count as a regular elective if research was not used for that lab. [Biology](https://www.bu.edu/academics/cas/programs/biology/ba/) allows up to eight research units above the 300 level for major electives, including up to four toward lab credit, without requiring consecutive terms. These are options. Blank continuation cells trigger review and count history must be supplied for the right stage. “Junior research” describes the history being counted. The current standing field stays blank unless the table names it explicitly.

The [regular-term credit policy](https://www.bu.edu/academics/policies/academic-credits/) describes a 12–18 unit full-time band. School approval applies above 20 and committee approval above 22. [Engineering](https://www.bu.edu/eng/academics/resources/undergraduate-student-resources/eng-undergraduate-degree-requirements/overloading-and-tuition/) caps entrants and transfers at 18 in their first semester, with a later maximum of 20. [Fine Arts](https://www.bu.edu/cfa/students/forms-procedures/course-overload-authorization-form/) specifies a fall 2026 advisor and form process at 20.5 units and an additional contact at 23. The [condition checks](conditions.py) do not transfer this fall process to spring. A successful screen means only that the supplied values meet the named tests. Any outstanding review remains visible.

Two edition-specific addenda remain separate from the frozen page counts. [Advertising](https://www.bu.edu/academics/addendum/com/bs-in-advertising/) lists CM 217 and sophomore standing for CM 585 and 586, instructor consent for 586, and a combined four-unit limit toward that requirement. [MET Computer Science](https://www.bu.edu/academics/addendum/met/bs-in-computer-science/) lists 12 courses totaling 48 units at C or better, including three advised CS courses at levels 301–599. Neither addendum supplies registrations or instructor capacity.

## Reading the tables

* [Positions](positions.csv) retain 206 ordinal semesters, 52 literal season groups and five year-only groups. No month or semester date was inferred. Of 263 groups, 19 have no fully written qualifying code. The 1,381 printed item positions include 20 explicit zeroes and 223 missing quantities. A two-column row with values in both columns is recorded twice for arithmetic. Its code mentions remain **unassigned** between columns.
* [Observations](observations.jsonl) use one-based table and row coordinates. A `node` locator counts headings h2–h5, paragraphs and list entries within the content panel in document order. The notes file distinguishes the printed row from the separate exception, including alternatives without their own season. Underlying item flags can overlap. Abbreviations and missing course numbers are left unresolved.
* [Credit vectors](credit_reference.csv) record the paired headings and catalog total or minimum separately from item sums. [The auditor](audit.py) counts integer half units, checks the paired headings and reconciles eight positions for each of 25 outlines. It also re-reads headings from local HTML with a second parser when a cache is available. The two calculations use the same public sources. Of 25 totals, 24 agree arithmetically and one requires review.
* [Program rows](programs.csv) keep all original identifiers. A blank placement, enrollment, staffing or acceptance field denotes missing evidence. No participants, section capacity, permissions or availability were inferred. **University-wide feasibility is unmeasured.** The [ledger row](progress.py) is reference-only.

## Reproduce

From the repository root, run the first two commands offline. The third exports the six generated tables to a fresh folder. The last command optionally verifies locally held, unchanged public captures against the archived hashes and replays both parsers. It needs Beautiful Soup and lxml. No command makes a network request. The site documents and any private records are excluded.

```console
python -m university.catalogs.pathways.bu_calendar
python -m unittest -v university.catalogs.pathways.bu_calendar.test_calendar
python -m university.catalogs.pathways.bu_calendar --out bu-replay
python -m university.catalogs.pathways.bu_calendar --cache tmp/catalogs/pathways
```
