# What does a three-unit course mean on the calendar?

[21 course links](courses.csv) · [26 semester comparisons](semesters.csv) · [Source log](example_checks.json) · [Summary](summary.json) · [Earlier directory](../reach15/README.md)

A fourth-year line in USC’s [Architecture and Inventive Technologies BS example](https://arch.usc.edu/bachelor-of-science-in-architecture-and-inventive-technologies) assigns **3 units** to ARCH 521. The School of Architecture’s own [linked course entry](https://arch.usc.edu/courses/521-health-and-the-designed-environment-landscape-place-and-architecture) lists **4** in its published course index. The first figure reconciles with the sample’s 14-unit semester heading. Replacing it with the second would give 15. Neither resolves what an undergraduate may enroll in for credit. The USC Catalogue takes precedence over the school example.

The observations are limited to three undergraduate degree examples and a public course display. They cannot establish personal workload, class attendance, available seats or a university-wide scheduling result. The underlying [release 15 observations](../reach15/README.md) remain unchanged.

## How two letters change the comparison

The study checks each of the 21 links in the standard 128-unit example. One comparison uses the printed number next to the link. A second uses the number in the course index at the link’s exact path. Both comparisons require all letters, ignoring capitalization. The two changed suffixes and the one credit difference remain visible.

| Position in the sample | Printed number | School index | Fall 2026 using the printed number | Fall 2026 using the index number |
|---|---|---|---|---|
| Year 1, semester 1 | 102A | [102al](https://arch.usc.edu/courses/102al-architectural-design-i) | Section 11200 | No exact match |
| Year 1, semester 2 | 102B | [102bl](https://arch.usc.edu/courses/102bl-architectural-design-i) | No exact match | No exact match |
| Year 4, semester 1 | 521, 3 units | [521, 4 units](https://arch.usc.edu/courses/521-health-and-the-designed-environment-landscape-place-and-architecture) | No exact match | No exact match |
| All 21 linked lines | | | **8 exact matches** | **7 exact matches** |

The seven common matches refer to the same sections. The school’s printed 105AL also stays distinct from the 105A heading in the [fall display](https://classes.usc.edu/term/20263/program/ARCH/school/ARCH). An unmatched number does not prove that the course was unavailable.

In the [school index observations](observations.json), nine linked entries have one or more season labels. For example, 470A is tagged fall and 470B spring. Entry 229 contains a blank label. The other eleven have no usable label. A course tag alone cannot date a numbered semester in a sample plan, establish a specific year’s offerings or show that a student attended.

## From a class listing to a teaching question

The [archived fall display](../../../policies/usc-fall/ARCH_ARCH.json) gives a weekly pattern for each of the eight printed-number matches. The lengths below include any unknown breaks within a displayed interval. The rows span different stages of the degree and must never be combined as one person’s week.

| Printed course | Section | Time shown | Minutes inside displayed windows each week | Format shown |
|---|---|---|---:|---|
| 102A | 11200 | Mon and Thu, 2:00–5:50 pm | 460 | Lecture/lab |
| 104 | 11211 | Tue, 9:00–11:50 am | 170 | Lecture |
| 218 | 11390 | Fri, 9:00–11:50 am | 170 | Lecture |
| 219 | 11391 | Mon and Wed, 2:00–5:50 pm | 460 | Lecture/lab |
| 318 | 11392 | Thu, 9:00–11:50 am | 170 | Lecture |
| 319 | 11393 | Mon and Wed, 9:00 am–12:50 pm | 460 | Lecture/lab |
| 470A | 11385 | Mon, 1:00–1:50 pm | 50 | Lecture |
| 588 | 11353 | Mon, 10:00 am–12:50 pm | 170 | Lecture/lab |

USC’s [section scheduling guidance](https://arr.usc.edu/section-scheduling/) gives 2:00–4:50 pm as an example of its rule for long classes meeting once a week. Four displayed sections have the same 170-minute span and begin before 2 pm. The checker flags those four for a registrar review. Their session details, rooms, exceptions and the applicability of the standard blocks are unresolved. No row is assigned a violation or a compliance result. The example also leaves a [conditional ten-minute gap](../reach15/fall.md) between 588 and 470A on Monday. The graduate-course condition for 588 remains separate.

## Planning references and actual effort

The [USC Contact Hour Policy](https://arr.usc.edu/wp-content/uploads/USC-ContactHourPolicy.pdf), points 1 and 3–6, and the [Registrar’s reference](https://arr.usc.edu/wp-content/uploads/2025/11/USC-ContactHoursReference.pdf), page 1, distinguish contact time from other study. The comparison assumes the standard 15-week duration only for the marked reference columns.

- A contact hour is 50 minutes. The general unit basis is 50 minutes per week and 750 minutes per semester per unit. A three-unit lecture supplies a useful example. Its reference is 150 minutes of contact and six hours of other work weekly. A 170-minute listing cannot establish how many minutes were taught.
- Four-unit courses can have reduced contact time only under the school’s review conditions. The lower reference of 150 minutes requires an academic justification. No such authorization is assumed in the table.
- USC treats labs and studios separately. A mixed lecture/lab label cannot reveal the split. Its outside-work field stays empty. The comparison makes no assumptions about when assignments are due.
- For each of [three undergraduate samples](../reach15/college.md), the semester table multiplies published units and the minimum and maximum listed amounts separately by the policy’s three-hour reference. The results are nominal weekly workload references under the 15-week convention. They are unsuitable for measuring the actual clock time, intensity or homework of a student. The two one-unit inconsistencies and the one elective interval remain intact.

## Reproduce the comparison

Run from the repository root with Python 3.11 or later. The first two commands use only local public observations. The third writes copies of the three reports into a new directory.

```console
python -m university.catalogs.pathways.usc_arch_load
python -m unittest -v university.catalogs.pathways.usc_arch_load.test_load
python -m university.catalogs.pathways.usc_arch_load --out output/review-school-load
```

An optional source check reads only the public URLs selected for this study. Use `--online program` for the school page, `--online examples` for the eight sample links, `--online policies` for the two policy PDFs and the scheduling page, or `--online all` for all three groups. No credentials are used or redirects followed. A changed document requires a new review. The review never modifies the source snapshots.

On 2026-12-27 the [school page](https://arch.usc.edu/bachelor-of-science-in-architecture-and-inventive-technologies) and eight directly checked examples returned the same 194-entry course index. The [reader](index.py) verifies the original degree object and the shared array separately after the five Angular entity substitutions. It maps the 21 selected paths only. HTTP 200 in [the direct checks](example_checks.json) confirms the HTML response, the shared array and an exact path entry. It cannot verify a rendered detail page. Only the eight original example URLs were requested separately. The 13 other rows have no direct HTTP status.

The [comparison](pressure.py) joins these observations to the school’s 2026 fall display archived on 2026-12-20. The [audit](audit.py) reconstructs the times independently from that archive, checks numbered semesters against the earlier CSV and rejects invented permissions or workloads. It uses the same observations and supplies no new institutional validation. Blank CSV fields mean unobserved or inapplicable. The repository contains selected facts, links, digests and replay code. No source HTML, syllabi, school imagery, registration accounts or personal records accompany this study.
