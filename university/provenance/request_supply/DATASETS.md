# Can open datasets connect demand to teaching supply?

Checked 2026-12-29. **15 metadata records individually assessed.** None of these descriptions established a complete original request population for a target campus with same-term permissions, seat pools, faculty and rooms. This search contributes no campus-level acceptance observations.

## Candidate records

We selected examples with apparent links to original course choices, real enrollment, teaching supply or a named target. We evaluated the descriptions and checked the unit of observation. The links identify the data publisher. No linked data files were opened.

| Published record | Search groups | What the description establishes and leaves open |
| --- | --- | --- |
| [UC Irvine STEM](https://doi.org/10.7280/d11m5q) | enroll | Observation of introductory lectures, subsequent enrollments and grades. Multiple observed courses per student are possible. No full request history is established. |
| [Harvard business course draft](https://doi.org/10.3886/e112547) | allocation | Replication material for a business-school mechanism. Harvard College undergraduate demand is outside the stated setting. |
| [Course requests and teacher assignments](https://doi.org/10.5281/zenodo.23169484) | original, assign, petition, choices, facilities, conflicts | An upper secondary school in Finland. One XML grouping variant removes 17 students with duplicate choice profiles. Both the population mismatch and the removal matter for a person-based audit. |
| [First-year course preferences](https://doi.org/10.7910/dvn/dsobop) | pref, ranked | A conjoint experiment on instructor characteristics. A stated preference task cannot establish the set of actual registration attempts. |
| [Lecturer assignment](https://doi.org/10.5281/zenodo.21483614) | pref | One term describes 25 lecturers, 153 classes, 13 courses and ten slots. Other cases are synthetic. No complete set of undergraduate requests is identified. |
| [Teaching links](https://doi.org/10.21227/ejj3-q949) | enroll | Ten years of enrollments and instructor-course links from 2014 to 2023. Target institution and rejected requests remain unverified. |
| [Co-enrollment density](https://doi.org/10.17632/5dss5fw6n9) | enroll | The description lists 72 groups of six analysis outputs. Those 432 files describe model results, with no demonstrated request ledger. |
| [Exam scheduling](https://doi.org/10.5281/zenodo.17129989) | original, bundles | The metadata describes enrollment relationships, exam duration and invigilation. This does not establish instructional time or rejected applications. |
| [Controlled scheduling collection](https://doi.org/10.57760/sciencedb.32845) | petition, facilities | Real, simulated and reduced data are described. Access requires a separate application and approval. No files were requested. |
| [Curriculum benchmarks](https://doi.org/10.17632/zcy6jk32k6) | assign, conflicts | Problem sizes range from 140 to 2,000 lectures. The description does not establish an intact target campus or original request population. |
| [Departmental recommendation](https://doi.org/10.57770/evvoyt) | ranked, choices | Historical grades and course choices support evaluation in one department. A recommendation accuracy score cannot verify complete timetables. |
| [Munich course choices](https://doi.org/10.17632/ynhxcw4c96) | ranked | A discrete choice experiment in a course during 2021–22. Neither the population nor the observation type matches this audit. |
| [MUCE scheduling and revisions](https://doi.org/10.5281/zenodo.23934347) | facilities, conflicts | A Tanzanian undergraduate timetable groups students into 100 cohorts. Six timetable versions may inform disruption research. The description does not establish requests for a target campus. |
| [Lancaster approximation](https://doi.org/10.17635/lancaster/researchdata/279) | facilities, conflicts | A year-long timetable was transformed to preserve anonymity. Neither the campus nor the representation matches the required original requests. |
| [Faculty matching](https://doi.org/10.5281/zenodo.20431702) | facilities | The description covers faculty-course links and a survey. It does not establish original requests by all undergraduates. |

## How much did the query return?

The [DataCite](https://api.datacite.org/dois) screen defined 18 query groups. Responses for 18 groups returned 2,307 rows on 38 pages with 2,229 distinct case-normalized DOI strings. Versions may have separate identifiers. Broad matches include irrelevant material. These counts measure retrieval only. They do not represent independent datasets or a systematic review of every record.

The grouped queries apply quoted phrases to titles or descriptions. Each response can contain up to 100 entries. The total column shows the range of reported query totals across pages. A dash means no response was retained. The broad pref query includes pre-registration outside higher education. Its reported total changed during pagination. Some pages were short, and the first attempt to fetch page 21 failed during the TLS handshake. The retry reported 1,528 total and returned zero rows on page 21, compared with 2,303 reported on page one. Tallying returned identifiers directly keeps these limitations visible.

| Group | Phrases | Pages | Reported total | Returned | Distinct DOI strings |
| --- | --- | ---: | ---: | ---: | ---: |
| original | course requests, course registration, registration attempts | 1 | 30 | 30 | 30 |
| seats | course waitlists, course waitlist, course shutouts, course rationing, course scarcity | 1 | 0 | 0 | 0 |
| allocation | course allocation, course bidding, class allocation, course lottery | 1 | 19 | 19 | 19 |
| pref | course preferences, course preference, pre-registration, course choice | 21 | 1528–2303 | 1968 | 1967 |
| assign | student sectioning, course assignment, section assignment, student timetabling | 1 | 41 | 41 | 41 |
| enroll | co-enrollment, coenrollment, course enrollments, course enrollment data, enrollment network | 1 | 10 | 10 | 10 |
| unmet | unmet course, unmet demand for courses, course availability, classes fill up, course demand | 1 | 12 | 12 | 12 |
| petition | class registration, university course enrollment, course scheduling, registration logs | 1 | 22 | 22 | 22 |
| ranked | course preferences, course preference, course choice, preregistration choices | 1 | 61 | 61 | 61 |
| denied | course denial, registration denial, course rejection, closed sections, course rationing, course lottery | 1 | 15 | 15 | 15 |
| lists | course waiting list, course wait list, class waitlist, class wait list, waitlisted students | 1 | 3 | 3 | 3 |
| choices | student course selection, course selections, course requests, registrar records, enrollment requests | 1 | 19 | 19 | 19 |
| events | enrollment attempts, enrollment transactions, add/drop data, registration transactions, student enrollment records | 1 | 11 | 11 | 11 |
| facilities | university course timetabling, university course scheduling, student class allocation, course matching | 1 | 12 | 12 | 12 |
| pairs | co-enrollment network, co-enrolment network, co-registration network, class enrollment data, student course enrollments | 1 | 0 | 0 | 0 |
| conflicts | course scheduling conflicts, course conflicts, course timetabling, student schedules, course conflict matrix | 1 | 40 | 40 | 40 |
| distribution | course demand estimation, course-level enrollment, course level enrollment, seat allocation, course choice data | 1 | 35 | 35 | 35 |
| bundles | course bundles, class preferences, course registration data, student-course assignments, section preferences | 1 | 9 | 9 | 9 |

## Reproduction

The offline check validates the [page summary](datacite.json), fingerprints and DOI-to-query links. The network command stores only selected metadata fields in a local directory. Reusing the same directory resumes missing pages. Keep this directory outside the release. The comparison checks row counts, source queries and hashes of sorted DOI identifiers. Live indexes can change. A different run requires a fresh review. The program does not update the archival claims.

~~~sh
python -m university.provenance.request_supply.dataset_review
python -m pytest -q university/provenance/request_supply/test_dataset_review.py
python -m university.provenance.request_supply.metadata --out tmp/local-datacite
python -m university.provenance.request_supply.dataset_review --compare tmp/local-datacite
~~~

[Campus-by-campus source review](README.md)
