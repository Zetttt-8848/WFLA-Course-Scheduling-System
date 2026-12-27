# Cornell · Whose conflicts disappear?

A development experiment with [actual Fall 2019 registrations](../provenance/cornell_enrollment/) and **hypothetical equal time slots**. No courses or registrations were dropped from the joint comparison. Each class node gets one slot. This is a lower-dimensional scheduling problem. The archive does not identify all unmet requests, class clocks, instructors, rooms or travel. It cannot establish a real university-wide completion rate.

**At 20 slots, 123 people gain a clear schedule while 110 others lose one.** Counting people first instead of weighted overlaps reduces the number with clashes from 759 to 746. The number of colliding class pairs summed across people rises from 820 to 838. In the 8+ group, 224 of 1,849 people still have a collision (12.1%). Overall this is 746 of 22,051 (3.4%).

康奈尔 2019 年秋季公开档案给出了实际登记关系。20 个时段是本实验的假设。按发生冲突的人数优先优化，仍有 746 人时间冲突。其中至少登记 8 个教学节点的人有 224 人，该组受影响比例约为总体的 3.6 倍。登记节点包含独立教学班，不能直接当作学分数或课程难度。未获配请求、资格、教师与空间均不在该档案内，真实全校验收仍留空。

[Method and proofs](README.md) · [Registered grid](protocol.json) · [All 72 measurements](evidence.json) · [Paired aggregate changes](paired.json) · [Independent checker](audit.py)

## How many abstract slots are needed?

Every pair of classes in a verified clique shares at least one person. Each needs its own slot. An audited coloring is a constructive upper bound. The gap between the numbers is unresolved in this study. One ordering can use fewer slots while placing many more people in the busiest one.

| Graph | People | Nodes | Links | Edges | Weight-one edges | Longest basket | Lower ≤ slots ≤ upper |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| joint | 22,051 | 6,072 | 118,314 | 152,811 | 114,448 | 21 | 24 ≤ slots ≤ 33 |
| bracket | 14,811 | 4,209 | 83,024 | 120,573 | 94,409 | 12 | 15 ≤ slots ≤ 21 |

Joint covers every recorded person. Bracket drops other levels for a diagnosis of the same undergraduate-coded group, including pre-baccalaureate continuing education. Neither result identifies the real number of weekly time periods. [Historical clocks](../provenance/cornell_clocks/) have no authorized linkage to these anonymous nodes.

| Scope | Method | Verified clique | Distinct slots | People with clashes | Busiest slot | Seconds | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| joint | bound / degree | 24 | — | — | — | 0.2850 | 134.67 |
| joint | bound / enrollment | 24 | — | — | — | 0.2846 | 134.67 |
| joint | free / source | — | 44 | 0 | 9,013 | 0.2370 | 134.67 |
| joint | free / degree | — | 36 | 0 | 12,519 | 0.2498 | 134.67 |
| joint | free / smallest_last | — | 33 | 0 | 10,685 | 0.8476 | 134.67 |
| joint | free / saturation | — | 34 | 0 | 11,658 | 0.6151 | 134.67 |
| bracket | bound / degree | 15 | — | — | — | 0.1696 | 134.67 |
| bracket | bound / enrollment | 15 | — | — | — | 0.1799 | 134.67 |
| bracket | free / source | — | 39 | 0 | 4,933 | 0.1590 | 134.67 |
| bracket | free / degree | — | 26 | 0 | 8,377 | 0.1552 | 134.67 |
| bracket | free / smallest_last | — | 24 | 0 | 6,802 | 0.5603 | 134.67 |
| bracket | free / saturation | — | 21 | 0 | 8,216 | 0.3970 | 134.67 |

**A search failure is not a lower bound.** At 40 slots both local searches leave one person with a clash in the joint problem. A different ordering separates everyone using 33. The two searches decline single-class moves that would make their objectives worse. They do not test all joint changes. The remaining conflict cannot prove a shortage of slots.

## How the objective changes who benefits

