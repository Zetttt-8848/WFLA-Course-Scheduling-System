# Does the Wednesday transfer belong to the same teacher?

We completed a second public-page comparison at 23:31:31 UTC on December 29, 2026. Of six fall section pages published by the Berkeley Economics department, four had both the same complete instructor display and a matching single instructor profile reference. The two relevant class portal records separately agreed on instructor display, dates, rooms and in-person mode.

**This strengthens the case for keeping the shared-label conflict.** The department might derive a profile from its name field, and more than one page may draw from the same administrative system. This is corroboration of a public teaching assignment. It cannot establish who taught each Wednesday, whether substitutes were present or whether the actual instructor needed a fifteen-minute transition.

## What the public pages support

| Economics department page | Class number | Posted meeting time | Registered location | Course-linked profile comparison |
|---|---|---|---|---|
| [375](https://econ.berkeley.edu/course/2026-fall-econ-375-001-lec-001) | 21966 | Wed 15:00–16:59 | Evans 648 | Single reference used for comparison |
| [100A](https://econ.berkeley.edu/course/2026-fall-econ-100a-001-lec-001) | 21898 | Mon/Wed 17:00–18:29 | Wheeler 150 | Same |
| [301](https://econ.berkeley.edu/course/2026-fall-econ-301-001-sem-001) | 19262 | Fri 18:00–18:59 | Unspecified | Same |
| [1](https://econ.berkeley.edu/course/2026-fall-econ-1-001-lec-001) | 21923 | Mon/Wed 13:00–13:59 | Wheeler 150 | Same |
| [140](https://econ.berkeley.edu/course/2026-fall-econ-140-001-lec-001) | 21852 | Mon/Wed 18:30–19:59 | Wheeler 150 | One different reference |
| [101A](https://econ.berkeley.edu/course/2026-fall-econ-101a-001-lec-001) | 21868 | Wed 17:00–19:59 | Valley Life Sciences 2060 | No card in this element |

The last two pages provide checks against treating every course as equivalent or equating missing references. Absence of a card leaves the underlying teaching assignment unresolved by this method.

The class portal's [ECON 375 listing](https://classes.berkeley.edu/content/2026-fall-econ-375-001-lec-001) and [ECON 100A listing](https://classes.berkeley.edu/content/2026-fall-econ-100a-001-lec-001) both describe in-person instruction with an August 26–December 11 date range. The [calendar and booking assumptions](DESIGN.md) yield 13 instructional Wednesdays. The shared label gets ten minutes to change buildings. In the [frozen repair study](README.md), a fifteen-minute cross-building stress assumption left a five-minute gap to close. Moving to the next standard 100A start would create a 100-minute break instead. The card comparison does not modify the time budget, timetable or any published score.

The [GSI Teaching & Resource Center](https://gsi.berkeley.edu/basics-for-gsis/pedagogy-course/) describes semester-long pedagogy coursework for first-time graduate student instructors. The department identifies 375 as its GSI pedagogy workshop. Some of the 24 registrations could therefore be linked to other teaching responsibilities. This is a reason to obtain actual assignments and travel needs before relocating the class. There is no evidence here that all 24 teach or that any is assigned to a particular discussion. They are outside the modeled undergraduate cohort.

## Reproduction and privacy

~~~sh
python -m university.berkeley.transfer_followup.profile_check
python -m university.berkeley.transfer_followup.profile_check --fetch
python -m pytest -q university/berkeley/transfer_followup/test_profile_check.py
~~~

The first command displays the recorded comparison only. The second reads eight public course pages. It checks the exact semester, subject, component, section, class number, location and time before comparing the label and the single instructor card attached to a section. It never opens a person's profile. Text is normalized by Unicode compatibility, whitespace and case. The page-level references must be equal without fuzzy matching. Profile references, names, personal hashes, contact details and HTML are never written. Only the equality categories and course fields are available offline. Source changes or connection errors require review and cannot silently certify a match.

The [simulation](results.json) predates this supplemental review. No participant was added or removed, no new room was released and no optimization was repeated.
