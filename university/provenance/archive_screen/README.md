# Which enrollment archives can support a timetable audit?

本轮沿用项目的 41 所学校名单。康奈尔有可复核的脱敏登记档案，另 40 校经过相同的公开检索。这里保留学校、覆盖人群和授权依据。仍未核实任何一校有可供本项目使用的全量本科原始需求档案。研究者取得数据、论文开放阅读、院系能看内部报表、项目可下载逐人登记记录，分别判断。

As of 2026-12-27, we verified one [public enrollment graph](../cornell_enrollment/). In the Cornell release, the undergraduate-coded group includes 14,811 people, 4,209 class nodes and 83,024 registrations. That group includes pre-baccalaureate continuing education. The [Ithaca timetable](../cornell_clocks/) is separate. None of the screened sources verifies a university-wide file of initial requests available to this project. No school-level acceptance rate follows from this review.

## What the published figures do establish

### Harvard · Validate overlap before combining histories

The earlier FAS extract, 2004-spring to 2014-fall, has 790,322 student enrollment entries. The later extract, 2014-spring to 2019-fall, has 447,891. Spring and Fall 2014 occur in both. The following checks count courses in those two overlapping terms. The union counts each common course once.

| 2014 comparison | Earlier system | Later system | In both | In one only | Union |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 3,407 | 4,047 | 2,766 | 1,922 | 4,688 |
| After cleaning | 2,113 | 2,154 | 1,611 | 1,045 | 2,656 |

The thesis retained electronic records for duplicate course instances and ultimately reported 69,931 student records across years. Neither summing the enrollment extracts nor subtracting their overlapping course count gives unique applicants.

### UC Irvine · A cohort constraint with independent checks

A first-year biological sciences study reported 388 EASE students spread over 16 cohorts. Table 1 adds 519 other students, giving 907. Their participation percentage computed to one decimal place is 42.8%, compared with 42.7% in the prose. The publication appeared in 2019. The cohort year remains unverified here.

If every participating student belonged to exactly one cohort, at least one group had **25 or more members**. At least **4,512 distinct student pairs** shared a cohort. Balancing group sizes minimizes the sum of within-group pair counts. Moving one person from a larger group to one at least two smaller decreases that sum. The balanced sizes here are 12 groups of 24 and four of 25. These are conditional bounds on membership. A pair may share multiple classes and has no established time conflict.

The historical program coordinated lectures and discussions and included a 50-minute weekly seminar. The current school page states a maximum of 30 per group and priority in biology and chemistry. The registrar separately requires linked class components to be enrolled within a single session. Program grouping, component validity and seat priority need separate checks. We do not impose today’s cap on the historical groups.

### Michigan and Berkeley · Check the unit of observation

- Michigan reported 127,163,500 student pairs among 57,752 people across first-term cohorts in 2006–2013. A simple undirected graph on this many people admits up to 1,667,617,876 pairs. The reported edges are shared-class relationships. Scheduling collisions concern courses meeting at incompatible times.
- The Berkeley study spans 23 terms including summer from fall 2008 to spring 2016. It covers 2,129,810 registrations by 124,203 undergraduates in 163 programs. The analysis moves from 7,997 to 4,349 course IDs, removing 3,648. Enrollment histories require permission. The [later transaction audit](../berkeley_events/) has different dates and units.

## Evidence tied to an institution