Each table compares two descents from the same greedy start. A gain means a person with a clash in the pairs-first schedule has none in the people-first schedule. A loss is the reverse. Each person counts once. Equal totals can coexist with different beneficiaries.

### All levels

| Slots | Greedy affected | Pairs first | People first | Gained | Lost | Pairs weighted | People weighted | 8+ affected / group | People floor | Weighted floor |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 10,444 | 9,873 | 9,150 | 1,955 | 1,232 | 14,417 | 15,748 | 1,672/1,849 | 859 | 1,814 |
| 12 | 4,570 | 4,053 | 3,912 | 828 | 687 | 4,875 | 5,212 | 934/1,849 | 72 | 127 |
| 16 | 2,109 | 1,809 | 1,780 | 274 | 245 | 2,023 | 2,135 | 478/1,849 | 5 | 10 |
| 20 | 871 | 759 | 746 | 123 | 110 | 820 | 838 | 224/1,849 | 2 | 4 |
| 24 | 394 | 347 | 340 | 40 | 33 | 373 | 378 | 112/1,849 | 0 | 0 |
| 28 | 137 | 119 | 119 | 9 | 9 | 127 | 131 | 44/1,849 | 0 | 0 |
| 32 | 35 | 32 | 32 | 0 | 0 | 32 | 32 | 14/1,849 | 0 | 0 |
| 36 | 17 | 15 | 15 | 0 | 0 | 16 | 16 | 8/1,849 | 0 | 0 |
| 40 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 1/1,849 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/1,849 | 0 | 0 |


### Undergraduate bracket only

| Slots | Greedy affected | Pairs first | People first | Gained | Lost | Pairs weighted | People weighted | 8+ affected / group | People floor | Weighted floor |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 7,888 | 7,343 | 6,854 | 1,530 | 1,041 | 9,500 | 10,454 | 743/840 | 195 | 242 |
| 12 | 3,388 | 2,974 | 2,880 | 576 | 482 | 3,297 | 3,473 | 395/840 | 1 | 3 |
| 16 | 1,550 | 1,352 | 1,317 | 166 | 131 | 1,430 | 1,453 | 210/840 | 0 | 0 |
| 20 | 551 | 474 | 474 | 39 | 39 | 483 | 491 | 86/840 | 0 | 0 |
| 24 | 233 | 212 | 211 | 4 | 3 | 215 | 216 | 19/840 | 0 | 0 |
| 28 | 71 | 68 | 68 | 0 | 0 | 69 | 69 | 8/840 | 0 | 0 |
| 32 | 18 | 16 | 16 | 0 | 0 | 16 | 16 | 4/840 | 0 | 0 |
| 36 | 2 | 2 | 2 | 0 | 0 | 2 | 2 | 0/840 | 0 | 0 |
| 40 | 1 | 1 | 1 | 0 | 0 | 1 | 1 | 0/840 | 0 | 0 |
| 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/840 | 0 | 0 |


The last two columns are **lower bounds** from long baskets and the two verified cliques. A zero lower bound leaves feasibility open. With 16 slots the longest baskets force at least three people to have clashes jointly. Clique membership strengthens the bound to five. The large gap to the observed 1,780 leaves room to investigate further.

## Who is missing from the smaller model?

Only the 14,811 bracket-0 people are counted in both columns. The left solution still schedules all other levels. The right one omits them. Changes are paired on the exact same people. They can arise from changed search order and occupancy as well as shared classes.

