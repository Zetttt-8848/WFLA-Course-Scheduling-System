# Ten minutes each way

[Two undergraduate plans](sample_lines.csv) · [Published sections](fall_sections.csv) · [Conditional checks](conditions.csv) · [Reproducible review](review.json)

The [Bachelor of Architecture](https://arch.usc.edu/bachelor-of-architecture) and [Architectural Studies BS](https://arch.usc.edu/bachelor-of-science-architectural-studies) examples at USC list ARCH 215 and ARCH 313 together in the first semester of year three. The school does not assign a season to that column. We checked the numbers separately against the [fall 2026 schedule](https://classes.usc.edu/term/20263/program/ARCH/school/ARCH).

If a student attends both lectures that week, the two classes meet in **opposite orders**. The display leaves ten minutes for each trip. Room locations and actual travel times are unknown.

![On Tuesday, ARCH 313 runs before ARCH 215. Thursday reverses their order. Each lecture lasts 80 minutes with a ten-minute gap.](changeovers.svg)

| Day | 9:30–10:50 am | 11:00 am–12:20 pm | Interval |
|---|---|---|---:|
| Tuesday | [ARCH 313](https://arch.usc.edu/courses/313-design-of-building-structures) · 11224 | [ARCH 215](https://arch.usc.edu/courses/215-design-for-the-thermal-and-atmospheric-environment) · 11215 | 10 min |
| Thursday | ARCH 215 · 11215 | ARCH 313 · 11224 | 10 min |

These are the same two lecture sections in both degree examples. The study does not count them as four sections or infer a student count. Both display a clearance symbol. The [Registrar](https://arr.usc.edu/registration-services/) explains departmental clearance for D sections. The [registration guide](https://arr.usc.edu/web-registration/) distinguishes clearance from completed registration. This archive contains neither individual approval nor enrollment. The time windows are public listings. They cannot establish the teaching weeks, whether classrooms change across days or a person’s workload.

## Can moving one course later help?

Suppose the days, order and class lengths stay fixed. Each course can start earlier or later by the same amount on both days. Write δ for how many minutes later ARCH 215 moves relative to ARCH 313. Tuesday gains δ minutes while Thursday loses δ. The sum stays **20 minutes**.

Let T and H be the required minutes between the two classes on Tuesday and Thursday, respectively. Each can include travel and extra delay at the end of the first class. Both gaps have to cover those requirements.

```text
Tuesday      10 + δ ≥ T
Thursday     10 − δ ≥ H
Together     T − 10 ≤ δ ≤ 10 − H
```

If T + H exceeds 20, no such uniform shift can fix both gaps. The argument is a necessary condition for this restricted type of adjustment. It does not rule out different sections, different days or other repairs. An interval that survives the check still requires the university’s [scheduling rules](https://arr.usc.edu/section-scheduling/), approved rooms, teaching availability and all other courses.

| Assumed Tuesday trip | Assumed Thursday trip | Delay on Tuesday | What the two inequalities show |
|---:|---:|---:|---|
| 5 min | 5 min | 0 min | Five minutes remain on each day at the displayed times. |
| 10 min | 10 min | 0 min | Only a relative shift of zero remains. There is no spare time. |
| 10 min | 10 min | 1 min | The combined requirement exceeds the available interval by one minute. |
| 15 min | 5 min | 0 min | The relative shift would have to be exactly five minutes. Whether moving a class is permitted remains unknown. |
| 15 min | 15 min | 0 min | The combined deficit is ten minutes. |

All five examples assume no Thursday delay. These are hypothetical directional requirements. No official travel minimum, route length or incident frequency is inferred. An unexpected delay to one class can matter even when average weekly teaching minutes barely change.

## Which evidence is still missing?

The examples agree on three course numbers, but they describe different semesters overall. The table compares printed units in year three, semester one. It makes no assumption that either degree assigns this position to fall.

| Degree example | Units in 215, 313 and 314 | Other printed units | Sum | Heading |
|---|---:|---:|---:|---:|
| Bachelor of Architecture | 9 | 6 | 15 | 15 |
| Architectural Studies BS | 9 | 5 | 14 | 15 |

For [ARCH 314](https://arch.usc.edu/courses/314-history-of-architecture-contemporary-issues), the [archived display](../../../../policies/usc-fall/ARCH_ARCH.json) contains a lecture and four discussions with undetermined times. USC’s [registration guide, pp. 1–2](https://academicprograms.usc.edu/wp-content/uploads/2025/08/AEA-Navigation-Guides-Course-Types.pdf) calls for one section of each listed type and a check for linked sections. The discussions stay in the evidence table. Their times and the permitted combinations are unknown. A zero-unit row can still occupy a student’s time.

The BArch example lists 302AL. A heading with the shorter number 302A does not establish an exact match. The Architectural Studies example lists 370 and WRIT 340. The latter is outside the architecture listing. The [semester total](../../reach15/college.md) in that BS example remains one unit above the sum of the course lines. The two-degree comparison offers no full-schedule feasibility rate.

## Scope and independent checks

The [source ledger](line_facts.json) preserves the 40 unit-bearing BArch lines and 34 Architectural Studies lines across all 18 numbered semesters. It retains alternatives, varying unit amounts and lines outside the scope of the school’s course links. The [reader](evidence.py) verifies both school page objects and the shared course index against the earlier digests, then matches course links by path. It compares names after ignoring case, punctuation and spacing. A course tag never converts an ordinal semester to fall or spring.

The [screen](windows.py) joins the complete lines to the fall display by exact printed number, retaining suffixes. A pair enters the timing comparison only if the two lines share a degree and semester, the named courses and units match the index, and each has one timed undergraduate-numbered section with matching units. This narrower timing comparison answers a question about visible weekly order. It never reduces the denominator of a university test. Every other line keeps its reason for being outside the comparison. The [section table](fall_sections.csv) shows each matched section once.

Of 74 lines, 46 have public school course links. Twelve lines have an exact number in the fall listing. The records contain 12 distinct section numbers across those lines, including the four discussions. Seven lines meet all the timing screen’s criteria. They form four within-semester pairs. Two have opposite orders and refer to the same two sections. The two other pairs share no weekday.

The scope excludes a non-school target for 105BL in the BArch page. Its printed number is retained and the target was never opened. BArch 501 points to a path missing from the index. A spelling difference in the BArch 315 title and the abbreviated BS titles for 470A and 470B also remain flagged. The checker never replaces the school’s path with a guessed URL.

The [sensitivity table](conditions.csv) uses all pairs of 0, 5, 10, 15 and 20 minutes in the two directions. For each pair it tests zero delay and one- or five-minute delays on Tuesday, Thursday and both days. This gives 175 conditional comparisons for the same two sections. Signed margins show minutes left at the published times. A negative value means a shortfall. When the lower bound exceeds the upper bound, the allowable interval is empty. Blank approval, recovery, travel and school-score fields are unknown.

The [audit](audit.py) independently reads the two weekly time strings and enumerates every integer relative shift from −10 to +10 minutes. An adjustment outside that interval already crosses a class boundary with zero travel. The [tests](test_studio.py) extend the check to every minute from 0 through 20 and independently vary each delay over 0, 1 and 5 minutes. The inputs are the same public observations, so this is a check of arithmetic and attribution. It supplies no independent campus data.

## What if the two sources use different suffix conventions?

A USC [catalog field guide, p. 3](https://itservices.usc.edu/files/2013/11/2.RNR_.D.CATALOG_20120627.pdf#page=3) revised in July 2011 distinguishes course-series letters from attributes such as L and g. That instruction applies to a historical ID field. It cannot prove that the 2026 fall display and the architecture school use the same convention.

The [separate cross-check](historical_sensitivity.csv) combines the 46 linked lines above with the [21 previously reviewed links](../courses.csv) from the Architecture and Inventive Technologies BS. For each number, [the comparison](legacy.py) tests a spelling that retains the series letter and removes only a final L or g. The results count lines with a matching heading, including repeated numbers across degrees.

| Sample | Linked lines | Exact printed number | Historical-style candidate |
|---|---:|---:|---:|
| Bachelor of Architecture | 25 | 6 | 13 |
| Architectural Studies BS | 21 | 6 | 10 |
| Architecture and Inventive Technologies BS | 21 | 8 | 9 |

Twelve additional lines would have a match under this spelling convention. For example, 302AL would point to 302A. No candidate is credited to the present-day match count, the course-pair screen or a registration. Equivalence remains unverified.

## Replay

Use Python 3.11 or later from the repository root.

```console
python -m university.catalogs.pathways.usc_arch_load.studio
python -m unittest university.catalogs.pathways.usc_arch_load.studio.test_studio
python -m university.catalogs.pathways.usc_arch_load.studio --out output/review-architecture-changeovers
```

The commands above use the saved public facts and the fall archive. The last command needs a new folder name. To compare the original two school pages again, add `--online` to the first command. The reader follows no course sublinks, requests no credentials and sends no local records. The course index, labels and official schedules can change. New versions require a fresh review.

[Other USC program and course checks](../README.md) · [How the degree totals were reconstructed](../../reach15/README.md)
