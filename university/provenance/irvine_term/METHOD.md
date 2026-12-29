# Reading and replaying the Irvine archive

[Findings](README.md) · [Ordered directory](directory.json) · [All margins](snapshots.json) · [Independent checks](independent.py)

## Scope and units

On 2026-12-29 UTC we read the four [registrar entries marked Spring 2014](https://www.reg.uci.edu/soc/archives_quarterly.html) for February 14, February 21, February 28 and May 2. A directory entry is a page under a printed organizational heading. Each day supplied 124 page entries, including zero-count pages. There are 17 headings, one of which explicitly groups unaffiliated offerings. A department with no listed undergraduate code on a particular date can still teach undergraduates. We did not assume a university-wide inventory of every teaching activity. The source search excludes cancelled listings.

Each row of [directory.json](directory.json) gives the one-based page position, unit, subject, printed abbreviation, May count and filename stem. Position follows the source page, independent of rank. Join by position to each ordered `by_page` list. Use the observation's `directory` followed by the stem and `.html` for the source. The fourth and fifth fields cannot serve as stable identifiers. The same abbreviation can occur under different units, and counts change.

The [2013–14 catalogue, Course Listings on PDF page 14](https://catalogue.uci.edu/previouseditions/2013-14/pdf/2013-14.pdf#page=14) gives the undergraduate number ranges. File SHA-256 is `bcd7e2af3033b094a0b02090f92f80d2a85101947c46f6367e17f29672aa3603`. Read the first run of digits in the course token after its department label. Keep letters for matching, including prefixes. The organizational label In4matx contains a digit. Electives and cross-level enrollment mean course numbers cannot identify a student's year. Apply the noncredit exception documented on the [recreation page](https://www.reg.uci.edu/soc/archive_20140502_s14/CampRec_85.html) before dividing the remaining codes into 1–99, 100–199 and other. Keep zero-credit academic components even when their parent cannot be inferred.

## Dictionary

Field meanings come from the [registrar's column descriptions](https://www.reg.uci.edu/help/WebSoc-Columns.shtml) and the historical page footers. Column availability follows the actual dated table. The current online explanations may have changed. We retain printed values, never infer who met each rule.

| Fields in each aggregate | Interpretation |
| --- | --- |
| codes, lower, upper, recreation, other | Count of printed five-digit class codes and its four disjoint parts. Codes are unique within each dated index. |
| ug | Sum of lower and upper. All fields below use only this subset. The type and division pivots contain only this subset. |
| zero_units, lab_or_disc, zero_lab_or_disc | Exactly zero units, Lab or Dis, and their intersection. A component is not a credit-bearing request by itself. |
| open, full, waiting, new_only | Literal class statuses OPEN, FULL, Waitl, NewOnly. These do not confer admission. |
| own, requests | Sum of the first Enr number and sum of Req. Joint Enr after the slash is never added. The same person can occupy multiple rows and may have repeated attempts. |
| below, equal, above, shortfall | Number of codes where Req is below, equals or exceeds own Enr. Shortfall adds positive values of own Enr minus Req. It is a discrepancy diagnostic, never rejected requests. |
| own_above_max, max_zero, max_999 | Codes whose first Enr exceeds Max, and counts of the literal maxima 0 and 999. Neither marker is assumed to represent usable capacity. |
| marked, standing_or_major, grades, grad_rule, major, permission, prerequisite | Nonempty restriction text, any letter E–O, E–J, K, L–O, B or X, and A respectively. These overlapping indicators never authorize a student. Exact combinations, including and/or, are in limits. |
| queue_visible, queue_nonzero, queue_off, queue_na, wl_sum | Counts of numeric WL values, positive numeric values, disabled lists, and n/a. Only numeric WL contributes to the sum. The [February footer](https://www.reg.uci.edu/soc/archive_20140228_s14/CBEMS_77.html) documents off. The number in parentheses stays outside the active sum. |
| nor_visible, nor_nonzero, nor_sum | Count of numeric Nor values, number positive, and sum of reported new-only reservations. Missing columns and missing measurements remain null. |
| tba_clock, tba_place, tba_any, online_place | Markers anywhere in the printed time or place field. Mixed known and pending fields can overlap with online labels. Unknown time never implies free or asynchronous. |
| single_clock, other_clock | One syntactically recognizable weekday and clock pattern, or other non-TBA text including multiple patterns. No calendar dates or teaching rights are inferred. |
| shared | Codes carrying an explicit parenthetical same-class note. A code named only by another row is counted separately in the link audit. |

By-unit values reproduce the sum of their pages. By-type totals follow the printed instruction type, independently of syllabus difficulty. The archive also records each level separately. Quantities that lack every numeric value have a null sum for WL or Nor. Other zero values are literal counts in their stated scopes.

## Cross-list and time checks

A code and its printed peers form a candidate set. A complete set requires each row to name exactly all other members. Missing or asymmetric members prevent counting a closed set. The study counts each connected component once, including unresolved references. The family labels concern actually printed members. No level is assigned to an absent code.

In the link tables, `aligned_max` counts groups with equal maxima. Its two sums count that same value per code and per group respectively. This comparison measures the arithmetic effect of repeated figures, without choosing a true cap. Enrollment mismatch checks each joint figure against the sum of first Enr values. Equality of the displayed maxima cannot certify a common resource, available places, actual attendance, dates or a room reservation. A group with no listed flag can still lack any of those. `across_entries` follows distinct subject pages, `across_units` distinct organizational headings. Restriction strings, section labels and local counts can legitimately differ between aliases.

The changes array contains chronological adjacent pairs. The field `stable` means the printed key agrees on page, number token, code, type, section and units. `reassigned` counts codes present in the undergraduate subset twice with a changed key. Earlier-only and later-only are differences of the undergraduate code sets. Remaining fields concern matching keys only. Changed strings can reflect an update in publication rather than a real move. We cannot identify who switched, gained or lost a course.

For the reservation sensitivity let C be the maximum, H the protected minimum, E the existing enrollment and x the number of current enrollees counting toward the minimum. Keep every existing enrollment. In an OPEN section the conditional additional ordinary places equal max(0, C − E − max(0, H − x)). Consider every integer x from zero to E, independently across sections. A NewOnly section grants zero ordinary admissions under this rule. The minimum and maximum sums are attainable in this arithmetic model. They assume no other constraints and are not school-authorized bounds. The result contains no assignment. The independent checker enumerates the possibilities from the status histogram.

## Verification and limits

An initial directory pass over May and a separate table pass matched all 10,705 codes, component types, Max, local and combined Enr, WL, Req and statuses. A nearest-line title heuristic failed on comments and abbreviations. A later pass used complete department prefixes and course blocks. For 145 records where neither early title read established the number, a targeted check revisited 209 headings covering 731 codes on six pages. The original loose search also misattached two forward-looking comments to the preceding sections. The accepted reader uses the structured notes only. It retains the two one-way February links instead of completing them by guesswork.

All four observations were read through the public web index. Local direct TLS connections to the registrar archive timed out. The local replay used the extracted table columns with personal names, prose, exam information and external textbook fields removed. It kept the header shape, course tokens, lecture and section details needed here, and the numeric peer lists. We do not redistribute the underlying course pages, contact details or row-level listings. The tested replay covers the cleaned inputs. End-to-end direct HTML retrieval and its handling of every historic markup variant remain unverified. Replaying the same extraction twice cannot detect a shared source omission.

The separate checker reads the class rows again from the right, recomputes page totals using SQLite and counts closed sets directly by equality. It shares the extracted source and published directory. Both paths also reproduce the earlier CSE observations and linked code fingerprints. No CSE totals may be added to these observations. The source catalogue and quarterly directory can change. The offline verification rejects altered source, aggregate and cross-table fingerprints.

~~~sh
python -m university.provenance.irvine_term
python -m university.provenance.irvine_term.report
python -m pytest -q university/provenance/irvine_term
~~~

If the source pages are locally available, supply a directory with `20140214`, `20140221`, `20140228` and `20140502`. Each folder contains `index.html` and the 124 named pages. Plain table text with pipe separators is accepted as `.txt`. Use a fresh output path. The optional fetch command reads the four indexes and 496 public pages sequentially with a delay. It requires network access. It never requests rosters or authenticated tools.

~~~sh
python -m university.provenance.irvine_term --directory LOCAL_ARCHIVE --out FRESH_REVIEW.json
python -m university.provenance.irvine_term --fetch
~~~

No request population, original alternatives, degree progress, per-student rights, assigned workloads, course credit totals per person, dated room permissions or affected-student recovery rates were obtained. All formal fields remain null.

## Filtering the workbook

[Download the workbook](irvine.xlsx) and open it in a spreadsheet viewer. All ten sheets have a filter in row 4 and keep the column headers visible as you scroll. Blue cells point to official pages. Green cells contain formulas. Highlighted cells in Queues, Rules and Links flag disabled queues, enrollment above a displayed limit or unresolved cross-list observations. The four dates describe **the same Spring 2014 quarter**. No column counts individual applicants.

1. Start in **Quarter**. The date opens the corresponding registrar index. The totals sum the full Subjects table by date even when its displayed rows are filtered. The rightmost difference must be zero.
2. In **Subjects** select 2014-05-02 and CSE. The two hits represent distinct directory entries. Follow the two blue links and compare the organizational headings. Use Archive and Page as the joint key in Subjects, Queues and Rules. Never join on the abbreviation alone.
3. **Units** and **Types** show two ways of grouping codes. The type totals count only the two undergraduate-numbered divisions. Zero-credit discussions and laboratories remain represented. The directory includes additional levels.
4. In **Queues**, filter the WL off column for values above zero. Compare the February dates with May. A blank numeric sum has no observed numbers. A displayed zero comes from observed numbers. Disabled queues and the n/a marker have separate counts. The two checks cover the status and queue partitions.
5. **Rules** preserves overlaps. **Links** restricts its duplication calculation to the groups with equal displayed maxima. **Changes** gives both sides of each interval. A matching code with a changed identity contributes to Key changed instead of Matching.
6. **Reserve** is a conditional exercise. The five rows combine seminars with the same status and enrollment. Summing columns G through I gives respectively 156, 36 and 90. NewOnly rows contribute zero to both ordinary-access endpoints. The checker separately enumerates all possible counts of incoming students in each row. **Sources** documents the four indexes, catalogue, field guide and particular sections.

### Workbook replication

Run these offline from the repository root. The first command checks all 23,413 nonempty cells, including 1,625 expressions and their cached results, the order and filtering of the ten sheets and 1,624 source destinations. The second rebuilds native hyperlink relationships on the validated design into a new file. It preserves the cell content. No website or additional spreadsheet runtime is needed. An offline URL match checks the stored target. It does not confirm the server is currently reachable.

~~~sh
python -m university.provenance.irvine_term.workbook
python -m university.provenance.irvine_term.workbook --out output/local-irvine/linked.xlsx
python -m pytest -q university/provenance/irvine_term/test_workbook.py
~~~

For a fresh layout build, use Node.js 24 with `@oai/artifact-tool` 2.8.194 if available to the JavaScript runtime. This optional path exports the formulas, their cached values and ten preview ranges for inspection. A new export can use different relationship identifiers. The Python step checks the same source values, warnings, formulas and table ranges before it binds the source links. Neither path fetches or republishes original listings.

~~~sh
node university/provenance/irvine_term/book.mjs university/provenance/irvine_term output/local-irvine/design
python -m university.provenance.irvine_term.workbook --design output/local-irvine/design/irvine-design.xlsx --out output/local-irvine/fresh.xlsx
~~~