| Slots | Objective | Affected with other levels | Affected without | Gained by omission | Lost by omission |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 | greedy | 8,365 | 7,888 | 2,925 | 2,448 |
| 8 | pairs | 7,910 | 7,343 | 3,029 | 2,462 |
| 8 | people | 7,332 | 6,854 | 2,995 | 2,517 |
| 12 | greedy | 3,590 | 3,388 | 2,226 | 2,024 |
| 12 | pairs | 3,223 | 2,974 | 2,145 | 1,896 |
| 12 | people | 3,127 | 2,880 | 2,084 | 1,837 |
| 16 | greedy | 1,617 | 1,550 | 1,261 | 1,194 |
| 16 | pairs | 1,438 | 1,352 | 1,148 | 1,062 |
| 16 | people | 1,421 | 1,317 | 1,125 | 1,021 |
| 20 | greedy | 633 | 551 | 581 | 499 |
| 20 | pairs | 569 | 474 | 520 | 425 |
| 20 | people | 558 | 474 | 513 | 429 |
| 24 | greedy | 279 | 233 | 264 | 218 |
| 24 | pairs | 265 | 212 | 250 | 197 |
| 24 | people | 258 | 211 | 243 | 196 |
| 28 | greedy | 81 | 71 | 76 | 66 |
| 28 | pairs | 79 | 68 | 74 | 63 |
| 28 | people | 79 | 68 | 74 | 63 |
| 32 | greedy | 18 | 18 | 18 | 18 |
| 32 | pairs | 18 | 16 | 18 | 16 |
| 32 | people | 18 | 16 | 18 | 16 |
| 36 | greedy | 7 | 2 | 7 | 2 |
| 36 | pairs | 7 | 2 | 7 | 2 |
| 36 | people | 7 | 2 | 7 | 2 |
| 40 | greedy | 0 | 1 | 0 | 1 |
| 40 | pairs | 0 | 1 | 0 | 1 |
| 40 | people | 0 | 1 | 0 | 1 |
| 48 | greedy | 0 | 0 | 0 | 0 |
| 48 | pairs | 0 | 0 | 0 | 0 |
| 48 | people | 0 | 0 | 0 | 0 |

At 20 slots with the people objective, omission drops the affected count by 84. This combines 513 gains and 429 losses. Removing other people is **never** an eligible repair.

## Every fixed-budget result

Clear means no two recorded nodes in a person's basket have the same slot. The percentages refer only to that condition. The columns for enrollment loads show affected people over group size. Distinct edges count each colliding class pair once, weighted edges count every affected pairing for every person. The recorded peak is simultaneous registrations, including conflicts.

### Joint grid

| Slots | Method | Affected | Clear | Edges | Weighted | Peak | Sweeps | Seconds | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | greedy | 10,444 | 52.64% | 10,664 | 15,329 | 14,790 | 0 | 0.3869 | 134.67 |
| 8 | pairs | 9,873 | 55.23% | 10,018 | 14,417 | 14,790 | 16 | 5.2772 | 134.67 |
| 8 | people | 9,150 | 58.51% | 10,835 | 15,748 | 14,821 | 16 | 5.0101 | 134.67 |
| 12 | greedy | 4,570 | 79.28% | 4,161 | 5,470 | 9,896 | 0 | 0.3789 | 134.67 |
| 12 | pairs | 4,053 | 81.62% | 3,810 | 4,875 | 9,985 | 12 | 4.0814 | 134.67 |
| 12 | people | 3,912 | 82.26% | 4,001 | 5,212 | 10,196 | 10 | 3.4982 | 134.67 |
| 16 | greedy | 2,109 | 90.44% | 1,974 | 2,322 | 7,452 | 0 | 0.3775 | 134.67 |
| 16 | pairs | 1,809 | 91.80% | 1,748 | 2,023 | 7,401 | 14 | 4.6076 | 134.67 |
| 16 | people | 1,780 | 91.93% | 1,819 | 2,135 | 7,418 | 10 | 3.6398 | 134.67 |
| 20 | greedy | 871 | 96.05% | 804 | 926 | 5,985 | 0 | 0.3697 | 134.67 |
| 20 | pairs | 759 | 96.56% | 733 | 820 | 5,916 | 8 | 2.9482 | 134.67 |
| 20 | people | 746 | 96.62% | 735 | 838 | 5,916 | 8 | 2.9699 | 134.67 |
| 24 | greedy | 394 | 98.21% | 374 | 415 | 5,007 | 0 | 0.3912 | 134.67 |
| 24 | pairs | 347 | 98.43% | 353 | 373 | 4,930 | 4 | 1.8761 | 134.67 |
| 24 | people | 340 | 98.46% | 354 | 378 | 4,930 | 6 | 2.4051 | 134.67 |
| 28 | greedy | 137 | 99.38% | 126 | 147 | 4,306 | 0 | 0.3643 | 134.67 |
| 28 | pairs | 119 | 99.46% | 120 | 127 | 4,226 | 4 | 1.8353 | 134.67 |
| 28 | people | 119 | 99.46% | 122 | 131 | 4,226 | 4 | 1.8283 | 134.67 |
| 32 | greedy | 35 | 99.84% | 33 | 35 | 3,780 | 0 | 0.3831 | 134.67 |
| 32 | pairs | 32 | 99.85% | 32 | 32 | 3,698 | 2 | 1.2378 | 134.67 |
| 32 | people | 32 | 99.85% | 32 | 32 | 3,698 | 2 | 1.2882 | 134.67 |
| 36 | greedy | 17 | 99.92% | 17 | 17 | 3,372 | 0 | 0.3850 | 134.67 |
| 36 | pairs | 15 | 99.93% | 16 | 16 | 3,287 | 2 | 1.3012 | 134.67 |
| 36 | people | 15 | 99.93% | 16 | 16 | 3,287 | 2 | 1.2838 | 134.67 |
| 40 | greedy | 1 | 100.00% | 1 | 1 | 3,046 | 0 | 0.3826 | 134.67 |
| 40 | pairs | 1 | 100.00% | 1 | 1 | 2,958 | 2 | 1.2692 | 134.67 |
| 40 | people | 1 | 100.00% | 1 | 1 | 2,958 | 2 | 1.2512 | 134.67 |
| 48 | greedy | 0 | 100.00% | 0 | 0 | 2,555 | 0 | 0.3810 | 134.67 |
| 48 | pairs | 0 | 100.00% | 0 | 0 | 2,465 | 2 | 1.3211 | 134.67 |
| 48 | people | 0 | 100.00% | 0 | 0 | 2,465 | 2 | 1.2627 | 134.67 |


