# Johns Hopkins · Fall 2026 教室压力研究

[登记文件](fixed.json)在求解前锁定两本科层次检索的 2,529 个键、校历与涉及的资源字段。只保留复建代码、摘要和校方链接。按[班表复建说明](../policies/HOPKINS.md)在本地取得公开查询记录，再用下列命令核对。发现改期或限额变动后应建立新版本，保留原试验。

~~~python
from university.homewood.observation import observed, cases
rows, coverage = observed("output/jhu")
print(coverage)
for design, rooms in cases():
    print(design)
~~~

- 732 个键有撤课、时间不明、容量争议或其他待核字段。另有 187 个 Peabody 键，不把其课程放到 Homewood 的教室。剩下 1,610 个 Homewood 键包含 919 个课号和 2,047 个组件时段，展开有 45,245 个日历场次。满额仅用于场地压力试验，无法得到上课人数。
- [注册处公共教学楼清单](https://studentaffairs.jhu.edu/registrar/general-pool-classrooms/)中的 15 个楼名与[技术教室目录](../policies/HOPKINS_ROOMS.md)按楼名匹配。两种口径均排除翻修信息未消除的 Shaffer 001。主口径名义 85 间、4,748 席。技术目录口径另含 Hackerman 和 Wyman Park，共 88 间、4,897 席。校方只列楼名，没有证实楼内每间是否归注册处管理。
- 按两种物理上课关系，分别考虑各班独立，或同一课号、同一讲课或研讨类型、同一整组日期和时刻的班别合在一处。后者保留所有列出的容量之和，讨论、实验和其余组件独立。缺少教务物理班号，两个条件均属假设。跨列课可能改变实际占用。
- 在两组场地中，分别对常态与逐栋停用做压力检查。共 68 项。时段仅按容量匹配，场地全空是乐观假设，按满额用房是压力假设。未核课程资格、教师、设备、教室的实际预留和本研共享，未给出真实缺房数。逐时段匹配也无法保证同一课程全学期使用同一间教室。

`WFLA_JHU_OBSERVATIONS` 设置为本地查询目录后，`python -m pytest -q university/homewood` 会增加原始数据复核。

## 计算与复核

~~~sh
python -m university.homewood.experiment --folder output/jhu --new output/jhu-matching.json --xlsx output/jhu-matching.xlsx
python -m university.homewood.experiment --folder output/jhu --archive output/jhu-matching.json
~~~

每个日期按实际开始和结束时刻切分为左闭右开的区间。同一时刻下课的房间可直接供下一班使用。逐门槛取不小于门槛的上课班数减去能容纳它们的房间数，正差给出缺房下界。按容量从小到大遍历房间，每次容纳最小的未匹配班，遇到无法容纳的班则跳过该房。这个构造决定同时段的最小缺房数。若更优匹配使用该房给较大班，交换较小和较大班的房间仍满足容量，因此每次贪心都不损失可匹配数。程序要求最大门槛差与这个构造逐项吻合。

独立复核从每个时刻直接查找仍在课内的组件，检查与事件扫描的全部区间和参与集合一致。报告按分钟加权的缺口、最坏时刻及发生原因。缺房时钟分钟把同一时刻只算一次，缺房间分钟则用该时刻缺房数乘持续分钟数。楼宇关闭与其自身的常态对照比较。完全允许每次换教室的模型只提供固定教室约束下的必要条件。所有结果属于第一版登记。后查的院系撤课、联列及[楼级容量冲突](../policies/HOPKINS_MAP.md)需使用独立修订版。

## 已归档的第一版

[原 68 项](pressure.json)以 `9fa0dac` 运行并在本地原查询上再次重建。查询条件的更新与[计算机系后查撤班](../policies/HOPKINS_LINKS.md)没有回填原试验。使用 `python -m university.homewood.experiment --xlsx output/first.xlsx` 可从公开证书重建工作簿。加 `--folder` 才检查本地全部班次。

| 条件 | 场地范围 | 最高同时用房 | 峰值缺口 | 累计缺房间分钟 |
| --- | --- | ---: | ---: | ---: |
| 分别上课 | 注册处楼名 | 156 | 71 | 723,855 |
| 分别上课 | 技术目录 | 156 | 68 | 664,340 |
| 同课同一讲课或研讨合班 | 注册处楼名 | 132 | 47 | 283,090 |
| 同课同一讲课或研讨合班 | 技术目录 | 132 | 44 | 245,675 |

这四种条件下首次达到最大缺口均在 10 月 28 日 15:00–15:30。合班后有 1,659 个场地时段请求，34,395 个日历场次。两种合班假设所需席位分钟同为 77,070,330。四组中均以 Gilman 停用带来的额外缺房间分钟最多。上述结果限定于所列教室、校历投影和条件性合班。没有核实每班都需要技术教室或实际只能使用这些房间。

## 改版登记

[修订试验](adjusted.json)另列 192 项。原先 1,610 个键中 1 个后查明确取消，19 个其余争议单列。分别考虑保留 1,609 个或只用 1,590 个无当前争议的键。采用注册处楼名范围，分别用技术目录标示、两版较低值或隔离五间容量不符教室。每组对照常态与每一栋楼停用。另研究全学期每一组件固定房间，容量不足时将临时空间作为另列的假设预算，不改动原资源。

## 学期固定教室的运行方法

~~~sh
python -m university.homewood.semester run --source output/jhu --folder output/room-terms
python -m university.homewood.semester collect --source output/jhu --folder output/room-terms --archive output/room-terms.json --xlsx output/room-terms.xlsx
python -m university.homewood.semester verify --source output/jhu --folder output/room-terms --archive output/room-terms.json
~~~

每一项把原班号投影为须共同出席的时段。新一轮中，同课合班条件还纳入院系明确交叉列示的两个本科记录，按两个原分母之和作场地压力，不把同列研究生人数加进本科需求。只要两项在同一天有任何重叠，它们就不能共用同一间教室。先保留逐时下界，再用不同排序依次选房。每个原容量候选都单独检查，按未放置的组件时段数和分钟数选出一份原预算课表。导出时保留未安排的每一项。它并未证明原预算最多能安排多少班。

另一个账户只用于计算最少追加多少间同类空间。给每间假设房间相同的 460 个名义座位。若构造仍高于下界，按最少可选房间优先再做一次配色，仍有差距时用单线程 CP-SAT 在下界直接检查可行性。对同一时段集合应用 AllDifferent，每项的教室只能从容量足够的连续编号范围中选。超时仍保留上下界。校验从源登记行和教学日重新展开，对每一间房逐日检查实际起止与容量。所有额外房间只在假设预算内出现，不能作为学校真实资源。

本地目录中的每个方案都附有冻结标识和两个独立的课表数组。中断时 `resume` 恢复，已写结果只复核。公开结果仅含汇总和摘要。五个班在五个日期两两相接组成奇环的测试说明，即使同时只需两间房，全学期保持同一间房也可能需要三间。

## 复核结果

[192 个情景的公开汇总](semester.json)按两种争议记录口径、三种容量口径、两种课堂合并口径和十六种场地状态交叉。代码版本 `f691868`。本地复核使用同一登记、同一原始投影和全部时段对应的教室数组。公共测试另做汇总一致性检查。复跑时间字段和机器记录会改变整份归档的哈希，应逐项比较 data 中的见证和下界。

| 场地不变且按现行索引 | 保留班号 | 需分房的时段 | 85 间下仍未放置 | 额外 460 座空间下界 | 已构造增加间数 |
|---|---:|---:|---:|---:|---:|
| 隔离争议，分开 | 1,590 | 2,026 | 515 | 68 | 68 |
| 隔离争议，合并 | 1,590 | 1,641 | 226 | 46 | 46 |
| 计入待定，分开 | 1,609 | 2,046 | 531 | 71 | 71 |
| 计入待定，合并 | 1,609 | 1,657 | 236 | 47 | 47 |

十二种常态和一百八十种整楼停用情景均构造到对应的下界。停楼时的追加间数落在 47–94。每一项原容量候选仍有缺口，表内未放置数仅是已找到方案的结果。班号、组件时段、日历上的每次课和实际选课人数是四个不同口径。本模型没有学校全体场地清单、占用与使用权、设备要求、实际到课规模或逐人需求，不能由该结果推断校方需要添建教室或真实学生获配率。

## 原预算与停楼恢复

[第三轮登记](continuity.json)保留上述 192 项。每个时刻、每个座位门槛，超过可用教室数的那部分需求必然有遗漏。不能把各时刻的缺口直接相加，同一项遗漏可能同时解释多个缺口。

令每个同时段集合为 \(C_j\)，其缺口为 \(b_j\)，每项未安排指示量为 \(z_i\)。对正缺口有 \(\sum_{i\in C_j} z_i \ge b_j\)。给各式任意非负整数权重 \(w_j\)，选整数分母 \(D\)。因每个指示量至多为 1，未安排量至少为

\[
\left\lceil \frac{\sum_j w_j b_j - \sum_i \max(0, \sum_{j:i\in C_j} w_j-D)}{D} \right\rceil.
\]

线性规划仅生成乘数建议。独立检查逐条按源日期、时刻和容量门槛重新找集合，以整数运算扣掉重复贡献。容量松弛的选择只有经过同一教室覆盖全学期的构造和逐日核验，才记作可服务量。上界和下界相等时只能说未安排组件时段数最少，其他目标的最优性另行判断。

停楼前以新的常态方案固定受损、未受损、原本未安排三组。局部修复只恢复第一组，保护性全局调整可以换房但要保留第二组，另保存不设该保护的全局对照。指标单位是跨学期重复的组件时段。没有实际整数学生名册时，任何指标都不计入全校通过率。必须先有同一处原始课程投影及第二轮本地方案。

~~~sh
python -m university.homewood.continuity run --source output/jhu --baseline output/room-terms --folder output/rooms-recovery
python -m university.homewood.continuity collect --source output/jhu --baseline output/room-terms --folder output/rooms-recovery --archive output/rooms-recovery.json
python -m university.homewood.continuity verify --source output/jhu --baseline output/room-terms --folder output/rooms-recovery --archive output/rooms-recovery.json
~~~

## 第三轮结果

[全部 192 组](recovery.json)共 732 个策略记录，独立复核原始时段和日期。下表单位均为重复组件时段。第二轮列使用同一场地状态的独立分房方案，撤销列从本轮常态方案删除关闭教室的分配。二者起点不同。每个停楼情景都有受损时段，范围 9 至 373。

| 状态和策略 | 情景 | 比第二轮遗漏少 | 比第二轮遗漏多 | 遗漏与无保护下界的差 | 新增无关损失的情景 | 无关换房的情景 |
|---|---:|---:|---:|---:|---:|---:|
| 常态全局 | 12 | 12 | 0 | 2–16 | 不适用 | 不适用 |
| 撤销 | 180 | 117 | 61 | 5–196 | 0 | 0 |
| 局部 | 180 | 180 | 0 | 3–42 | 0 | 0 |
| 保护 | 180 | 180 | 0 | 2–42 | 0 | 55 |
| 无保护全局 | 180 | 180 | 0 | 0–42 | 143 | 171 |

隔离争议并采用索引容量时，分开授课下由 515 个遗漏降至 455，下界 446。合并授课下由 226 降至 187，下界 185。全局达到下界的 6 个情景均为停楼。无关者不得换房且不得落空时，逐个保留其教室占用。即使所有存在候选教室的受损时段都能同时恢复，180 个场景也分别低于 95%。这是固定起点和局部条件的上界。允许无关项换房后需重新计算，不得沿用。局部求解中 93 项恢复了所有有选项的时段，84 项整数求解报最优，3 项没有候选。

以分开授课、隔离争议、索引容量、Krieger 停用为例，246 个受损时段中有 142 个在局部条件下没有选择，另 104 个最多恢复到核验方案中的 82 个（局部模型返回最优）。无保护全局恢复了 94 个，却连带损失 11 个、移动 933 个，并放置原本未获安排的 1 个。不得从少了 2 个遗漏推断修复更稳。面板计算时间合计约 5,173 秒，独立复核时间分列。同一面板的策略共享预算。整数松弛的中间状态单列，求解超时本身不证明无解。

```sh
python -m university.homewood.recovery_ledger --xlsx output/research/homewood-recovery.xlsx
python -m pytest -q university/homewood/test_recovery_ledger.py
```

## 第四轮登记与算法

[第四轮登记](bands.json)用于已看到第三轮部分失败后的开发回归。先试了 cleared、index 下的常态和 Krieger 停用，再把第三轮的 192 组完整纳入。每次停楼仍以第三轮原常态为起点。新常态不替换应急前课表。保留受损、原已服务且无关、原本就未获房间的三组，不为通过门槛改变口径。

1. **保留所有时刻冲突。** 为每个学期时段建立结点，两个结点只要在一个教学日有时间交叠就相连。仅合并闭邻域完全相同的结点。组内两两冲突，对组外的冲突也相同。把同样数量的教室分给该组时，要按容量再匹配每个结点。
2. **核对容量和保护。** 对任意房间容量 c，给该组的 ≤ c 房间数不得大于可放入这些房间的组内时段数。给该组的 > c 房间数不得少于组内受保护且需求 > c 的时段数。再约束总数至少等于保护数。这些条件对单组也充分。给定 q 间房，选全部被保护者，再补最小的其他需求至 q。对每个 c，所选需求中 > c 的数目恰为受保护的大需求数与 q 减去可放进小室的组内需求数二者中的较大值。排序后逐一配对即可。
3. **还原具体房间。** 线性规划先估计各容量档可分配数。整数模型以它和原分配为搜索起点，给每个组选具体房间，并检查同时有课的各组不得共享同一间房。局部搜索无解、分数值或未知状态均不作为原问题结论。固定房间集合后用最小费用流匹配班次，优先保留无关班和恢复受损班。
4. **回退不必要的移动。** 只允许在新房间和原房间两者中选。若回原室需要一起回退另一个班，则把它记作依赖。不断删去需要不能回退者的候选，直到不再变化。余下的都可同时回退，因为原安排已经无冲突。这个最大回退集合只在该二选一限制下成立。
5. **复核恢复上限。** 保留上轮的独立总缺口下界。固定无关班仍获安排，再以同一组整数不等式分别检验总缺口和受损组缺口。后者的必要条件允许原本未获安排者不占资源，仅用于证明上限；所有实际方案和报表都保留完整分母。复核从源日期重新计算这些不等式和每间教室占用，拒绝关闭、容量不足、跨日重复、丢失保护和原班替换。

需要本机授权的第三轮重放文件。下列命令须在核实并存有相符的第三轮归档后运行。中断后改用 resume，已完成的独立情景会先复核。仅有求解器内存参数和进程峰值，不提供全校服务时限保证。

~~~sh
python -m university.homewood.band_trial run --source output/jhu --baseline output/rooms-recovery --folder output/rooms-blocks
python -m university.homewood.band_trial collect --source output/jhu --baseline output/rooms-recovery --folder output/rooms-blocks --archive output/rooms-blocks.json
python -m university.homewood.band_trial verify --source output/jhu --baseline output/rooms-recovery --folder output/rooms-blocks --archive output/rooms-blocks.json
~~~

## 第五轮局部备用室登记

在[第五轮登记](reserve.json)中保留第三轮的 180 个停楼起点，不采用第四轮的替代基线。受损时段须转入同一间可覆盖全部教学日的教室。其余每项严格原地保留，包括原本未排时段。分别设定受损组恢复 95% 和 100% 两个目标，未增加资源的结果始终单列。每间新增的假设房间最多有 460 席。可行追加数仅在有独立复核的跨日排法时报告。下界须有可复核的不等式证据。只有两者相等才认定最少。

在一个实际时刻，取同时受损的一组时段 S。剔除固定的无关授课后，能覆盖其中至少一项全部日期的现有房间并集为 N(S)。如果可追加 y 间，该组至少有 |S| − |N(S)| − y 项仍需放弃。多组时刻按非负整数加权，在总恢复目标允许遗漏的范围内，扣除同一项被重复计入的部分，可证明对任意全天候新室均适用的下界。虚拟房间的测试只用于量化缺口，不能当作学校实际批准，也不涉及任何学生恢复率。

### 下界与复核

对第 j 个受损集合，记 \(b_j = |S_j|-|N(S_j)|\)，可遗漏数 \(a = \lfloor(100-p)A/100\rfloor\)，其中 \(p\) 为 95 或 100，\(A\) 为受损时段数。\(w_j\) 是非负整数权重，\(D=10^6\)。将遗漏指示量在各集合中的贡献相加，总数至多为 \(aD+\sum_i\max(0,\sum_{j:i\in S_j}w_j-D)\)。只要权重和为正，就有

\[
y \ge \left\lceil
\frac{\sum_j w_j b_j - aD - \sum_i\max(0,\sum_{j:i\in S_j}w_j-D)}{\sum_j w_j}
\right\rceil.
\]

从二分图最大匹配的未匹配时段沿交替路找候选集合。线性规划给出乘数建议。复核器不读取匹配的断言，从原日历、无关授课占用和座位重建每个集合的可选房间并集。组内只算一次，跨组重复的遗漏另扣除。

按下界逐间增加候选数。先用第三轮已有局部方案补排，必要时用 CP-SAT 联合选择全部受损时段的房间或遗漏，约束每个时刻同室最多一项。达到目标就保留本轮可行候选。最坏可以按失去的原房间逐间提供假设备用室，仍未获排的原有时段继续保留。用到的每间新室另记最大班额需求。该容量列表给出一种排法，未证明座位之和或备用室使用次数最少。测试包含 24 个穷举对照和 3 个时段两两相交但从不同时出现的实例，后者只凭瞬时下界无法证明固定室最优。

在相同第三轮归档及对应本地方案上执行。再次重放会重新记录时间。完整报告的哈希应在同一批次的运行与复核之间比较。中断使用 resume。

~~~sh
python -m pytest -q university/homewood/test_reserve_plan.py
python -m university.homewood.reserve_trial run --source output/jhu --baseline output/rooms-recovery --folder output/room-reserve
python -m university.homewood.reserve_trial collect --source output/jhu --baseline output/rooms-recovery --folder output/room-reserve --archive output/room-reserve.json
python -m university.homewood.reserve_trial verify --source output/jhu --baseline output/rooms-recovery --folder output/room-reserve --archive output/room-reserve.json
~~~

## 第四轮对照与复核结果

[完整汇总与日志](block_results.json)包含全部 192 个情景、552 条策略记录。用 `python -m university.homewood.band_ledger --xlsx output/research/homewood-blocks-v4.xlsx` 可离线生成表格。使用本地原始记录的全程重建见上方 `band_trial`。第三轮的常态、停楼受损组和所有未获配项均保留。下列比较中，全局对第三轮全局，保护和恢复优先均对第三轮保护。

| 场景及策略 | 总遗漏减少 | 全局下界取等 | 无新增损失下界取等 | 恢复数增 / 减 | 出现连带损失 |
|---|---:|---:|---:|---:|---:|
| 12 常态，全局 | 11 | 11 | 不适用 | 不适用 | 不适用 |
| 180 停楼，全局 | 164 | 163 | 10 | 85 / 80 | 167 |
| 180 停楼，保护 | 109 | 3 | 125 | 101 / 3 | 0 |
| 180 停楼，恢复优先 | 106 | 3 | 122 | 101 / 0 | 0 |

两列下界可能同时取等，不能求和。全局与带保护的取等都只表示总遗漏这一项。恢复优先保留第三轮可行见证，所以不会出现恢复数倒退。无新增损失时，即使允许其他已安排班次换房，180 个情景的受损恢复上限也全部小于 95%。全局方案在 167 个情景下让原本完好的班次落空，不能作为无损恢复。未达到下界、限域失败、超时均不证明原模型无解。

例如 cleared、index、separate 的 2,026 个重复授课时段，在常态 85 间房条件下遗漏从 515 到 455 再到 446，最后一个数与下界相等。若 Krieger 关闭，仍以第三轮常态为起点，246 项受损。保护策略遗漏数从 619 降到 606，恢复数从 82 升至 91，另有 319 项无关授课换房但没有新增损失。已证最多可恢复 94 项。全局方案虽只遗漏 584 项并恢复 158 项，却损失 49 项原本完好的时段。这里不含实际注册、教师、教室许可和学生课表。

## 备用室追加量复核

[第五轮](reserve_results.json)在 180 种停楼情形、两个恢复目标上均给出可行的逐日见证，详细班次安排保留在本地。原资源的局部方案没有一种达到受损时段 95%。各情景只关闭一栋楼。情景数不相加成房间数，时段数也不能换算成获配人数。

[第六轮](reserve_rank.json)不挑选新方案。沿用第五轮完全相同的不等式、候选房间和见证，把每个受损时段的累计权重记作 \(p_i\)。最多可放弃 \(a\) 个时段。扣除的最大贡献恰好是最大的 \(a\) 个 \(p_i\) 之和 \(T\)。对于任意 \(D\ge0\)，都有 \(T\le aD+\sum_i\max(0,p_i-D)\)。取第 \(a\) 大的权重时等号成立；\(a=0\) 时取最大权重。于是原下界中的固定扣除项可以换成 \(T\)。这个上限对单独的加权式精确，不代表全部冲突同时可解。公开摘要包含频数和原不等式的摘要。查验具体时段成员须使用本机已核对的第五轮证书。

| 恢复目标 | 情景 | 追加数已证最小，第五轮 | 追加数已证最小，第六轮 | 下界提高 | 上下界最多相差 |
|---|---:|---:|---:|---:|---:|
| ≥95% | 180 | 40 | 171 | 140 | 1 |
| 全部 | 180 | 180 | 180 | 0 | 0 |

例如 cleared、index、separate 的 Krieger 停楼，在 246 个受损时段中原资源局部排回 82 个，追加 11 间可排回 235 个，追加 12 间可排回 246 个。其余时段位置冻结，基线原有的空缺未解决。两个教室数均已证为相应目标最少数。教室容量为这一见证的需求，不是逐间最小座位数。追加量只适用于本模型中的通用教室，不证明学校实际可用。

[第七轮登记](color.json)保留全部 360 项，针对 9 个仍差一间的情景，用整学期一致的房间标号检查能否构造少一间的排法。没有把限时未找到解写成缺少一间的证据。

~~~sh
python -m university.homewood.reserve_refine check
python -m university.homewood.reserve_ledger --xlsx output/research/homewood-reserve-v6.xlsx
python -m pytest -q university/homewood/test_reserve_refine.py

# 完整重放需要与仓库内第五轮摘要相匹配的本地班次记录
python -m university.homewood.reserve_refine replay --folder output/room-reserve
~~~

## 第七轮结果与统一教室配置

[九个原始缺口](color_results.json)各自已有少用一间的跨日排法。先将同等教室暂按总数优化，仍逐间处理原有合法位置。再把同时上课的时段用不同房间标号，整学期同一时段保持同一标号。任何一次建模失败都不能冒充下界证明。全部 360 项都有独立的整数下界和达到下界的可行方案。其中 351 项复用此前证书，9 项为本次补齐，原有失败搜索与耗时均保留。

假设每次只需应对这些情景之一，逐情景按所需容量从大到小排列，取各列最大值可得到一个通用方案。恢复至少 95% 时最少 17 间，现有排法 2,075 座。完全恢复最少 18 间，现有排法 1,787 座。不同分配并未最小化座位数。只知道两组追加房间数的最小值，不能据此推出要求更低反而要更多座位。[下一轮](fleet.json)保留这些成本上限和全部原始结果，单独研究总座位数。

~~~sh
python -m university.homewood.color_ledger --xlsx output/research/homewood-minimum-v7.xlsx
python -m pytest -q university/homewood/test_color.py university/homewood/test_color_ledger.py
# 完整重排另需本地原始投影和相符的第三轮常态方案
python -m university.homewood.color_trial run --source output/jhu --baseline output/rooms-recovery --folder output/color
python -m university.homewood.color_trial collect --source output/jhu --baseline output/rooms-recovery --folder output/color --archive output/color.json
~~~

## 第八轮 · 一套备用教室该有多少座

[预登记](fleet.json)冻结第七轮的每一种停楼。每次只发生一种情形，保持未受损的同一批课在原地，原缺排不挪出分母。每个受损的重复时段整学期只可用一间教室。房间是假想的通用资源，未核实校方房屋、设备、通勤或使用许可。不能将恢复时段数当作学生或教师人数。

|受损时段目标|固定最少间数|前版足够座数|各容量下界合计|本次足够座数|下界配置可直接复用旧排法|改排至下界|仍需旧排法|
|---|---:|---:|---:|---:|---:|---:|---:|
|95%|17|2,075|637|1,830|111|56|13|
|100%|18|1,787|1,047|1,047|146|34|0|

完全恢复所需的最小组合依座数排列为 460、180、63、40、36、35、30、30、30、20、18、17、16、16、16、15、14、11。每一位均有下界支持。17 间的 637 只是逐列下界。13 项首试未达到，改用第七轮见证构造共用上界。不能据此声称追求 95% 必然比追求 100% 贵。

每个阈值 q 分别核算。对某日某时刻、需求至少 q 座的受损子集，扣去所有可用本地教室后，仍缺的部分必须由足够大的备用室或缺排承担。对多个子集按非负整数系数相加，按允许缺排数扣除被重复计价最高的若干时段，向上取整得到大于等于 q 座的最低间数。[全部下界摘要](fleet_bounds.json)记录阈值次数、证书摘要与每次必要容量。跨情景逐列取最大后再试排。

[完整结果](fleet_results.json)逐次记录是否沿用旧方案、分阶段用时、回退、任课时段恢复与未安排量。主模型对每个同时集合按所需座数设置分层上限，第二步求整学期一致的房间编号。只有不能着色的集合有不可行证据时才排除整组。每次按实际日期重建教室占用。摘要可离线复查，全量见证需本地原始数据和前轮方案。

~~~sh
python -m pytest -q university/homewood/test_fleet_bounds.py university/homewood/test_fleet_search.py
python -m university.homewood.fleet_ledger --xlsx output/research/homewood-fleet-v8.xlsx
~~~

本地验证时 `SOURCE` 指向原始课表目录，`V3`、`V5`、`V7` 指向前轮当地保留方案，`FLOOR`、`TRIAL` 指向两次独立计算目录。下列两行分别以 `run`、`collect` 顺序在空目录重做。复核既有中间文件时改用 `verify`，不要覆盖冻结归档。

~~~sh
python -m university.homewood.fleet_bounds run --source SOURCE --baseline V3 --folder FLOOR --archive output/research/new-floors.json
python -m university.homewood.fleet_trial run --source SOURCE --baseline V3 --reserve V5 --color V7 --folder TRIAL --archive output/research/new-trial.json
~~~

新的运行环境和耗时不会与旧文件逐字节相同。第二条的候选从仓库内已核对的下界读取。[后续联合下界](portfolio.json)改为在同一次停楼内共享不同容量档的缺排预算，保留未解决记录。

## 联立不同容量档，消除 17 间方案的上下界差

[预登记](portfolio.json)保留第八轮失败和每一套原方案。[归档](portfolio_results.json)的统一组合为 **250、95、40、36、30、30、20、17、16、16、16、16、16、15、12、11、11**。固定 17 间、每次只发生一次预设关闭、其余课程不得移动、目标为恢复 95% 直接受损授课时段时，最低总座数 **647**。这是对通用假想教室的有条件结论。各轮必要座数分别为 637、642、644、646、646、647、647。前一个 647 座组合被否决，后一个满足全部条件。167 次沿用第八轮安排，13 次重新排房。53 次排房中 29 次产生排除当前组合的不等式，24 次取得可重用的安排。

**独立下界。** 记 Y(q) 为至少有 q 座的备用室数。在某一教学日的一分钟内，对某一当地房间设非负价格，则所有占用该房间的时段合计最多被收一次。对需要至少 q 座且使用备用室的时段设同样的计费，最多收费 Y(q) 次。一个跨天时段只能使用同一间教室，先逐房加总价格，再取可选房间中的最低值。用备用室也可选，此时对所有不大于该项需求的门槛累计收费。如果原来允许有 a 个时段不恢复，扣掉 a 项最贵的最低价格得到必要总额。因此所有 Y(q) 的带权和加上当地教室收费上限不得低于必要总额。线性规划只负责找出候选价格。[整数复核](portfolio_check.py)根据日期、本地选择、座数重算不等式和扣减，不依赖浮点最优状态。

**为什么足以证明最低座数。** 从第八轮逐列下界出发。若一条单调不等式尚不满足，则更大的有效方案至少要在该式中的一档提高 Y(q)。将恰好下一间升至 q 座，对这些必要分支逐一入队，按总座位非降序找第一份满足当前全部不等式的组合。任何满足条件的更大组合都至少逐列覆盖其中一个分支，不会被略过。最后以实际排法回放 180 种停楼。未受损课程保留原位，原缺课仍列出。设备、真实可用库存、学生恢复和个人通勤均不能由本实验推出。

~~~sh
python -m pytest -q university/homewood/test_portfolio_check.py
python -m university.homewood.portfolio_ledger --xlsx output/research/homewood-portfolio-v8a.xlsx
python -m university.homewood.portfolio_trial run --source SOURCE --baseline V3 --previous TRIAL --folder WORK --archive output/research/portfolio.json
~~~

最后一行要求本地获准原始材料。对同一 WORK 先用 run，再用 collect、verify 分别归档和验证。原始逐日排房、收费点和房间分配未转载。
