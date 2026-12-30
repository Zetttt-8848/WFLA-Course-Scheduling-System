# One canceled class. Two ways to repair a week.

A Thursday economics discussion disappears from the timetable. Can the students keep their courses? If they can, how much of their week has to change?

**[Download the offline study](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/index.html)** · [Who keeps a full schedule?](rights/) · [When an entire building closes](illinois.md) · [Who gains a clash-free schedule?](ithaca.md) · [Compare all 41 universities](schools.md) · [Reproduce the results](../university/showcase/README.md)

Open the downloaded HTML in a browser. If GitHub displays the [file page](index.html), choose **Download raw file**. The replay works offline, including a second study you can save under **Who keeps a full schedule?** The illustrated version below needs no download.

**[Three more decisions](decisions/)** explore what happens when an instructor needs five more minutes, a student’s schedule goes on hold, or a seminar reserves half its places. Each case includes the evidence and a worked example you can read here.

**[One fewer slot?](cornell/)** compares merging entire periods with moving individual classes. Try all 2,360 two-slot mergers from the historical Cornell study.

## Same students, same seats, different weeks

This simulation uses UC Berkeley’s public fall 2026 [ECON C125 lecture](https://classes.berkeley.edu/content/2026-fall-econ-c125-001-lec-001) and [discussion listings](https://classes.berkeley.edu/sections/associated/518212). The cancellation and the students are synthetic. Extra registrations are hypothetical.

Removing discussion 103 displaces 24 students in one scenario. Even moving other students restores **none** under the original limits. A separate experiment asks what would happen if 23 additional registrations were permitted within existing room capacities. Two repairs now serve exactly the same 23 people.

![Two schedules for the same simulated student. A Monday discussion gives 40 class dates and a busiest day of 100 minutes. A Thursday discussion gives 54 dates and a peak of 50 minutes.](week.svg)

- **Fewer days.** Discussion 102 meets Monday at 15:10, after the lecture. This course meets on **40 dates** with **100 minutes** on its busiest day.
- **Lighter days.** Discussion 106 meets Thursday at 12:10. This course meets on **54 dates** with **50 minutes** on its busiest day.

Every one of the 23 students has that trade-off in the model. Other courses, commuting, homework and preferences remain unknown. Counting dates with this class cannot tell us how many trips to campus a person would save.

### What does 95% mean here?

| Question | Students | Result |
|---|---:|---:|
| Who in the canceled discussion got a complete schedule back? | 23 of 24 | **95.8%** |
| Who in the entire simulated economics cohort has a complete schedule after repair? | 4,684 of 5,128 | **91.3%** |
| Who in the real undergraduate population has a complete schedule? | Unknown | **Unverified** |

Before cancellation, 4,685 simulated students had complete schedules. One more lost a required discussion. The 443 who were missing something already stay in the denominator.

## Beyond one example

The study tests **all 173 discussion cancellations** under 18 combinations of paired demand, transfer time and room policy. Of 3,114 events, 2,872 displace someone. The remaining 242 have an undefined recovery rate.

![Among 2,872 simulated events with displaced students, 628 reached 95% recovery by changing affected students only, 644 if others could move and 2,320 with hypothetical extra registrations.](recovery.svg)

The first two policies use existing limits. The third permits extra registrations but freezes all other assignments. Even with that permission, **552** of the 2,872 events fall short. These scenario counts describe the registered experiment and do not estimate the probability of a real cancellation.

<details>
<summary><b>Ripple effect</b> · Can one group keep its seats if another group moves?</summary>

In [ECON 140, discussion 104](https://classes.berkeley.edu/sections/associated/518240), replacing only the 30 displaced students’ assignments restores no one. Moving 30 other students as well restores all 30 without increasing registration limits. No previously unaffected student loses a complete schedule.

Use class 21857, 50% paired requests, zero minutes of transfer time and both ambiguous rooms excluded. The zero-minute assumption is a sensitivity test.

</details>

<details>
<summary><b>Seat shortage</b> · Can a high overall percentage hide a local failure?</summary>

In [ECON 100A, discussion 102](https://classes.berkeley.edu/sections/associated/518144), even the extra-registration policy restores just 10 of 30 displaced students. Meanwhile, 5,221 of the 5,431 simulated students have complete schedules. A single aggregate rate would hide a severe local shortage.

Use class 21858, no paired requests, zero minutes of transfer time and both ambiguous rooms excluded.

</details>

<details>
<summary><b>No students displaced</b> · Why is some recovery undefined?</summary>

In [ECON C171, discussion 102](https://classes.berkeley.edu/sections/associated/518278), the initial schedule has no previously complete student assigned to the withdrawn section under these assumptions. Zero divided by zero cannot count as a recovery success.

Use class 21890 with the same assumptions as the seat shortage example.

</details>

## From one department to a university

The [institutional table](schools.md) compares calendars, undergraduate and instructional staff counts, and program evidence for 41 universities including ties. In the [offline study](index.html), choose two campuses to compare teaching dates and open a source for each constraint. Save the comparison to keep both schools’ evidence and the questions that remain open.

**Which catalog applies?** The [directory](../university/catalogs/pathways/recovery/) connects 4,327 of 4,332 admissions entries to materials across editions. Its fall 2026 total is unknown. Filter 115 reviewed entries in the offline study. Compare the new Penn plan for fall 2026 entrants with a Carnegie Mellon example from 2008–10.

**Who asked for a seat?** The [41-school request review](../university/provenance/request_supply/) explains why six listed options can represent two requests at MIT. A real audit must also retain students who received no course.

**Can an empty waitlist hide unmet demand?** [Berkeley's published course data](../university/provenance/berkeley_demand/README.md) show that 20 of the selected course entries in fall 2024 and 19 in spring 2025 had no one on the waitlist but recorded unsuccessful registration attempts. A student can try several classes, so adding these counts would not yield a campus-wide number of people.

Use the [campus source directory](../university/provenance/ATLAS.md) to trace classroom rules, teaching roles and registration definitions at the institutions studied. Its [Excel edition](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/university/provenance/campus-atlas.xlsx) has filters for all 202 sources.

**What if a whole building closes?** In [41 Illinois simulations](../university/champaign/PAIRED.md), a second search brought three late schedules inside the time limit. All 41 retained the same amount of room time as their first candidate, including those three late candidates. Students’ course requests were unavailable, so these experiments measure time in rooms.

**No university in this release has a verified full-campus result.** Formal evaluation needs a complete undergraduate denominator and an independent audit for every school and scenario. The [acceptance protocol](../university/campus/PROTOCOL.md) keeps these results separate from public simulations.

[Experiment design](../university/berkeley/econ.json) · [Workload comparison](../university/berkeley/days.json) · [Solver and audit code](../university/berkeley/) · [Rebuild the interactive edition](../university/showcase/)