| Slots | Method | 1–3 | 4–5 | 6–7 | 8+ | Bracket 0 | Other levels | Gained vs greedy | Lost vs greedy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | greedy | 74/2,364 | 3,245/9,784 | 5,379/8,054 | 1,746/1,849 | 8,365/14,811 | 2,079/7,240 | — | — |
| 8 | pairs | 77/2,364 | 3,042/9,784 | 5,037/8,054 | 1,717/1,849 | 7,910/14,811 | 1,963/7,240 | 1,448 | 877 |
| 8 | people | 63/2,364 | 2,721/9,784 | 4,694/8,054 | 1,672/1,849 | 7,332/14,811 | 1,818/7,240 | 2,312 | 1,018 |
| 12 | greedy | 33/2,364 | 1,133/9,784 | 2,305/8,054 | 1,099/1,849 | 3,590/14,811 | 980/7,240 | — | — |
| 12 | pairs | 26/2,364 | 1,011/9,784 | 2,051/8,054 | 965/1,849 | 3,223/14,811 | 830/7,240 | 1,104 | 587 |
| 12 | people | 23/2,364 | 1,004/9,784 | 1,951/8,054 | 934/1,849 | 3,127/14,811 | 785/7,240 | 1,291 | 633 |
| 16 | greedy | 2/2,364 | 457/9,784 | 1,037/8,054 | 613/1,849 | 1,617/14,811 | 492/7,240 | — | — |
| 16 | pairs | 1/2,364 | 400/9,784 | 922/8,054 | 486/1,849 | 1,438/14,811 | 371/7,240 | 575 | 275 |
| 16 | people | 1/2,364 | 406/9,784 | 895/8,054 | 478/1,849 | 1,421/14,811 | 359/7,240 | 578 | 249 |
| 20 | greedy | 3/2,364 | 196/9,784 | 390/8,054 | 282/1,849 | 633/14,811 | 238/7,240 | — | — |
| 20 | pairs | 5/2,364 | 186/9,784 | 335/8,054 | 233/1,849 | 569/14,811 | 190/7,240 | 209 | 97 |
| 20 | people | 6/2,364 | 183/9,784 | 333/8,054 | 224/1,849 | 558/14,811 | 188/7,240 | 226 | 101 |
| 24 | greedy | 1/2,364 | 81/9,784 | 156/8,054 | 156/1,849 | 279/14,811 | 115/7,240 | — | — |
| 24 | pairs | 1/2,364 | 81/9,784 | 148/8,054 | 117/1,849 | 265/14,811 | 82/7,240 | 85 | 38 |
| 24 | people | 1/2,364 | 78/9,784 | 149/8,054 | 112/1,849 | 258/14,811 | 82/7,240 | 93 | 39 |
| 28 | greedy | 0/2,364 | 23/9,784 | 56/8,054 | 58/1,849 | 81/14,811 | 56/7,240 | — | — |
| 28 | pairs | 0/2,364 | 24/9,784 | 51/8,054 | 44/1,849 | 79/14,811 | 40/7,240 | 31 | 13 |
| 28 | people | 0/2,364 | 24/9,784 | 51/8,054 | 44/1,849 | 79/14,811 | 40/7,240 | 33 | 15 |
| 32 | greedy | 0/2,364 | 8/9,784 | 10/8,054 | 17/1,849 | 18/14,811 | 17/7,240 | — | — |
| 32 | pairs | 0/2,364 | 8/9,784 | 10/8,054 | 14/1,849 | 18/14,811 | 14/7,240 | 3 | 0 |
| 32 | people | 0/2,364 | 8/9,784 | 10/8,054 | 14/1,849 | 18/14,811 | 14/7,240 | 3 | 0 |
| 36 | greedy | 1/2,364 | 3/9,784 | 3/8,054 | 10/1,849 | 7/14,811 | 10/7,240 | — | — |
| 36 | pairs | 1/2,364 | 3/9,784 | 3/8,054 | 8/1,849 | 7/14,811 | 8/7,240 | 2 | 0 |
| 36 | people | 1/2,364 | 3/9,784 | 3/8,054 | 8/1,849 | 7/14,811 | 8/7,240 | 2 | 0 |
| 40 | greedy | 0/2,364 | 0/9,784 | 0/8,054 | 1/1,849 | 0/14,811 | 1/7,240 | — | — |
| 40 | pairs | 0/2,364 | 0/9,784 | 0/8,054 | 1/1,849 | 0/14,811 | 1/7,240 | 0 | 0 |
| 40 | people | 0/2,364 | 0/9,784 | 0/8,054 | 1/1,849 | 0/14,811 | 1/7,240 | 0 | 0 |
| 48 | greedy | 0/2,364 | 0/9,784 | 0/8,054 | 0/1,849 | 0/14,811 | 0/7,240 | — | — |
| 48 | pairs | 0/2,364 | 0/9,784 | 0/8,054 | 0/1,849 | 0/14,811 | 0/7,240 | 0 | 0 |
| 48 | people | 0/2,364 | 0/9,784 | 0/8,054 | 0/1,849 | 0/14,811 | 0/7,240 | 0 | 0 |


