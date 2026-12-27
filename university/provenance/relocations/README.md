# When a teaching room closes

Two universities published enough information to compare the original and replacement rooms for specific meetings. We checked the listed times, classroom overlaps and gaps between successive uses of the same replacement room.

**UC Davis** moved 10 listed meetings out of 4 rooms to 7 rooms in 4 buildings. Its busiest 50 minutes required 4 simultaneous rooms. One room had a gap of only 5 minutes. [June 23, 2008 bulletin](https://www.ucdavis.edu/news/chemistry-building-reopened-after-spill-cleanup-other-campus-activities-continuing-normally)

**Carnegie Mellon** announced Tuesday moves after flooding in a teaching room. An initial expectation of a Wednesday reopening gave way to a second day of room changes. [September 10, 2018](https://www.cmu.edu/hub/news-and-alerts/fall-2018/baker-hall-notice-sept10.html) and [September 11, 2018](https://www.cmu.edu/es/alerts/fall-2018/baker-hall-notice-sept11.html)

**Student recovery is unknown.** A published destination establishes a room assignment. The bulletins provide neither the fixed set of students losing a complete pre-event timetable nor the number who regained one within a deadline. No campus-level acceptance rate is computed.

这些公告能核对课堂迁移和教室占用。课程代码只用于判断是否涉及本科教学，不能确定实际学生身份。同一时段列出的多门交叉课程只算一次。时间取自校方公告，不能据此推断学生何时收到通知、课程是否如期举行或原本完整获配的学生是否恢复。

## Meetings with an undergraduate code

| Campus day | Moves | Origin rooms | New rooms | Peak simultaneous | Meeting minutes | Shortest reuse gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Davis · 2008-06-23](https://www.ucdavis.edu/news/chemistry-building-reopened-after-spill-cleanup-other-campus-activities-continuing-normally) | 10 | 4 | 7 | 4 | 1,045 | 5 min |
| [CMU · 2018-09-11](https://www.cmu.edu/hub/news-and-alerts/fall-2018/baker-hall-notice-sept10.html) | 4 | 1 | 4 | 1 | 410 | No reuse |
| [CMU · 2018-09-12](https://www.cmu.edu/es/alerts/fall-2018/baker-hall-notice-sept11.html) | 4 | 1 | 2 | 1 | 290 | 10 min |

### Course-level screen

- The [UC Davis classification](https://yellowcluster.ucdavis.edu/faq) maps 001–099 to lower division and 100–199 to upper division. The move list contains 6 lower-division and 4 upper-division codes. The university’s summer session update described a Chemistry Building evacuation. The later reopening notice still withheld two rooms and anticipated a return to normal locations on Tuesday.
- The [CMU registrar’s September 2023 guide](https://www.cmu.edu/es/s3-project/docs/scheduling-guide.pdf#page=8) classifies the last three digits of a five-digit number as undergraduate through 599. We treat a row containing several numbers as one meeting. Tuesday included two mixed-level rows and two with a single undergraduate code. One graduate-only move and one graduate-only cancellation due to lack of space were excluded. The Wednesday announcement listed four undergraduate moves. An exam already scheduled elsewhere was unchanged and excluded.
- The Davis guide was available at review and the CMU guide postdates the announcements. We have no confirmation of the exact historical classification rules. These code screens are retrospective. Neither room changes for a whole graduate program nor student enrollment counts can be inferred from the codes. Monday’s unenumerated CMU cancellations remain uncounted.

### Timing and overlaps

Intervals include the start and exclude the end. Across these listed rows, neither original nor replacement rooms had overlapping meetings on the same day. Simultaneous demand is a lower bound on rooms needed at those fixed times. It ignores capacity, equipment, accessibility, existing bookings and instructor and student conflicts. An unused interval in this table does not establish an available university room.

The Davis relocation list appeared in a **12:10 p.m. local update**. 3 scheduled starts were earlier, 3 coincided with that time and 4 came later. The registrar had already announced an effort to relocate classes at 11 a.m. The bulletin times cannot establish when the rooms were actually assigned. CMU’s announcements led the first listed undergraduate meeting on each day by 1,176 and 1,140 minutes respectively. These intervals measure the difference between a dated update and a scheduled start.

The following sensitivity check counts back-to-back uses of a replacement room on the **same day** whose gap is shorter than a hypothetical minimum. The schools did not supply these minima. No student travel time or missed attendance is inferred.

| Campus day | Reuse pairs | Under 5 min | Under 10 min | Under 15 min | Under 30 min |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2008-06-23 | 3 | 0 | 1 | 1 | 2 |
| 2018-09-11 | 0 | 0 | 0 | 0 | 0 |
| 2018-09-12 | 2 | 0 | 0 | 1 | 1 |

## Data and checks

The [published aggregates](movements.json) were reviewed 2026-12-27. They include day-specific histograms, update times in campus local time and direct source links. The release omits raw articles, course lists, room numbers and personnel names.

- `duration_minutes` counts meetings by length. `concurrent_by_minute` counts minutes by simultaneous meetings from the first start to the last end, including idle minutes. The weighted totals must agree.
- `from_room_use` and `to_room_use` count rooms by number of uses. `gaps_minutes` counts observed gaps between adjacent uses of the same destination. No pair means the minimum is unknown.
- `labels` uses L and U for lower and upper division at Davis, S and M for undergraduate-only and mixed codes at CMU. `notice_boundaries` partitions starts before, at and after publication. A negative `notice_lead_min` means the first listed start preceded the update.

```bash
python -B -m university.provenance.relocations
python -B -m unittest university.provenance.relocations.test_review
```

The offline checks use the grouped data. Add `--out <folder>` for machine-readable results. For an independent row-level check, save the three linked bulletins as HTML in the order shown above, then append `--html davis_0623.html cmu_0911.html cmu_0912.html`. The parser checks dated notices and normalized records, verifies origin and destination usage, and reconstructs time histograms by sweeping start and end events. Changed records require review.
