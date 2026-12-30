# 固定原始课表时，哪些安排已经能够确认？

**UT Austin · Fall 2026 · Post-study evidence bounds.** For 784 of 2,884 previously scheduled positions, the three principal exam intervals are fully known and do not overlap. For 2,100 positions at least one interval remains unresolved. No earlier placement has evidence sufficient to validate every required activity. These are fixed-plan bounds on repeated simulations. They do not establish actual student outcomes.

## 口径

沿用[原事件后的六门选课](../events/RESULTS.md)及[逐门证据复查](../assessments/README.md)。固定 24 个面板中的全部 216 个条件，保留 12,960 个原始请求位置。只检验已获得完整课程的 2,884 个位置能否原样保留。另 10,076 个仍在分母中。没有替换课程、释放外部占用或分配新权限。

对每个条件分别将原有 K 个位置划为已知相容、待核、已知不符。先检查已有不符，再处理未知，避免一处未知掩盖另一处确定冲突。下界是该行检查已知相容的人次。上界是 K 减去确定不符的人次。上界表示必要限制，未保证待核者能同时满足要求。两端都只针对原课表与该行检查范围。缺少全校登记需求和真实资源，学校正式结果为空。

| 固定课表上的检查 | 已知相容 | 待核 | 确定不符合该行条件 | 上界 | 上界低于目标的条件 | 目标待核的条件 |
|---|---:|---:|---:|---:|---:|---:|
| 三门正常考试 | 784 | 2,100 | 0 | 2,884 | 212 | 4 |
| 再保留可选重考 | 784 | 1,858 | 242 | 2,642 | 212 | 4 |
| 三门正常考试另避开紧邻双考 | 0 | 2,100 | 784 | 2,100 | 212 | 4 |
| 三门正常考试、重考和紧邻双考 | 0 | 1,858 | 1,026 | 1,858 | 212 | 4 |
| 全套资料确认 | 0 | 2,884 | 0 | 2,884 | 212 | 4 |
| 若两门明确参与的课程要求新增现场出席 | 0 | 990 | 1,894 | 990 | 216 | 0 |
| 若再含给出讲座日期选择的课程 | 0 | 880 | 2,004 | 880 | 216 | 0 |
| 若全部研讨课都要求新增现场出席 | 0 | 0 | 2,884 | 0 | 216 | 0 |

每个条件的目标人数独立按原始 N 的 95% 向上取整，未跨条件抵消。上表所有行均没有任何条件的已知相容人数达到目标。末三行专门测试“在原课表之外必须再去现场”的假设。它们不能用于推断真实学生必须现场出席。

## 先区分考试、偏好和缺证

- **三门正常考试**　C S 312、M 408C、BIO 311C 对应已知要求。只有微积分时段欠缺的有 624 人次，只有生物课时段欠缺的有 806 人次，两门都缺的有 670 人次。已查明的正常考试无重叠。考场不全，未推断考场间移动可行。
- **可选重考**　若希望保留第三次计算机考试的自选重考机会，另有 242 人次与微积分考试重叠。它们同时缺生物课确定时段。只在这一偏好下计为确定不符，没有扣减正常考试结果。
- **密集负荷**　若希望避免同一天两场正常考试间隔不超过 30 分钟，原始 784 个三门时段齐全的位置全部触及该条件。每个位置有 240 分钟考试，跨度 270 分钟。该偏好未作为校方规定。合并重考与间隔两项时按个人取并集。
- **全套资料**　化学讲课 352 门次的文件前后不一致，另 2,532 门次有可选替代考试。实验课 2,604 门次的文件只给出组别示例、周区间和时长，280 门次缺对应链接。没有一项实际实验分组得到确认。还需核实研讨课作业、讲座方式、考试场地及权限。因此全套下界为零。这没有证明任何一个人无法上课。

## 为什么现场讲座会改变结论

[校方讲座归档页](https://undergraduates.utexas.edu/first-year-experience/herbert-family-university-lecture-series/lecture-series-archive)描述至少参与一场或线上观看并讨论的通用要求。[当期页面](https://undergraduates.utexas.edu/first-year-experience/herbert-family-university-lecture-series)在本次核查时仍将 2026 秋季资料列为待公布。没有把录像、活动许可或现场座位当作已经取得。

沿用[旧版四个晚间时段](../../../policies/AUSTIN_EVENTS.md)，分别检查 2 门明确要求参与的课程、另加给出两日选择的课程、以及全部研讨课。三种假设均只考虑额外现场出席，不准取消现有课程，原有八项个人负荷不得增加。若现场活动与原有时段相撞，无法原样追加。即使不相撞，每个活动也必然增加 60 分钟的 09:00–17:00 以外负荷。因此上述上界不依赖任何未核实的票量。原有活动时段依据来自大纲，未取得当期全校实际分配。

## 再现

[逐条件匿名记录](bounds.json)保存原 K、保留的分母、各类证据和每一项上界。进度表单独保留原 K 作为背景，不给新方案填入 K 或学校验收值。第一套检查按原有课程组合计数并比较半开时间区间，第二套逐位置构建每分钟占用集合，独立复核重叠、间隔、分母与活动范围。CSV 含 216 × 8 行。此步骤只审查已存结果，不调用求解器。

~~~sh
python -m university.longhorn.neuro_follow.readiness
python -m university.longhorn.neuro_follow.readiness --csv fixed-assessment-bounds.csv
python -m pytest -q university/longhorn/neuro_follow/readiness
~~~
