# Berkeley · How workload information changed course choices

**61 undergraduates · One college · Hypothetical course pairs**

[Borchers and Pardos, 2025](https://doi.org/10.18608/jla.2025.8473) asked participants to choose between two courses meeting the same requirement. The catalogue experiment varied whether students saw predicted workload. The study provides a reason to measure mental effort, time and stress separately. It does not estimate the effect of attending several demanding classes in a row.

The prompts omitted meeting time, location and seats. Choices were elicited in a survey. There is no verified request population, assignment record or campus feasibility measure here. The sample includes 11 first-year students and 50 in later years. The study term and a representative grade-by-major distribution remain unverified.

## What can be checked directly

| Source | Reported design or result | Arithmetic check |
| --- | --- | --- |
| [OSF preregistration](https://osf.io/4kqyr/) · questions 6, 7, 11 and 13 | 30 control and 30 intervention choices per participant. Target 50, recruitment goal 60. | At the reported sample size, 3,660 choices would be expected under this design. |
| [Article, §§3.1–3.3](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=5) | 30 university and 25 college pairs, 3,355 ratings. | 61 × 55 = 3,355, 305 fewer than the preregistered design at the same sample size. |
| [Procedure, §3.5](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=8) | The same 60 pairs for all students, half under each condition. | The two descriptions differ by 5 prompts per participant. |
| [Predictions, §3.3](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=6) | Workload predictions for 145 unique courses. | 60 common pairs could display at most 120 courses, a difference of 25. A larger pool could have preceded the final pairs. |
| [Table 1](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=9) and [Table 3](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=11) | Both captions refer to 3,355 pairs. | The [published model script](https://github.com/CAHLR/course-selection-JLA/blob/b4ec6857e0f58e7085c50396bbbd454d65d8abc8/4-modeling.R#L29-L68) uses intervention rows for the joint workload dimensions and both conditions for the interaction model. The caption alone cannot establish the fitted row count for each model. |

The [prompt generator](https://github.com/CAHLR/course-selection-JLA/blob/b4ec6857e0f58e7085c50396bbbd454d65d8abc8/2-generate-html.ipynb) loads a final list of pairs and alternates conditions starting with intervention. The [preprocessing code](https://github.com/CAHLR/course-selection-JLA/blob/b4ec6857e0f58e7085c50396bbbd454d65d8abc8/3-analysis.ipynb) retains completed responses with a reference field and identifies pair questions by prompt text. The [pinned code release](https://github.com/CAHLR/course-selection-JLA/tree/b4ec6857e0f58e7085c50396bbbd454d65d8abc8) contains no final pair file or model input table. Its exports directory contains only a placeholder. We cannot tell how many questions were presented, skipped, filtered or otherwise changed from the protocol.

## A separate calculation from Figure 4

The [published plot](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=12) gives three intervention proportions and 95% intervals. The [plotting code](https://github.com/CAHLR/course-selection-JLA/blob/b4ec6857e0f58e7085c50396bbbd454d65d8abc8/4-modeling.R#L150-L216) counts choices in each bin and calls R's [exact binomial test](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/binom.test.html). Assuming that code produced the plot, we can test which integer totals would put all three marks of each bin in their published positions. These are conditional aggregate reconstructions.

| Course A had lower predicted workload | Course A had fewer credits | A choices / ratings | Fraction choosing A | Equivalent pairs per participant if complete |
| --- | --- | ---: | ---: | ---: |
| No | No | 374 / 915 | 40.87% | 15 |
| Yes | No | 313 / 427 | 73.30% | 7 |
| Yes | Yes | 232 / 366 | 63.39% | 6 |

The code tests strictly lower values. A no can include a tie. The paper reports no fourth bin where A has fewer credits and a higher predicted workload.

The fitted denominators total **1,708 ratings**, 122 below the planned intervention count. If these ratings and Table 3 share the same data, the control remainder is 1,647. Dividing by 61 gives 28 and 27. That split agrees with alternating conditions over 55 complete pairs. It is one possible explanation. The graph does not reveal which questions any person saw. Repeated decisions by the same participant can be correlated. We use the intervals solely to check the graphic, without treating repeated ratings as independent evidence about the population.

### Numerical checks

The eight horizontal grid lines span probabilities 0.40 through 0.75. In PDF points from the top, the fitted axis is y = 466.658967 − 495.891971p, with a maximum grid error of 0.004020 points. We read the centre of each dot and the ends of each vertical stroke. For denominators 1 through 3,660 we retained every integer numerator consistent with the dot. For each candidate k of n we checked that the lower bar encloses the root of Pr(X ≥ k) = 0.025 for X binomial with n trials. We applied the same check to n − k at the complementary upper endpoint.

Both a floating-point upper-tail calculation and a separate rational-axis, 42-digit decimal lower-tail calculation agree at 0.010 points. The bounds describe agreement with drawing coordinates. Changing the axis or confidence method requires a new analysis.

| Allowed error in PDF points | First bin | Second bin | Third bin |
| ---: | --- | --- | --- |
| 0.005 | 374/915 | 313/427 | 232/366 |
| 0.010 | 374/915 | 313/427 | 232/366 |
| 0.020 | 374/915 | 313/427 | 232/366 |
| 0.050 | 374/915 | 313/427 | 232/366 |
| 0.100 | 372/910, 374/915, 376/920 | 313/427 | 232/366 |

## What the odds ratios can support

[Table 1](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=9) reports conditional odds ratios of 1.34 for lower time load, 2.85 for lower mental effort and 2.03 for lower stress. The pairwise comparisons in [Table 2](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=11) use one degree of freedom. Recomputing the tail probabilities from the printed chi-square statistics gives the following checks.

| Comparison | Statistic | Published p | Recomputed p |
| --- | ---: | ---: | ---: |
| Time and mental effort | 28.49 | <.001 | 9.4184e-08 |
| Time and stress | 7.39 | .007 | 0.0065587 |
| Mental effort and stress | 3.10 | .078 | 0.078292 |

The difference between mental effort and stress does not clear a 0.05 threshold here. These results do not determine how much weight each person would put on workload or justify a fixed penalty for consecutive classes.

In [Table 3](https://learning-analytics.info/index.php/JLA/article/download/8473/7897/44745#page=11), the control group is the reference. A reported interaction is a **ratio of odds ratios**. The estimated within-intervention odds ratio combines that term with the corresponding control coefficient on the odds scale, holding the other indicators fixed.

| Indicator | Control | Interaction | Implied intervention |
| --- | ---: | ---: | ---: |
| Fewer credits | 1.21 | 0.52 | 0.6292 |
| Lower predicted workload | 0.70 | 5.68 | 3.9760 |

Products use the printed rounded estimates. Coefficient covariances would be necessary to compute their uncertainty. The interaction p-values cannot be assigned to these products.

## Reproduction

Checked 2026-12-29. [Measured coordinates and source fingerprints](berkeley.json) support offline replay. The first three commands are local. The last one optionally uses PyMuPDF and public HTTPS to recheck the publisher's PDF, registry answers and pinned repository inventory. It reads no response files and executes no external code.

~~~sh
python -m university.provenance.empirical_requests.berkeley_report
python -m university.provenance.empirical_requests.figure_check
python -m pytest -q university/provenance/empirical_requests/test_berkeley.py
python -m university.provenance.empirical_requests.source_check --fetch
~~~

A rate-limited GitHub API can prevent the last check. If you already have a copy of the pinned public repository, save the output of the following command there as UTF-8. Pass its path with `--fetch --inventory FILE`. This compares every path and blob identifier. The supplied list alone cannot attest to its origin. The article and registry are still checked.

~~~sh
git ls-tree -r b4ec6857e0f58e7085c50396bbbd454d65d8abc8 > inventory.txt
~~~
