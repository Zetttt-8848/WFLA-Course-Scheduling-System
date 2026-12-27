# Cornell · Ithaca · Fall 2019 enrollment evidence

The archived undergraduate group contains **14,811 people** and **83,024 registrations** in **4,209 class nodes**. It includes pre-baccalaureate continuing education. Two independent counting methods agree on the shared-class and shared-student totals.

该档案反映已登记的历史结果。学校并未在这份公开资料中提供选课前的个人需求、拒绝记录、时段、教学人员、教室、资格或备选课程。无法把登记成功的人数用作全校排课可行率分母。本科档还含学士前继续教育人员。下列全部数字只用于开发分析。

## What is being counted?

Independent sections are separate nodes. The study combines cross-listed and co-meeting classes and includes low-credit classes. It excludes study abroad, offerings away from Ithaca, 12 asynchronous distance courses and specified executive education and joint programs. The archive was extracted in March 2020. The reader verifies the two level codes against the published totals. Code 0 matches the undergraduate column. Code 1 includes graduate and post-baccalaureate continuing education. The numbered descriptions in the codebook list the categories without spelling out the stored 0 and 1 codes.

Each observed registration links one person and one class node. Two classes sharing a person form a class pair, weighted by the number of shared registrants. Two people sharing a class form a peer pair, weighted by the number of shared classes. Each distinct pair counts once regardless of weight. An overlap in registration does not establish a collision on a calendar.

| Quantity | Undergraduate group | All levels for reconciliation |
| --- | ---: | ---: |
| People | 14,811 | 22,051 |
| Class nodes | 4,209 | 6,072 |
| Registrations | 83,024 | 118,314 |
| Distinct class pairs sharing a person | 120,573 | 152,811 |
| Class pair weights summed over people | 201,409 | 293,101 |
| Distinct peer pairs sharing a class | 4,582,808 | 5,832,360 |
| Peer pair weights summed over classes | 5,122,527 | 6,689,387 |
| Peer occurrences beyond the first per pair | 539,719 | 857,027 |

**A source discrepancy** · Both replays reproduce the 2020 publication’s undergraduate column. At all levels the 2020 paper reports 5,832,358 unique peer pairs. The anonymous archive gives 5,832,360, agreeing with the 2021 paper’s restatement of the 2019 graph. The difference of 2 pairs remains unexplained. The original figure is preserved.

## How much co-enrollment would a frequency cutoff hide?

| People in common | Distinct class pairs | Sum of weights |
| --- | ---: | ---: |
| 1 | 94,409 | 94,409 |
| 2–4 | 21,175 | 51,560 |
| 5–9 | 3,292 | 20,819 |
| 10–19 | 1,149 | 14,904 |
| 20–49 | 456 | 13,091 |
| 50–99 | 81 | 5,044 |
| 100+ | 11 | 1,582 |

Of 14,802 undergraduate-group participants with at least two nodes, the following numbers have some or all of their pairs below each hypothetical cutoff. A person is counted once per column and cutoff. These are sensitivity diagnostics. No pair was discarded in either graph.

| Weight below | People with at least one such pair | People with every pair below |
| ---: | ---: | ---: |
| 2 | 13,567 | 357 |
| 5 | 14,481 | 2,434 |
| 10 | 14,703 | 4,457 |

## How many courses are linked to each person?

| Class nodes per person | People | Registrations | Within-person class pair occurrences |
| --- | ---: | ---: | ---: |
| 1–3 | 206 | 575 | 541 |
| 4–5 | 7,082 | 33,201 | 61,984 |
| 6–7 | 6,683 | 42,286 | 113,373 |
| 8+ | 840 | 6,962 | 25,511 |

Node counts include low-credit and co-meeting conventions. They cannot determine cognitive load, credit hours or time on campus.

## Why keep registrations from other levels?

1,062 class nodes serve both groups. They carry 34,946 registrations from the undergraduate group and 11,672 from other levels. Changing only the basis used to count class size changes how many students appear in large classes. The following table keeps the same undergraduate group throughout.

| Basis for at least 100 registrations | Classes | Registrations in group | People | In at least two |
| --- | ---: | ---: | ---: | ---: |
| Group alone | 132 | 28,826 | 12,594 | 8,939 |
| All levels | 148 | 29,801 | 12,735 | 9,278 |
| Difference | 16 | 975 | 141 | 339 |

The threshold is descriptive, matching published size bands. The difference does not measure room shortages. Class counts cannot establish simultaneous attendance or room capacity.

## Limits of a before-and-after comparison

The follow-up paper’s Fall 2020 in-person network covers 11,674 Ithaca students at all levels, 1,735 class nodes and 30,637 registrations. This excludes students without in-person classes. The authors explicitly could not link students across years. In the preprint metadata they state that they lacked permission to release Fall 2020 enrollment data. This review uses only the published 2020 aggregates. No across-year difference counts people losing or regaining their schedules. Both terms are excluded from independent acceptance.

## Public sources

- Weeden and Cornwell, 2020. [OSF data component](https://doi.org/10.17605/OSF.IO/GPJBY) and [parent project](https://doi.org/10.17605/OSF.IO/6KUET). [Component metadata](https://api.osf.io/v2/nodes/gpjby/) identifies [CC0 1.0](https://api.osf.io/v2/licenses/563c1cf88c5e4a3877f9e96c/) for the data component. Each publication has its own terms.
- [One-page codebook](https://osf.io/download/vzefs/) and [anonymous archive metadata](https://api.osf.io/v2/files/5ed95608fabc45008e63ab12/). [Local reference manifest](references.json) records file checksums, scopes and dates.
- Weeden and Cornwell, [2020 article](https://doi.org/10.15195/v7.a9). [Published PDF](https://sociologicalscience.com/article/176518.pdf), data definitions and Tables 1 and 2 on pp. 226 and 229.
- Weeden, Cornwell and Park, [2021 article](https://doi.org/10.15195/v8.a4). [Published PDF](https://sociologicalscience.com/article/176542.pdf), Table 1 on p. 78 and notes 1 and 5 on p. 81. [Data availability statement](https://api.osf.io/v2/preprints/r3fht/) and [Cornell account](https://sociology.cornell.edu/news/pandemic-reshaped-small-world-campus-networks).

## Reproduction

The default check validates [aggregate margins](summary.json), published comparisons and fixed digests without contacting OSF. The optional replay reads the 2,788,834-byte public archive into memory. It verifies SHA-256 before parsing, discards broad field labels after checking the schema and keeps no original identifiers in the analysis output. One implementation uses weighted pairs and blocked bit sets. The second uses a SQLite join in memory, independent size thresholds and set unions. Neither exports rows, edge lists, person-level schedules or course-to-person maps. No enrichment or record linkage is attempted.

~~~sh
python -B -S -m unittest university.provenance.cornell_enrollment.test_review
python -B -S -m university.provenance.cornell_enrollment --out output/dec27/provenance/cornell
python -B -S -m university.provenance.cornell_enrollment --replay
~~~
