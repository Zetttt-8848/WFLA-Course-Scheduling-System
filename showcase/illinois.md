# A building closes. Where can classes go?

Close David Kinley Hall for a semester in a simulation. Its 350 teaching blocks need new rooms at exactly the same times. Existing classes elsewhere must keep their rooms.

**344 blocks can move. 6 have nowhere to go.** This is a room scheduling experiment using published Fall 2026 data at the University of Illinois Urbana-Champaign. The building closure is hypothetical. Student assignments remain unknown.

[Download the interactive study](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/illinois.html) · [See every building](../university/champaign/CERTIFIED.md) · [Rebuild the study](../university/champaign/gallery/README.md)

Open the downloaded HTML file in a browser. It works offline. The figures and results below are available directly on GitHub.

![Room movements after closing David Kinley Hall. Literatures, Cultures & Linguistics Building receives 92 blocks. 6 remain without a room.](illinois-flow.svg)

## Follow one block

Look up **B0988** in the interactive study. A PS 376 block moves from **David Kinley Hall 106** to **Literatures, Cultures & Linguistics Building 1136**. The class still meets from 09:30 to 10:50 on all 29 dates. The original room lists 29 places and the replacement lists 30. No extra enrollment is assumed.

For the 6 unplaced blocks, every otherwise suitable room with known dates is already booked for at least one meeting. Keeping the other classes in place and moving each block intact leaves **12,300 room minutes** without a replacement.

A block groups postings that overlap in the same room, including chains of overlaps. A minute with several course codes counts once. A block can include many class meetings. Attendance, registration and permission to use the room are separate questions.

## Why a faster answer matters

![The direct search missed ten seconds. The pruned and checked searches both met the limit.](illinois-time.svg)

All three candidates preserve 458,895 of 471,195 room minutes. The first one cannot count as an on-time result. The final search protects just as much teaching time and finds the smallest possible increase in room size under the study rules.

| Method | Block moves | Excess places across moves | Seconds through review | Result |
|---|---:|---:|---:|---|
| Direct search | 344 | 8,939 | 10.218 | Late |
| Pruned options | 344 | 1,053 | 9.574 | Final cost unresolved |
| Checked bounds | 344 | 1,040 | 4.387 | Optimality checked |

Each excess place is the increase in listed room capacity for one move. Using the same room on separate dates can count more than once. Single-run timing depends on the computer and other activity.

## Beyond one closure

The study includes all 309 single-room closures, all 41 single-building closures and an extreme case with every room closed. Each has three policies. The offline version lets you change the closure, trace every proposed move, inspect a conflict and export the entire selected case.

Only 4,074 of 13,627 public meeting records matched the room directory with an identifiable time and date range. Known bookings are locked. Unpublished use, equipment, accessibility, travel and approval could further limit moves. A certified optimum holds only for the defined choices. It cannot establish 95% campus-wide feasibility.

[Calendar and source links](../university/champaign/README.md) · [Actual historical moves at two universities](../university/provenance/relocations/README.md) · [Berkeley discussion cancellation](README.md) · [All 41 universities](schools.md)