**Cornell University** · 2019-fall. CC0 registration edges represent realized choices. Level zero includes pre-baccalaureate continuing education. Cross-listed and co-meeting sections can be combined. No safe public crosswalk to the roster or original request list. [Weeden and Cornwell · OSF data release](https://doi.org/10.17605/OSF.IO/GPJBY)

**Georgia Institute of Technology** · 2019-fall. The registered-student inputs included classes and their meeting days, times and locations. The accessible preview does not establish a campus-specific undergraduate subset or release permission for the records. [Wu et al. · Georgia Tech · Fall 2019](https://www.sciencedirect.com/science/article/abs/pii/S0038012124000302)

**Harvard University** · 2004-spring to 2019-fall. FAS system versions overlap in Spring and Fall 2014. Course records use the electronic version when both were available. Final student records are aggregated across years. Detailed input rows remain unverified here. [Lee · Harvard College thesis · 2020](https://dash.harvard.edu/bitstreams/865b58f8-a36d-4874-97e4-2fd7342e7340/download)

**University of Michigan - Ann Arbor** · first-term cohorts 2006–2013. The study names Michigan and describes 18 schools. It reports undirected student pairs sharing a class over the observation period. Ann Arbor-only coverage and simultaneous meeting times are unverified. The thesis is public. No reusable student archive was established. [Epker · Michigan thesis · 2015](https://deepblue.lib.umich.edu/bitstream/2027.42/112114/1/karepker.pdf)

**University of California - Berkeley** · 2008-fall to 2016-spring. The registrar restricts the underlying student histories. The analysis includes graduate courses taken by undergraduates and filters nonlecture and low-enrollment offerings. Rare course removal would invalidate a full demand denominator. [Pardos and Nam · Berkeley · 2020](https://doi.org/10.1371/journal.pone.0233207)

**University of California - Berkeley** · 2016-fall to 2022-spring. The records were privately held. Published margins and notebooks permit filter checks. Their date range differs from a related 2023 paper. A transaction, swap, drop and failed attempt each require their own unit. [Borchers, Xu and Pardos · Berkeley · 2024](https://www.educationaldatamining.org/edm2024/proceedings/2024.EDM-short-papers.41/)

**University of California - Irvine** · 2019 publication, cohort year unverified. First-year biological sciences. Members of a group shared lectures and discussions in biology and chemistry. A majority shared five courses. The seminar was weekly. Current priority and size rules are a separate observation. [Solanki et al. · UC Irvine · 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6430422/) · [UC Irvine · EASE initiative](https://undergraduate.bio.uci.edu/get-involved/ease-initiative/) · [UC Irvine · Registrar](https://reg.uci.edu/enrollment/course_enrollment/co-classes.html)

**Dartmouth College** · 2026–27 guide and 2024 thesis. Reports of courses or sections above the cap go to chairs and administrators before students view schedules. Departments can add capacity at that point. The office excludes student research projects from its own data services. The undergraduate thesis abstract describes assignment work without releasing request records. [Dartmouth · 2026–27 registrar’s guide](https://registrar.dartmouth.edu/sites/registrar/files/2026-08/faculty_guide_0.pdf) · [Gao · Dartmouth College thesis · 2024](https://digitalcommons.dartmouth.edu/cs_senior_theses/30/)

## Cases excluded from campus counts

**File contents unverified** · Fall 2016 and Fall 2017 entering groups. A private U.S. institution is described without a campus name in the methods. The host project alone does not establish attribution. ICPSR metadata say public and CC BY 4.0. The file inventory could not be confirmed. The consideration set combines pre-enrollment views with courses entered without prior views. Later drops are unavailable. [Chaturapruek et al. · 2021](https://journals.sagepub.com/doi/10.1177/2332858421991148) · [R. F. Kizilcec · ICPSR 130406](https://www.icpsr.umich.edu/sites/icpsr/view/studies/130406/versions/V1) · [DataCite · versioned record](https://api.datacite.org/dois/10.3886/E130406V1) · [Stanford Pathways · updated 2023](https://pathways.stanford.edu/project/carta-course-consideration/)

**Simulation** · 2025 publication. The original records require institutional permission. The public archive uses a simulated model for reproduction. Do not attach it to a university. [PNAS Nexus · 2025](https://academic.oup.com/pnasnexus/article/4/10/pgaf210/8194609)

**Campus unnamed** · 2015–2020. The institution is unnamed. The study covers full-time students with completed courses and valid grades. Its proposed network filters out additional students, and initial unsuccessful requests remain unknown. [Li and Yu · LAK workshop · 2021](https://renzheyu.com/papers/LAK2021_WS.pdf)

**Other population** · 2015 citation. The UC Irvine repository hosts data on seven Open University modules. Hosting does not locate students at Irvine. [UCI Machine Learning Repository · OULAD](https://archive.ics.uci.edu/dataset/349/open%2Buniversity%2Blearning%2Banalytics%2Bdataset)

**Other population** · 2012–13. The joint release describes open online classes. Neither university’s residential undergraduate demand is identified. [Harvard and MIT · edX release](https://news.harvard.edu/gazette/story/newsplus/harvard-and-mit-release-de-identified-learning-data-from-open-online-courses/)

**Simulation** · 2021-spring calibration. Dartmouth enrollment totals inform a simulation of random students. Its simulated bids and assignments cannot be used as observed requests. [Dartmouth · course election simulation](https://bpb-us-e1.wpmucdn.com/journeys.dartmouth.edu/dist/0/8504/files/2023/05/Math_30_Project.pdf)

The Carta study covers 3,336 students admitted in two entering groups. It reports about 9 courses considered on average and a median of 3 ultimately enrolled out of a pool of 531. A mean minus a median has no interpretation as an average rejection count. The pool itself is conditioned on some first-year enrollment.

## Campus screen

We used three queries in one search batch per remaining institution, with at most 11 returned links per batch. The [search log](search.json) records templates, dates and the number of distinct links retained within each batch after filtering. Batches can overlap. Searches are bounded and can miss archives. Full query strings are generated in the offline JSON output. Additional targeted searches led to the papers and program guides above. Only references reviewed for this screen support the case findings.

The campus links below reuse the [existing student-data review](../SCHOOL_INDEX.md). They point to access procedures, policies or office resources. A link does not grant access. “No further verified archive” means no new usable public person-to-class file was confirmed in this screen. The [registration process review](../registration_signals/) covers separate official summaries, including outcomes for restricted populations.

| University | Office links | Additional evidence reviewed |
| --- | --- | --- |
| Massachusetts Institute of Technology | [policy](https://registrar.mit.edu/transcripts-records/records-privacy-access), [role](https://registrar.mit.edu/classes-grades-evaluations/class-lists) | No further verified archive |
| Princeton University | [research](https://ir.princeton.edu/make-request/request-data-research) | No further verified archive |
| Harvard University | [policy](https://registrar.fas.harvard.edu/student-information-privacy) | Study summary |
| Yale University | [role](https://reports.sis.yale.edu/faqs) | No further verified archive |
| California Institute of Technology | [research](https://researchcompliance.caltech.edu/documents/26959/IRB_SOP_Institutional_Data.pdf) | No further verified archive |
| Stanford University | [request](https://irds.stanford.edu/sites/g/files/sbiybj23826/files/media/file/irds_datarequestpolicyletter.pdf) | No further verified archive |
| University of Pennsylvania | [role](https://srfs.upenn.edu/faculty-staff-resources/pennant-access-requests) | No further verified archive |
| Duke University | [research](https://registrar.duke.edu/data-reporting/research-support/) | No further verified archive |
| Johns Hopkins University | [research](https://registrar.jhu.edu/ferpa-information-for-researchers/) | No further verified archive |
| Northwestern University | [role](https://services.northwestern.edu/TDClient/30/Portal/Requests/Service/21/CAESAR), [request](https://www.northwestern.edu/enrollment/data/) | No further verified archive |
| University of Chicago | [policy](https://studentmanual.uchicago.edu/administrative-policies/student-education-records-and-directory-information/) | No further verified archive |
| Columbia University | [policy](https://registrar.columbia.edu/content/ferpa-privacy-rights), [role](https://www.cuit.columbia.edu/content/university-data-store/sds) | No further verified archive |
| Dartmouth College | [request](https://www.dartmouth.edu/oir/data-reporting/) | Internal reporting |
| Carnegie Mellon University | [research](https://www.cmu.edu/hub/privacy/ferpa-employees/ferpa-researchers.html) | No further verified archive |
| Cornell University | [restricted](https://registrar.cornell.edu/about/use-student-data) | Verified enrollment graph |
| Brown University | [restricted](https://oir.brown.edu/data-use-requests) | No further verified archive |
| Rice University | [request](https://registrar.rice.edu/facstaff/data-request) | No further verified archive |
| Vanderbilt University | [request](https://www.vanderbilt.edu/data/dsa-about-us/), [policy](https://www.vanderbilt.edu/data/data-domains/) | No further verified archive |
| Washington University in St. Louis | [request](https://registrar.washu.edu/student-data/requesting-student-data/), [role](https://data.wustl.edu/student-data-program/student-data-request-process/) | No further verified archive |
| University of California - Berkeley | [role](https://calanswers.berkeley.edu/student-data) | Approval required, Private study data |
| University of California - Los Angeles | [role](https://registrar.ucla.edu/faculty-staff/registrar-data-and-systems-access/reports-and-data-requests) | No further verified archive |
| University of Notre Dame | [role](https://registrar.nd.edu/department-resources/reports-for-student-information/) | No further verified archive |
| Emory University | [request](https://registrar.emory.edu/academic-reporting/data-request-form.html) | No further verified archive |
| Georgetown University | [research](https://oads.georgetown.edu/request-data-for-research/) | No further verified archive |
| University of Michigan - Ann Arbor | [research](https://its.umich.edu/enterprise/administrative-systems/data-warehouse/data-areas/teaching-learning/larc) | Study summary |
| University of Virginia | [request](https://ira.virginia.edu/data-analytics/request-data-or-analysis) | No further verified archive |
| University of North Carolina - Chapel Hill | [policy](https://catalog.unc.edu/policies-procedures/university-policies/) | No further verified archive |
| University of Southern California | [policy](https://arr.usc.edu/ferpa-for-faculty-and-staff/) | No further verified archive |
| Georgia Institute of Technology | [research](https://oria.gatech.edu/sites/default/files/pdfs/IRB/Request_Student_Data_SOP.pdf) | Study summary |
| University of California - San Diego | [role](https://blink.ucsd.edu/technology/bi/sources/student-activity-hub/index.html) | No further verified archive |
| Boston College | [role](https://www.bc.edu/bc-web/offices/its/about/data-warehouse.html) | No further verified archive |
| New York University | [role](https://engineering.nyu.edu/about/assessment-and-institutional-research/internal-data-reporting), [policy](https://bulletins.nyu.edu/nyu/policies/ferpa/) | No further verified archive |
| Tufts University | [role](https://provost.tufts.edu/institutionalresearch/request-data/) | No further verified archive |
| Boston University | [restricted](https://www.bu.edu/reg/faculty-staff/data-requests/) | No further verified archive |
| University of Texas - Austin | [policy](https://registrar.utexas.edu/staff/ferpa/staff) | No further verified archive |
| University of California - Davis | [role](https://cee.ucdavis.edu/student-data) | No further verified archive |
| University of California - Irvine | [request](https://reg.uci.edu/faculty-staff/adhoc.html) | Cohort summary |
| University of Florida | [request](https://assessment.ufsa.ufl.edu/data-requests/), [policy](https://catalog.ufl.edu/UGRD/academic-regulations/ferpa-confidentiality-student-records/) | No further verified archive |
| University of Illinois - Urbana Champaign | [request](https://registrar.illinois.edu/faculty-staff/reporting-and-data-access/requesting-student-data/) | No further verified archive |
| University of Wisconsin - Madison | [external](https://registrar.wisc.edu/datareports/) | No further verified archive |
| Wake Forest University | [role](https://registrar.wfu.edu/facultystaff-information/report-data-requests/) | No further verified archive |

## Reproduce

The offline check validates source fingerprints and populations, reproduces the numerical checks and generates the query strings. It does not rerun a changing external search or fetch student information. [Source index](sources.json) records the fields and locations reviewed.

~~~sh
python -B -S -m unittest university.provenance.archive_screen.test_review
python -B -S -m university.provenance.archive_screen --out output/dec27/provenance/archive_screen
~~~