### Diagnostic grid

| Slots | Method | Affected | Clear | Edges | Weighted | Peak | Sweeps | Seconds | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | greedy | 7,888 | 46.74% | 7,941 | 10,170 | 10,381 | 0 | 0.2331 | 134.67 |
| 8 | pairs | 7,343 | 50.42% | 7,329 | 9,500 | 10,456 | 16 | 3.4369 | 134.67 |
| 8 | people | 6,854 | 53.72% | 8,076 | 10,454 | 10,381 | 12 | 2.5643 | 134.67 |
| 12 | greedy | 3,388 | 77.13% | 3,164 | 3,679 | 7,700 | 0 | 0.2265 | 134.67 |
| 12 | pairs | 2,974 | 79.92% | 2,798 | 3,297 | 7,768 | 16 | 3.4519 | 134.67 |
| 12 | people | 2,880 | 80.55% | 2,945 | 3,473 | 7,743 | 12 | 2.6799 | 134.67 |
| 16 | greedy | 1,550 | 89.53% | 1,461 | 1,612 | 5,498 | 0 | 0.2502 | 134.67 |
| 16 | pairs | 1,352 | 90.87% | 1,269 | 1,430 | 6,033 | 10 | 2.3586 | 134.67 |
| 16 | people | 1,317 | 91.11% | 1,288 | 1,453 | 6,045 | 8 | 1.9760 | 134.67 |
| 20 | greedy | 551 | 96.28% | 529 | 557 | 4,412 | 0 | 0.2498 | 134.67 |
| 20 | pairs | 474 | 96.80% | 456 | 483 | 5,214 | 8 | 1.9549 | 134.67 |
| 20 | people | 474 | 96.80% | 461 | 491 | 5,170 | 8 | 1.9307 | 134.67 |
| 24 | greedy | 233 | 98.43% | 229 | 235 | 3,463 | 0 | 0.2557 | 134.67 |
| 24 | pairs | 212 | 98.57% | 210 | 215 | 3,460 | 4 | 1.3171 | 134.67 |
| 24 | people | 211 | 98.58% | 211 | 216 | 3,460 | 4 | 1.1953 | 134.67 |
| 28 | greedy | 71 | 99.52% | 71 | 71 | 2,969 | 0 | 0.2398 | 134.67 |
| 28 | pairs | 68 | 99.54% | 68 | 69 | 2,966 | 4 | 1.2007 | 134.67 |
| 28 | people | 68 | 99.54% | 68 | 69 | 2,966 | 4 | 1.2302 | 134.67 |
| 32 | greedy | 18 | 99.88% | 18 | 18 | 2,598 | 0 | 0.2521 | 134.67 |
| 32 | pairs | 16 | 99.89% | 16 | 16 | 2,595 | 2 | 0.8458 | 134.67 |
| 32 | people | 16 | 99.89% | 16 | 16 | 2,595 | 2 | 0.8528 | 134.67 |
| 36 | greedy | 2 | 99.99% | 2 | 2 | 2,310 | 0 | 0.2628 | 134.67 |
| 36 | pairs | 2 | 99.99% | 2 | 2 | 2,307 | 2 | 0.8521 | 134.67 |
| 36 | people | 2 | 99.99% | 2 | 2 | 2,307 | 2 | 0.8534 | 134.67 |
| 40 | greedy | 1 | 99.99% | 1 | 1 | 2,079 | 0 | 0.2673 | 134.67 |
| 40 | pairs | 1 | 99.99% | 1 | 1 | 2,076 | 2 | 0.9412 | 134.67 |
| 40 | people | 1 | 99.99% | 1 | 1 | 2,076 | 2 | 0.8528 | 134.67 |
| 48 | greedy | 0 | 100.00% | 0 | 0 | 1,733 | 0 | 0.2898 | 134.67 |
| 48 | pairs | 0 | 100.00% | 0 | 0 | 1,730 | 2 | 0.9357 | 134.67 |
| 48 | people | 0 | 100.00% | 0 | 0 | 1,730 | 2 | 0.8701 | 134.67 |


