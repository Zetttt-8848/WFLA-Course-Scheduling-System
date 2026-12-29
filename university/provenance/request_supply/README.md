# Who requested a seat?

**41 campuses reviewed · No full request population verified** · 2026-12-29

A university-wide scheduling audit must retain students who submitted a request and received nothing. It must also distinguish their alternatives from additional required courses. The campus material below explains where these distinctions arise. None of the selected sources establishes a complete undergraduate request file linked to same-term teaching resources. The denominator, number served, hard violations and 95% decision remain unknown at every campus.

[Observed UC Irvine counts](IRVINE.md) · [Separate mathematical counterexample](COUNTEREXAMPLE.md) · [Campus source ledger](channels.json) · [Earlier enrollment archive review](../archive_screen/)

## How a request can change shape at MIT

The [CI-H/HW selector](https://registrar.mit.edu/registration-academics/academic-requirements/communication-requirement/ci-hhw-subjects/ci-hhw) allows two primary choices with two alternatives each. Six listed options can represent two requests. Students may opt into a waitlist, and others can join after the selector closes. Under the [offer procedure](https://registrar.mit.edu/registration-academics/academic-requirements/limited-enrollment-waitlists), a student has 24 hours to submit an Add Form or risk losing the offer. Adviser approval and submission of the change are separate steps. Counting either all alternatives or all offers as enrollments would change the measured outcome.

We compared 34 selected field definitions across 4 public warehouse pages with a second extraction from the HTML. Names, declared types and stated widths matched. The [access guide](https://ist.mit.edu/business/warehouse/getting-started) describes account requirements and separate authorization for non-public information. We examined the public documentation only.

| Public dictionary | Selected fields | What still needs verification |
| --- | ---: | --- |
| [EM_STUDENT_SUBJECT_CHOICES](https://web.mit.edu/warehouse/metadata/fields/em_student_subject_choices.html) | 13 | The student request ID accompanies primary and alternate statuses. The preregistration flag does not establish eligibility for each option. |
| [EM_STUDENT_WAITLIST_HIST](https://web.mit.edu/warehouse/metadata/fields/em_student_waitlist_hist.html) | 7 | Waitlist requests and history entries have distinct IDs and a change date. The definitions give no verified one-to-one map to the original subject requests. |
| [EM_ENROLLMENT_CAPS_SNAPSHOT](https://web.mit.edu/warehouse/metadata/fields/em_enrollment_caps_snapshot.html) | 7 | A named snapshot has caps, sections and instructor fields. It does not certify teaching permissions or prove that the snapshot coincides with the request cutoff. |
| [WTW_SUBJECT_SECTION](https://web.mit.edu/warehouse/metadata/fields/wtw_subject_section.html) | 7 | Meeting time, place and component format describe teaching assignments. Room eligibility and availability across the term still need independent confirmation. |

For example, the choices table allows 25 characters for PRIMARY_SECTION, the cap snapshot allows 3 for SECTION, and the teaching table allows 12 for SECTION_ID. Widths alone cannot tell us whether two section identifiers have the same meaning. Anyone working with authorized data would need a documented crosswalk, a check for unmatched records and a count of matches per request at each step.

## Campus evidence

Each row links to one institutional source. The middle column summarizes that source within the stated scope. The last column names one additional requirement for this audit. Every campus also needs the complete underlying demand, eligibility, faculty, seat and room records. Entries are grouped by the main question they illuminate. These are editorial categories. A departmental example does not define a rule for an entire university.

### Which wishes were actually submitted? (7)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Massachusetts Institute of Technology** · [Warehouse · EM_STUDENT_SUBJECT_CHOICES](https://web.mit.edu/warehouse/metadata/fields/em_student_subject_choices.html) · Term-coded schema | Primary and two alternate subject fields sit alongside a request identifier, sections and a waitlist flag. | Request versions, outcome links and coverage of all undergraduate subjects. |
| **Princeton University** · [First-year writing seminars · changing preferences and missed submissions](https://writing.princeton.edu/undergraduates/first-year-writing-seminars/frequently-asked-questions) · Enrollment period | A returned submission can be revised during the window. A student who submits no choices can still be assigned an open place. | Final submitted preferences and a separate flag for placements without a list. |
| **California Institute of Technology** · [REGIS · limited seating courses](https://registrar.caltech.edu/current-students/terminformation/regis-registration-process-for-students) · Preregistration and registration | Proposals are uncapped. A tab shows how many students requested a seat. Enroll clicks during registration determine order. | Dated proposals, withdrawals and decisions linked to the original applicants. |
| **University of Pennsylvania** · [Path · advance registration, p. 1](https://srfs.upenn.edu/sites/default/files/Path-Perform-Advance-Registration.pdf#page=1) · Advance registration | Primary sections and alternatives occupy separate carts. First and second alternatives can be specified before submitting the schedule. | Submitted requests with primary-to-alternative links and their final outcomes. |
| **Rice University** · [FWIS · registration instructions](https://registrar.rice.edu/students/fwis-course-registration) · Fall Group I | Students submit a first choice and can save alternates in Plan Ahead for later use. Unplaced students may receive administrative assignments. | Submitted versus saved options and the reason for each administrative placement. |
| **Washington University in St. Louis** · [Arts & Sciences · first-year program sign-up](https://artsci.washu.edu/academics/first-year-programs/first-year-programs-sign) · 2026 sign-up | Up to four programs can be ranked. Only one Ampersand program can be ranked, at position one. A separate backup essay is possible. | The ranked list, backup review decisions and the eventual placement. |
| **University of California - Irvine** · [WebSoc · class columns](https://www.reg.uci.edu/help/WebSoc-Columns.shtml) · Column definitions | The guide identifies departmental capacity, section and combined enrollment, a current queue and registration requests. | Request ownership, repeat attempts and reconciliation with the enrollment snapshot. |

### Who can enter or disappear from a queue? (12)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Duke University** · [DukeHub · waitlist a class](https://registrar.duke.edu/help-guides/waitlist-class/) · Registration | A green success mark can accompany a displayed waitlist position. | Queue status and actual enrollment events, separately identified. |
| **Johns Hopkins University** · [SIS · waitlist dashboard](https://uis.jhu.edu/sis-help-for-students/waitlist-feature-dashboard/) · Feature notice | A waitlisted course may present a Register Now action. Pending enrollment requests remain available separately. | Which offers were acted on, accepted and recorded as registrations. |
| **University of Chicago** · [CMSC · requests and lecture swaps](https://cs.uchicago.edu/academics/cmsc-waitlist-info/) · Departmental waitlist | Requests can be ranked and are randomized within cohorts. A linked lab or discussion constrains a lecture swap. | Ranked submissions, cohort membership, draw outcomes and compatible components. |
| **Columbia University** · [Registrar · managing wait lists](https://registrar.columbia.edu/content/managing-wait-lists) · Semester setup | Participating schools start with automatic filling. Departments or instructors can switch to instructor management. | The actual setting, its effective dates and all manual decisions by section. |
| **Vanderbilt University** · [YES · waitlists and drop-if-enrolled](https://registrar.vanderbilt.edu/registration/registration-info/) · Registration | Enrollment in one section removes other queues for that course. A later switch via a queue requires a conditional drop. | Linked alternatives and removals labelled as a switch, placement or abandonment. |
| **Georgetown University** · [GU Experience · faculty waitlist FAQ](https://registrar.georgetown.edu/gu-experience-documentation-for-faculty/) · Term and course view | Faculty select a term and class after login. A separate tab appears if the course has a waitlist. | An authorized history including applicants who never joined a queue. |
| **University of Michigan - Ann Arbor** · [LSA Statistics · waitlist priorities](https://lsa.umich.edu/stats/undergraduate-students/statistics-courses/waitlist---permissions.html) · Departmental policy | The general 100-level order places sophomores before first-years, juniors and seniors. Named courses have separate rules. | The rule applicable to each section and the standing at the relevant cutoff. |
| **University of Virginia** · [HoosList · enrollment and waitlist](https://hooslist.virginia.edu/Search/Index) · Search filters | The form permits minimum and maximum sizes. A blank input leaves the bound unused. | Actual dated counts, including unfiltered classes, and histories of who applied. |
| **University of North Carolina - Chapel Hill** · [Your Best Heel Forward · waitlists, PDF p. 27](https://nsfp.unc.edu/wp-content/uploads/2024/05/2024-Your-Best-Heel-Forward.pdf#page=27) · 2024 orientation | Up to 12 waitlisted hours count toward the registration ceiling. They do not contribute to the stated 12-hour enrolled minimum. | Enrolled and queued credit loads for each person at the same cutoff. |
| **University of California - San Diego** · [Campus Class List · use and access](https://blink.ucsd.edu/instructors/student-reporting/enroll-grades/class-list.html) · 2026-09-09 update | The report covers enrollees and people waiting for a class. A separate report supplies statistics. Access requires a request. | Authorized extracts including failed attempts outside the visible lists. |
| **University of Florida** · [Psychology · undergraduate registration FAQ](https://psych.ufl.edu/undergrad/psychology-advising-2/reg-faq/) · Fall and spring advance registration | Psychology reports no undergraduate course waitlist. It temporarily reserves courses for majors. | Requests that failed outside a queue and the time when each major hold expired. |
| **Wake Forest University** · [WakeDay · auditions and waitlist FAQ](https://wakeday.wfu.edu/faculty-and-staff-faq/) · Workday transition | The described process keeps queues past day three through the add date. Music auditions may require departmental permission. | The effective transition date, queue events and actual permission decisions. |

### What does a successful action mean? (5)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Yale University** · [Registration FAQ · worksheet icons and linked sections](https://registrar.yale.edu/registration/registration-faqs) · Registration | Blue marks a worksheet entry, green an instructor approval still awaiting acceptance, black enrollment. A linked lab or discussion must also be selected. | Confirmed choices and all linked components, including unresolved requests. |
| **Brown University** · [Registration basics · enrollment limitations](https://registrar.brown.edu/students/course-enrollment/registration-guidelines/registration-basics) · Registration and first meetings | An instructor override still requires online registration. Keeping a limited place requires attendance at each of the first three meetings. | The approval, subsequent registration and continued claim after required attendance. |
| **University of California - Berkeley** · [Cal Answers · Course Tracking Report](https://calanswers.berkeley.edu/training/dashboards-and-reports/student-curriculum/weekly-enrollment-management-dashboard-job-aid-1) · Registration week and prior-year comparison | The report lists rejected counts, waitlist counts and limits as different measures. | Definitions for repeated attempts and a link from final decisions to each original requester. |
| **Georgia Institute of Technology** · [Registrar · registration errors](https://registrar.gatech.edu/registration/error-messages) · Registration | A full class may have room on its queue or refuse additional queue entries. A seat may also be reserved for that queue. | Distinct blocked attempts and later outcomes, including people unable to join. |
| **Boston College** · [Student services · undergraduate registration errors](https://www.bc.edu/bc-web/offices/student-services/registrar/course-registration/undergraduate-registration.html) · Registration | Closed capacity, missing prerequisites and required departmental or instructor permission produce different messages. | A status history per request, with eventual remedies distinguished from final denials. |

### Who can use a seat? (8)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Cornell University** · [CALS · enrollment and reserved seats](https://cals.cornell.edu/undergraduate-students/cals-student-services/academic-resources/enrollment) · Pre-enrollment and add/drop | Seats appearing open may be held for class years or majors. The holds may change later. | Time-stamped reserve pools, releases and qualifying students. |
| **University of California - Los Angeles** · [Registrar · class restrictions](https://registrar.ucla.edu/registration-classes/enrollment-policies/enrollment-restrictions/class-restrictions) · Enrollment | Departments or instructors may grant a Petition to Enroll for a restricted class or to override a closed waitlist. | Actual approved exceptions tied to the correct course, student and window. |
| **University of Southern California** · [CS · undergraduate D-clearance](https://www.cs.usc.edu/students/d-clearance/) · Spring 2027 registration | Requests open October 15 for specified groups. Grants for listed groups begin October 19. Removal from undergraduate CSCI is scheduled for November 24. | Which requests received clearance, when each became valid and whether a seat followed. |
| **New York University** · [Steinhardt · closed course override](https://steinhardt.nyu.edu/current-students/register-classes/registration-policies) · Registration | The process requires authorization from both the instructor and academic adviser before the form is filed. | Both approvals, the submitted form and a recorded enrollment decision. |
| **Tufts University** · [CS · COMP 11 rules, pp. 1–2](https://www.cs.tufts.edu/forms/CSRegistrationGuide.pdf#page=1) · Fall 2018 heading, 2017 footer | First and second years depend on terms in residence. Other named groups also qualify. Remaining students can seek a place through special waitlist sections. | Term-specific standing and program eligibility, including the use of shared places by other levels. |
| **University of Texas - Austin** · [Registrar · class status](https://registrar.utexas.edu/schedules/status) · Enrollment | Both open and waitlisted statuses can carry reservations. Some reservations are specific to majors or degree programs. | The eligible pool and remaining general seats at every decision. |
| **University of California - Davis** · [Banner · SSASECQ and ZSADETQ](https://registrar.ucdavis.edu/faculty-staff/academic-classroom-scheduling/resources-department-schedulers/common-banner-queries) · Section and restrictions tabs | Enrollment and queue totals are separate. A registration number may carry an inclusion or an exclusion rule. | Effective rule direction, qualifying applicants and actual section-level counts. |
| **University of Illinois - Urbana Champaign** · [Registrar · prerequisites and overrides](https://www.registrar.illinois.edu/registration/registration-process/enrollment-reqs-prereqs/) · Registration | The teaching department alone can approve a restriction override. Noncompliance can lead to later removal. | Effective permission and later removal or reinstatement for each student. |

### What quantity is counted? (6)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Stanford University** · [SIRIS · courses and classes](https://siris.stanford.edu/widely-used-siris-reports/courses-and-classes) · Report catalogue | The directory separates enrollment summaries that include empty classes, cross-listings and enrollment plus waitlist tracking. | Report rows, shared-seat identities and the students who tried but never enrolled. |
| **Northwestern University** · [SES reporting map · SES003 and SES006, p. 1](https://www.northwestern.edu/ses/docs/staff/reporting-tools/SES-BI_Crystal_Map1.pdf#page=1) · Report catalogue | Both summaries describe meeting data and waitlist capacity. SES006 also identifies combined sections. | Queue entries, shared limits and requesters who never reached the queue. |
| **Carnegie Mellon University** · [10-423, 10-623 and 10-723 · rotation FAQ](https://www.cs.cmu.edu/~mgormley/courses/10423/faq.html) · Spring 2026 | About 244 physical seats are described. A hypothetical 305 students rotate in five groups, one remote at each meeting. | Real headcount by level, permitted attendance modes and person-by-date rotations. |
| **University of Notre Dame** · [Low enrollment report · pp. 1–2](https://registrar.nd.edu/assets/489870/quick_reference_guide_low_enrollment.pdf#page=1) · Report reference | Cross-list roles and undergraduate filters are available. The two pages differ on whether exactly 60% qualifies as full. | An authoritative treatment of the boundary and actual cross-list limits. |
| **Boston University** · [MyBU · class status and reserve capacity](https://sites.bu.edu/sis-training/scheduling-queries/) · Term and academic group | A class contributes one row per requirement group, or a single row with blank group data if no seats are reserved. | Distinct class limits and dated reserve counts without repeating class-wide totals. |
| **University of Wisconsin - Madison** · [Course Search & Enroll · display changes](https://registrar.wisc.edu/curricular-enrollment-pro-tips-updates-to-cse-display/) · 2024-03-12 | Waitlisted classes stopped showing available seats. The display also links instructors to individual components. | The underlying held-seat counts and authorized teaching windows by component. |

### Which components must fit together? (3)

| University and source | Published information | Additional evidence needed |
| --- | --- | --- |
| **Harvard University** · [FAS sectioning · option 2](https://registrar.fas.harvard.edu/sectioning) · During and after registration | An untimed placeholder can coexist with time preferences. Instructors assign timed sections after registration. | Final section times and attendance obligations for every required component. |
| **Dartmouth College** · [Course election · steps 2–3](https://registrar.dartmouth.edu/students/registration/coursesdartmouth/how-elect-course) · Election period | Students normally elect a zz placeholder. A displayed section cannot be chosen then, and the placeholder shows no cap. | Section assignments, their times and actual seat pools after election. |
| **Emory University** · [Faculty wait listing manual · p. 3](https://registrar.emory.edu/_includes/documents/sections/faculty-staff/Waitlisting---Faculty-Guide.pdf#page=3) · 2015-11-03 | The chemistry example puts a student on both queues when the lecture is open and the required lab has a waitlist. | A shared request identifier for the components and all acceptable pairings. |

## Three checks on interpretation

- **Carnegie Mellon.** The teaching example has five groups of 61. Four groups in person give 244 at a meeting. Treating the illustrative 305 as observed enrollment would invent demand. Allowing 305 people into the room at once would also change the example.
- **Notre Dame.** At exactly 3 of 5 seats filled, the strict rule on the first page and the inclusive definition on the second page classify the boundary differently. Neither description authorizes cancelling a class or adding a seat.
- **North Carolina.** For an illustrative student with nine enrolled hours and three queued hours, 12 count toward the ceiling while only nine count toward the stated enrollment minimum. Counting queued hours toward both can hide an incomplete schedule.

These calculations illustrate the documents. They add no observations, authorizations or solver inputs to the study.

## Discovery and replay

On 2026-12-29 we used the existing ranking threshold and its ties. For each campus domain we submitted three web-search batches with three, three and two query strings each (123 batches, 328 strings). The second batch was rerun after correcting a duplicated domain placeholder. Only the corrected run contributes to these counts. Results were limited to 13 entries per batch and a 5,000-token response. The middle batch for Chapel Hill had no results. The first and last batches returned material, including the orientation PDF.

We found 1,372 HTTPS result links after deduplicating exact heading URLs within each batch, and 1,102 after combining the three sets separately for each campus. These counts include irrelevant results and different PDF fragments. They measure retrieval only. For matching a source to a result we ignored the fragment. 35 primary pages occurred in the batches. The other 6 came from follow-up searches or linked documentation. We read relevant passages on the official pages for all selected sources, including the Chapel Hill orientation text at PDF page 27. We did not open every search result or access accounts. Prior work may cite the same documents. A missing record here says nothing about a university's internal data or the existence of another public release.

The first command checks all campuses and the frozen report without network access. The second prints the exact search strings grouped by campus and batch. The third requests the four public MIT dictionary pages again. The last command runs the local tests.

~~~sh
python -m university.provenance.request_supply.channel_report
python -m university.provenance.request_supply.channels --queries all
python -m university.provenance.request_supply.channels --dictionary
python -m pytest -q university/provenance/request_supply/test_channels.py
~~~

To repeat the discovery count, keep the heading URLs in a local JSON object. Each domain maps to three arrays of HTTPS strings in batch order, with an empty array for an empty response. Exclude body links. Run the channels command with --headings and the JSON path. Results can change with the index. The comparison flags changes in the counts or selected page membership. Search text, downloaded HTML and individual registrations are outside the release.
