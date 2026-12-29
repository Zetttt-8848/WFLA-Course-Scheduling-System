# How an unchanged average can hide a longer trip for half a class

**Three rejected alternatives, each with 64 synthetic students.** In each, half the students would spend longer moving between classes and half would spend less time. Total travel would stay exactly the same. The [individual checks](CALENDAR-COMFORT.md) rejected all three.

This is a post hoc explanation of a fixed, synthetic experiment. The labels identify only the calendar templates. The school has supplied no personal assignments or travel observations. These comparisons document losses in discarded choices and add no new winning schedules.

## Travel between consecutive classes

Travel minutes come from the artificial directed building matrix, summed over actual teaching dates. The last two columns give the largest individual reduction and increase in term minutes. The weight assigned to student outcomes never cancels a single personal veto.

| Calendar | Fewer minutes | More minutes | Net minutes | Largest reduction | Largest increase |
| --- | ---: | ---: | ---: | ---: | ---: |
| duke.edu | 32 | 32 | 0 | 205 | +205 |
| emory.edu | 32 | 32 | 0 | 210 | +210 |
| tufts.edu | 32 | 32 | 0 | 135 | +135 |

## Who would gain and who would lose?

On the Tufts calendar the alternative would eliminate all adjacent high-intensity pairs (864 across the term), helping 32 students. All 64 students would also face more minutes between classes after allowing for walking, and three instructors would lose time in their shortest preparation window. Both student and instructor peak P95 would stay unchanged on each of the three calendars.

Each line counts unique people with at least one worsened protected measure. A person with several losses counts once on that line. Different measures can involve the same people.

| Calendar | Role | People worse / all | Peak P95 before and after | Measures that worsen |
| --- | --- | ---: | ---: | --- |
| duke.edu | student | 32/64 | 525 | campus changes, travel minutes |
| duke.edu | instructor | 0/12 | 600 | none |
| emory.edu | student | 32/64 | 525 | campus changes, fragmented gaps, travel minutes |
| emory.edu | instructor | 0/12 | 600 | none |
| tufts.edu | student | 64/64 | 675 | campus changes, gap minutes, long gaps, travel minutes |
| tufts.edu | instructor | 3/12 | 600 | prep window min |

### All changed measurements on the three hard-valid alternatives

Counts compare the same people in both timetables. A higher preparation minimum is favorable. In this table all other higher values represent larger burdens. A preparation window is measured only when availability was declared. The last two columns are the observed extremes of individual changes in each metric’s own units.

| Calendar | Role | Measure | Paired | Lower | Higher | Minimum Δ | Maximum Δ |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| duke.edu | student | campus changes | 64 | 32 | 32 | -41 | 41 |
| duke.edu | student | gap minutes | 64 | 64 | 0 | -8405 | -3895 |
| duke.edu | student | long gaps | 64 | 32 | 0 | -41 | 0 |
| duke.edu | student | travel minutes | 64 | 32 | 32 | -205 | 205 |
| duke.edu | instructor | prep window min | 10 | 0 | 3 | 0 | 209 |
| emory.edu | student | campus changes | 64 | 32 | 32 | -42 | 42 |
| emory.edu | student | fragmented gaps | 64 | 0 | 16 | 0 | 42 |
| emory.edu | student | gap minutes | 64 | 64 | 0 | -7770 | -3570 |
| emory.edu | student | long gaps | 64 | 32 | 0 | -42 | 0 |
| emory.edu | student | travel minutes | 64 | 32 | 32 | -210 | 210 |
| emory.edu | instructor | prep window min | 10 | 0 | 3 | 0 | 270 |
| tufts.edu | student | adjacent high | 64 | 32 | 0 | -27 | 0 |
| tufts.edu | student | campus changes | 64 | 32 | 32 | -27 | 27 |
| tufts.edu | student | fragmented gaps | 64 | 16 | 0 | -27 | 0 |
| tufts.edu | student | gap minutes | 64 | 0 | 64 | 2295 | 4995 |
| tufts.edu | student | long gaps | 64 | 0 | 32 | 0 | 27 |
| tufts.edu | student | longest run | 64 | 16 | 0 | -75 | 0 |
| tufts.edu | student | travel minutes | 64 | 32 | 32 | -135 | 135 |
| tufts.edu | instructor | prep window min | 10 | 3 | 0 | -194 | 0 |

## Every alternative that keeps each instructor’s section count

A second walk over all 41 appointment products recovered 17 non-original combinations with unchanged teaching counts. Three altered the instructor contact totals, eleven hit hard constraints and the remaining three are the comparisons above. The other 24 calendars had only their original schedule after this first check. L denotes a linked lecture and B a lab.

| Calendar | Section IDs with an appointment change | First failed check | Hard conflict types |
| --- | --- | --- | --- |
| mit.edu | L0, L1, L2, L3 | Hard constraint | student overlap |
| princeton.edu | B0, B1, B2, B3 | Hard constraint | room overlap |
| harvard.edu | L0, L1, L2, L3 | Hard constraint | student overlap |
| caltech.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| duke.edu | L0, L1, L2, L3 | Personal guard | – |
| dartmouth.edu | L0, L1, L2, L3 | Instructor contact | – |
| brown.edu | B0, B1, B2, B3 | Hard constraint | room overlap, student travel |
| rice.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| wustl.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| ucla.edu | L0, L1, L2, L3 | Hard constraint | student overlap |
| emory.edu | L0, L1, L2, L3 | Personal guard | – |
| georgetown.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| umich.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| nyu.edu | L0, L1, L2, L3 | Hard constraint | student travel |
| tufts.edu | L0, L1, L2, L3 | Personal guard | – |
| bu.edu | L0, L1, L2, L3 | Instructor contact | – |
| wisc.edu | B0, B1, B2, B3 | Instructor contact | – |

## Reproduce the check

Run `python -m university.coordination.calendar_comfort_vetoes` to regenerate the counts from all 41 original enrollments and check the report. Append `--details` for the paired distributions. Only hard-valid options reach the workload comparison. The [original results](calendar-comfort-results.json) retain all 123 registered choices.

Diagnostic fingerprint `f9d3ba8c68ea45f24716555e0431e1829b59fda060ef42ed3374368caa7c4460`.
