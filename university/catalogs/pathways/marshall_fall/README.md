# USC Marshall 秋季分班与课间余量

[会计培养示例](https://students.marshall.usc.edu/sites/default/files/2026-10/ACCT%20F26%20and%20Later.pdf)的大三秋季有 ACCT 456 和 ACCT 451。按 [2026 秋季会计分班](https://classes.usc.edu/term/20263/program/ACCT/school/ACTN)，前者的讨论班 14058 周五 10:00–11:50，后者的实验班 14064 和 14065 均在周五 12:00–13:50。**两课间恰好 10 分钟**。按每门选一讲课和一个配套班，3 × 6 种班号组合在间隔要求为 0 或 10 分钟时均不冲突。改为 11 或 15 分钟后均不满足。这一局部结论不取决于同栏 ECON 352x 的释义。讨论和实验的关联限制仍须学校确认，10 分钟也未必能走到下一间教室。[独立复算记录](data/audit.json)列出班号、时刻和来源。

## 比较范围

2026-12-26 选取[商学院索引](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs)中适用于 2026 秋起的 7 张图，5 张新生图和 2 张转学生图共 5 个目录 ID。将 25 个不同年级的秋季栏分别投影到同一份 2026 秋季 [USC 校级班表](../../../policies/usc.py)切片。首栏 7 个可以按当季入学理解，高年级栏是将来课程结构用当季供给测试的情景。没有把某个学生串成纵向记录，也没有推断将来开课。

* 77 个单课号或明确任选位置共 49 个不同课号。另 33 个位置包括类别、建议及未解斜线，保留在 `outside` 中。[上游样表](../marshall/)另报空白和注释，不计入 110 个位置。
* 对每个可用课号取一讲课，以及出现的每种零学分配套类型各一个，限讨论、实验和测验。检查讲课学分范围和固定周时段。混合组件不能判定、未定时段、班号冲突等在[分班摘要](data/panels.jsonl)逐项标记。任选格只需有一个候选。多个讲课与配套班的真实关联、排除关系、跨列、名额、各周生效日期和资格均未知。D-clearance 标志单独计数，没有该标志也无法证明可以注册。
* `literal` 按样表原课号查找。[注册处的后缀说明](https://arr.usc.edu/registration-services/)提示 x 涉及修读限制。`x_suffix_review` 只把 ECON 351x、352x 与无后缀的同号分班试配，未确认等价或学生可修。另一项 `exclude_disputed_internship` 单独省略 BCA 大二秋季 CTPR 410，原因见下。各敏感性方案均沿用未受影响的基线行。[结果](data/cases.jsonl)去重后 66 次试算，其中 46 次所有纳入位置都有时段。未覆盖的位置使整次结果保持空值，和有资料但时刻冲突的零值分开。

|25 个秋季栏的情景|有不冲突组合|资料不全|有候选但彼此冲突|至少一个组合无许可标志|
|---|---:|---:|---:|---:|
|原课号，间隔 0 或 15 分钟|18|7|0|3|
|两门 x 课试配，0 分钟|22|3|0|4|
|两门 x 课试配，15 分钟|21|3|1|4|

原课号情景中有 6 栏既没有 `outside` 位置，又能找到不冲突组合。五份新生图的首栏都能找到不冲突组合，但五份都要使用至少一个带许可标志的分班。两份转学生图首栏涉及 x。试配后会计大三秋季三门课有 234 种组合，0 分钟时 146 种不冲突，15 分钟时为零，原因包括上面的局部障碍。这里的分母为样表栏或班号组合，不能估计学生覆盖率。

## 时间成本

每个周时段用左闭右开的分钟集合表示。间隔假设只向右补至当日结束，影响同课不同班号和跨课班号之间的冲突检测，不增加上课时间。每日跨度从当天第一节开始到最后一节结束。按三个指标同时求小，包括最长单日跨度、全周日内空档和 09:00–17:00 以外的上课分钟。窗口及课间余量是研究假设。未加入通勤、作业、考试、偏好权重和实习现场。各指标最小值未必同时可取。

[电影商业样表示例](https://students.marshall.usc.edu/sites/default/files/2026-10/BCA%20F26%20or%20Later_0.pdf)首栏的 MATH 118、BUAD 304、WRIT 150 和 CTCS 190 在 0 分钟假设下共 21,555,072 种课内有效班号组合。按课号及时间等价合并后，最多检查 834,624 种组合。按原班号计，3,342,561 种无跨课冲突，全部涉及许可标志。四个互不支配的取值如下。加入 15 分钟间隔后，课内筛选已将分母变为 20,575,296，其中 590,133 种无跨课冲突，窗口外至少 50 分钟。

|最长日跨度|周空档|窗口外|对应班号组合|
|---:|---:|---:|---:|
|230|60|50|2688|
|260|50|50|240|
|290|80|0|24|
|320|50|0|44|

BCA 大二秋季另有争议。图示把 CTPR 410 放在此栏，[院系说明](https://students.marshall.usc.edu/current-students/academic-advising/academic-programs/joint-programs/business-cinematic-arts-bca)写大二第二学期。[当季 CTPR 表](https://classes.usc.edu/term/20263/program/CTPR/school/CNMA)两个时间都在晚间。按原栏且无额外间隔，窗口外至少 180 分钟，省略这门课时下界变为 0。未把省略视为可免修。

## 复算

`search.py` 按同课号、原时段和加间隔时段聚合，预查各位置的全部课号和班号互不交叠。搜索保留原班号组合数及不带许可标志的数量。每个非支配向量存一份班号证据，优先无标志的组合。65 份证据逐份按时段复核。`audit.py` 直接从校级班表重建各位置候选，用区间比较与索引集合交集独立核对全部试算的各位置大小、组合总数及无标志子集。该独立算法未另行计算所有帕累托向量，另有小规模全枚举测试核对代价与重数。

```python
from university.catalogs.pathways.marshall_fall import records

for row in records.compare(gap=15):
    if row["trial"]:
        print(row["id"], row["outside"], row["trial"]["frontier"])
```

```sh
python -B -m unittest university.catalogs.pathways.marshall_fall.test_fall
python -B -m university.catalogs.pathways.marshall_fall.records --deep
python -B -m university.catalogs.pathways.marshall_fall.audit
python -B -m university.catalogs.pathways.marshall_fall.records --out tmp/catalogs/marshall-fall-next
python -B -m university.catalogs.pathways.marshall_fall.audit --out tmp/catalogs/marshall-audit-next.json
```

离线复算只用标准库。最后两条分别对原始冻结输入和冻结试算输出生成新文件。更换班表或培养图须重作核对，不能沿用现有校验值。
