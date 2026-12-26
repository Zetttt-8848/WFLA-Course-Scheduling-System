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