| Slots | Method | 1–3 | 4–5 | 6–7 | 8+ | Bracket 0 | Other levels | Gained vs greedy | Lost vs greedy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | greedy | 12/206 | 2,622/7,082 | 4,473/6,683 | 781/840 | 7,888/14,811 | — | — | — |
| 8 | pairs | 14/206 | 2,393/7,082 | 4,161/6,683 | 775/840 | 7,343/14,811 | — | 1,328 | 783 |
| 8 | people | 13/206 | 2,213/7,082 | 3,885/6,683 | 743/840 | 6,854/14,811 | — | 1,793 | 759 |
| 12 | greedy | 8/206 | 1,004/7,082 | 1,919/6,683 | 457/840 | 3,388/14,811 | — | — | — |
| 12 | pairs | 9/206 | 854/7,082 | 1,696/6,683 | 415/840 | 2,974/14,811 | — | 958 | 544 |
| 12 | people | 8/206 | 839/7,082 | 1,638/6,683 | 395/840 | 2,880/14,811 | — | 1,051 | 543 |
| 16 | greedy | 1/206 | 422/7,082 | 889/6,683 | 238/840 | 1,550/14,811 | — | — | — |
| 16 | pairs | 2/206 | 388/7,082 | 748/6,683 | 214/840 | 1,352/14,811 | — | 431 | 233 |
| 16 | people | 2/206 | 361/7,082 | 744/6,683 | 210/840 | 1,317/14,811 | — | 472 | 239 |
| 20 | greedy | 0/206 | 144/7,082 | 306/6,683 | 101/840 | 551/14,811 | — | — | — |
| 20 | pairs | 0/206 | 131/7,082 | 261/6,683 | 82/840 | 474/14,811 | — | 145 | 68 |
| 20 | people | 0/206 | 131/7,082 | 257/6,683 | 86/840 | 474/14,811 | — | 150 | 73 |
| 24 | greedy | 1/206 | 65/7,082 | 147/6,683 | 20/840 | 233/14,811 | — | — | — |
| 24 | pairs | 1/206 | 67/7,082 | 124/6,683 | 20/840 | 212/14,811 | — | 38 | 17 |
| 24 | people | 1/206 | 67/7,082 | 124/6,683 | 19/840 | 211/14,811 | — | 38 | 16 |
| 28 | greedy | 0/206 | 28/7,082 | 35/6,683 | 8/840 | 71/14,811 | — | — | — |
| 28 | pairs | 0/206 | 28/7,082 | 32/6,683 | 8/840 | 68/14,811 | — | 4 | 1 |
| 28 | people | 0/206 | 28/7,082 | 32/6,683 | 8/840 | 68/14,811 | — | 4 | 1 |
| 32 | greedy | 0/206 | 7/7,082 | 7/6,683 | 4/840 | 18/14,811 | — | — | — |
| 32 | pairs | 0/206 | 7/7,082 | 5/6,683 | 4/840 | 16/14,811 | — | 2 | 0 |
| 32 | people | 0/206 | 7/7,082 | 5/6,683 | 4/840 | 16/14,811 | — | 2 | 0 |
| 36 | greedy | 0/206 | 0/7,082 | 2/6,683 | 0/840 | 2/14,811 | — | — | — |
| 36 | pairs | 0/206 | 0/7,082 | 2/6,683 | 0/840 | 2/14,811 | — | 0 | 0 |
| 36 | people | 0/206 | 0/7,082 | 2/6,683 | 0/840 | 2/14,811 | — | 0 | 0 |
| 40 | greedy | 0/206 | 0/7,082 | 1/6,683 | 0/840 | 1/14,811 | — | — | — |
| 40 | pairs | 0/206 | 0/7,082 | 1/6,683 | 0/840 | 1/14,811 | — | 0 | 0 |
| 40 | people | 0/206 | 0/7,082 | 1/6,683 | 0/840 | 1/14,811 | — | 0 | 0 |
| 48 | greedy | 0/206 | 0/7,082 | 0/6,683 | 0/840 | 0/14,811 | — | — | — |
| 48 | pairs | 0/206 | 0/7,082 | 0/6,683 | 0/840 | 0/14,811 | — | 0 | 0 |
| 48 | people | 0/206 | 0/7,082 | 0/6,683 | 0/840 | 0/14,811 | — | 0 | 0 |


## Reproduce the comparison

Computed with Python 3.13.5 on Windows 11, one worker on a shared AMD64 machine. Code revision `c0fb70833d0ed6b0e44ae1848139b1dd056ee65f`. Successful download 4.694 s, parsing 0.359 s. An earlier connection closed during input retrieval, before any timed attempt. The same checkpoint was resumed. Every recorded trial finished inside the registered budget. The slowest method took 5.277 s. Recomputation from a separate download verified all 72 receipts and the 50 paired comparisons. No individual records are included.

~~~sh
python -m university.ithaca.release
python -m university.ithaca.study replay --paired university/ithaca/paired.json
python -m pytest -q university/ithaca
~~~

Only the replay requires retrieving the published graph. All slot counts, occupancy vectors, per-level and per-load margins and sweep histories are available in [the aggregate observations](evidence.json).
