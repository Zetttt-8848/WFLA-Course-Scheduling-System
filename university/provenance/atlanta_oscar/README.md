# Georgia Tech · Fall 2026 Mathematics registration evidence

数学系本科目录交集有 41 门课。两轮公开登记表核对均覆盖这批课，原 400 个班号全部匹配，另有 5 个。共 405 个班号中，382 个标为 Atlanta。原 291 个可按班号解析的联选组件中，106 个与登记系统的 Lecture 或 Studio 字段相反。两套角色保留各自含义，零学分组件也不能删除。没有真实个人申请、名单或完整席位记录，全校结果仍无法验证。

**Scope.** The [department list](https://math.gatech.edu/undergraduate/class-schedule-fall-2026) contains 438 rows. The [original comparison](../../policies/ATLANTA.md) found 400 with a [catalog number listed for undergraduates](https://catalog.gatech.edu/courses-undergrad/math/). Every one of those 41 distinct numbers was requested from the [public legacy course lists](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=2551&schd_in=%25&subj_in=MATH&term_in=202608). This excludes course numbers missing from the department file and those without a match in that catalog. A catalog match establishes neither undergraduate-only content nor access to a particular section.

The first pass ran from 2026-12-27T13:14:16+00:00 to 2026-12-27T13:23:09+00:00. The second ran from 2026-12-27T13:24:41+00:00 to 2026-12-27T13:30:29+00:00. 41 of 41 courses returned identical page bytes on both reads. Agreement over minutes cannot establish the age of the original data. The [registrar](https://registrar.gatech.edu/academic-scheduling/schedule-of-classes) directs users to the [current class search](https://registration.banner.gatech.edu/StudentRegistrationSsb/ssb/term/termSelection?mode=search). Treat the legacy pages as historical observations.

## Accounting

| Quantity | Count | Interpretation |
|---|---:|---|
| Public CRNs | 405 | One per term registration identifier |
| Atlanta | 382 | Legacy campus field |
| Lorraine undergraduate programs | 12 | Kept apart from Atlanta |
| Video | 7 | No campus access assumed |
| Other study abroad | 4 | Includes two Barcelona rows |
| Credit field equal to zero | 231 | Includes companions that can be required |
| Meeting rows | 442 | 405 first rows, 36 Common Exam rows, one extra studio |

Every meeting row gives August 24 through December 17, 2026. This term envelope cannot establish active dates, holidays, actual exams or attendance. Registration spans April 13 through August 28 on 403 CRNs. Two state that dates are unavailable. [MATH 1499 R](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1499&schd_in=%25&subj_in=MATH&term_in=202608) 92839 has a second studio row on Thursday 08:25–09:15 in addition to Tuesday 11:00–11:50. The 15 Friday 17:00–18:15 and 21 Wednesday 18:30–19:45 Common Exam rows are assessment windows. All 36 have unresolved rooms. No weekly recurrence is imputed.

### Five CRNs outside the frozen department extract

| Public course | CRN | Section | Campus field | Printed clock |
|---|---|---|---|---|
| [MATH 1552](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1552&schd_in=%25&subj_in=MATH&term_in=202608) | 87940 | R | lorraine_ug | MW 15:30–16:45 |
| [MATH 1552](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1552&schd_in=%25&subj_in=MATH&term_in=202608) | 87941 | R1 | lorraine_ug | TR 13:00–13:50 |
| [MATH 2106](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=2106&schd_in=%25&subj_in=MATH&term_in=202608) | 93445 | PGP | atlanta | TR 14:00–15:15 |
| [MATH 1554](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1554&schd_in=%25&subj_in=MATH&term_in=202608) | 95647 | PEP | atlanta | MWF 11:00–11:50 |
| [MATH 1554](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1554&schd_in=%25&subj_in=MATH&term_in=202608) | 95649 | PES | atlanta | TR 12:00–12:50 |

A listing difference alone does not establish which snapshot took precedence. Every additional CRN has an unknown room. None adds capacity to the original experiment.

## What a section label can hide

The [earlier parser](../../policies/atlanta.py) used the [departmental pairing rule](https://math.gatech.edu/node/99) to identify a common component and a numbered companion. The legacy Schedule Type is a different field.

| Compared field on matched CRNs | Agree | Differ | Other states |
|---|---:|---:|---|
| First weekday and clock | 388 | 1 | 2 department only, 9 unknown in both |
| First room after building aliases | 363 | 14 | 2 asterisk variants, 21 unknown in both |
| Role from section code vs Schedule Type | 185 | 106 | 12 unresolved, 97 outside parser classification |

- The role difference occurs on [1551](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1551&schd_in=%25&subj_in=MATH&term_in=202608) (31 CRNs), [1553](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1553&schd_in=%25&subj_in=MATH&term_in=202608) (59) and [2550](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=2550&schd_in=%25&subj_in=MATH&term_in=202608) (16). OSCAR calls 83 of these zero-credit lectures and 23 two-credit studios. Do not reverse a linked group's structure based solely on the displayed type.
- The [Honors guides](../atlanta_honors/README.md) identify 89441 as a lecture and 89442 as its studio. OSCAR reports the opposite types and assigns two credits to 89441 and zero to 89442. The guides and the registrar metadata can both be preserved without discarding either required component.
- [MATH 1553 J](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1553&schd_in=%25&subj_in=MATH&term_in=202608) 95137 has Monday, Wednesday and Friday in the department file and Monday and Wednesday on the legacy list. The 14:00–14:50 interval is unchanged.
- The 1113 and 1554 QHS rows have fixed times only in the department sheet. [The 1554 QH/QHS syllabus](https://syllabus.gatech.edu/sites/default/files/2026-04/Syllabus1554QH.pdf#page=3) specifies Monday and Wednesday 08:25–09:15 with recorded sessions and optional studio attendance. A TBA value cannot be treated as free.
- The [20 room aliases](places.json) were checked against the same byte fingerprints. Ten department Skiles 268 entries appear as ISyE Main 126. Four other CRNs differ by room. Two MATH 4107 rows support Engineering Science and Mechanics 202, consistent with the [separate syllabus check](../atlanta_bookings/README.md). Room service and capacity remain unresolved.

## Eligibility evidence and credit limit

All 405 rows have an undergraduate entry in the general Levels field. 16 also match a graduate-only phrase. [MATH 4107](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=4107&schd_in=%25&subj_in=MATH&term_in=202608) 95000 CG directs undergraduates to CU, and 95001 CU directs graduates to CG. The [MATH 4801 syllabus](https://syllabus.gatech.edu/sites/default/files/2026-08/4801_Syllabus%20%281%29.pdf#page=1) identifies section UG as undergraduate. The [course list](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=4801&schd_in=%25&subj_in=MATH&term_in=202608) gives CRN 90787. A last-letter test would misclassify it.

Phrase matches identify issues to review. Seven rows include an Honors-only phrase. Explore reservations occur on [1554](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=1554&schd_in=%25&subj_in=MATH&term_in=202608) 86065 and [2552](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=2552&schd_in=%25&subj_in=MATH&term_in=202608) 86010. High-school distance restrictions are explicit in 1554 QH and QHS. No numerical inventory or current access right follows. Two publicly linked seat-detail examples, 86565 and 89456, returned HTTP 404 on December 27. No conclusions about untested detail links follow.

The [Fall 2551 notes](https://oscar.gatech.edu/bprod/bwckctlg.p_disp_listcrse?crse_in=2551&schd_in=%25&subj_in=MATH&term_in=202608) specify a four-credit registration cap for undergraduates in Phase I across MATH 1113, 1550, 1551, 1552, 1553, 1554, 1555, 1564, 1711, 1712, 2550, 2551, 2552, 2561, 2562. The explicit 1551 and 1554 combination is an exception. The restriction lifts after all time tickets are open in Phase II. No release clock is inferred. A conservative phrase check finds 189 CRNs matching the list, limit, exception and release language together.

The [credit checker](rules.py) reads only a supplied complete registration set. It keeps zero-credit components, refuses duplicate identifiers and leaves ambiguous transitions or unsupported rules undetermined. It does not decide section admission, waitlist treatment, linked completeness or degree progress.

## Reproduce

The [course ledger](ledger.json) contains two retrieval timestamps and response and normalized digests per [course URL](design.json), field groups indexed by CRN, and changes against the [department snapshot](../../policies/atlanta-fall/academics.json). The offline check reconstructs both passes and validates course IDs, counts, field coverage and all normalized digests. It cannot reconstruct the original page bytes. Source note flags come from [explicit patterns](public.py). Dates are local academic dates and R denotes Thursday.

```sh
python -m unittest university.provenance.atlanta_oscar.test_review
python -m university.provenance.atlanta_oscar --out output/dec27/provenance/gt_oscar
python -m university.provenance.atlanta_oscar.fetch tmp/gt_oscar_fresh --extended
python -m university.provenance.atlanta_oscar --cache tmp/gt_oscar_fresh
python -m university.provenance.atlanta_oscar.places
```

Only the last three commands involve fresh records. Use a new local folder or resume a partial read. The weekly AV data are separate. These scripts access public lists only and skip instructor columns. They check site rules, wait at least six seconds between calls, and reject redirected or changed pages. The place checker additionally requires byte-identical sources. See [Georgia Tech privacy information](https://www.gatech.edu/privacy). No page text, personnel list, credentials, individual records or original PDFs are distributed. No redistribution license for source pages is assumed.
