# UCLA 数学系学季时刻与同栏组合比较

[计算机工程](https://www.seasoasa.ucla.edu/curric-24-25/85-compeng-cur-24.html)和[电气工程](https://www.seasoasa.ucla.edu/curric-24-25/88-elec-cur-24.html)两张样表在第一年首季都列了 COM SCI 31 和 MATH 31A。将该首季对应到 2026 秋，中午的计算机课或下午的计算机课，哪种能减少空档？

按 [CS 31 大纲](https://web.cs.ucla.edu/classes/fall26/cs31/syllabus.html)的讲课与讨论班编号前缀配对，试配 8 组。它们与[数学系](https://www.math.ucla.edu/ugrad/tentschedule-lower)的 4 个 MATH 31A 班号形成 32 种组合。可见时段有 7 种重叠，其余 25 种产生两种互有取舍的分钟向量。保留相同向量下的不同班号。

|例子|最长单日跨度|周内空档合计|09:00 前或 17:00 后上课分钟|并列组合|
|---|---:|---:|---:|---:|
|CS 1 和 1C，数学 2|230|210|0|6|
|CS 2 和 2C，数学 3|230|90|100|1|

若只考虑这些时刻，将可接受窗口延长至傍晚可以减少 120 分钟可见空档。09:00–17:00 是可替换的研究参数。计算机的上午下午按[既有来源](../../../policies/QUARTER.md)做日间解释。讲课和讨论的联动未获注册处验证。数学系表没有组件标记，数学讨论班、两份样表中的 ENGCOMP 3、其他开放位置、座位、教室与转场都未纳入。两门课可见时钟合计每周 480 分钟。[课页](../westwood_load/)列出 600 分钟教学活动，仅 CS 明列 360 分钟课外学习。目录量和钟点量分别保留，不把差值当作缺课、空闲或作业时间。

## 2026–27 三张表

2026-12-26 查阅数学系[低年级](https://www.math.ucla.edu/ugrad/tentschedule-lower)、[高年级](https://www.math.ucla.edu/ugrad/tentschedule-upper)、[Program in Computing](https://www.math.ucla.edu/ugrad/tentschedule-pic)三个页面的全部表格。标题分组分别有 23、65、8 个课号。保留来源页面的年级归组，M32T 也按原页面位置。项目缩写 PIC 按[项目页](https://www.pic.ucla.edu/schedule.html)、[校方科目代码](https://registrar.ucla.edu/faculty-staff/courses-and-programs/department-and-subject-area-codes)及[官方指引中的 10A 示例](https://casb.ucla.edu/wp-content/uploads/sites/12/2024/07/2024-CASB-Orientation-Packet-Freshmen_7_15_24-2.pdf#page=8)规范为 COMPTNG，仅用于研究连接。来源人员字段在读入时丢弃。

|学季|源行|取消|时间不定|有钟点|班号键|按班折叠后的时段|
|---|---:|---:|---:|---:|---:|---:|
|2026 秋|104|1|16|87|81|82|
|2027 冬|99|8|5|86|82|83|
|2027 春|93|0|0|93|92|92|
|共计|296|9|21|266|255|257|

班号键为学季、课号、班号。校方的 Cancelled 行没有班号，不排除同课其他行。VAR 的零点占位表示待定，未作全天或零分钟处理。9 行同键同时间折叠，原行号全部保留。MATH 31AL 秋冬各有一个键同时出现两种不同时段。本层假定同一个键下所有不同时间均需参加。未判断多人授课、同教室合班、缺失班别或正式选课资格。人数、容量、地点、逐班日期和正式登记 ID 均未知。

## 样表连接与复算

仅取[课程负荷层](../westwood_load/)同一栏的可比课号，与本批有钟点班别按对应季节连接，秋另加已核对的 [CS 31](../../../policies/QUARTER.md)。7 条路径、5 个专业 ID 的 13 栏各有两门命中。同季相同课号集合只算一次，得到 8 个案例。样表相对年级不解释为学生入学年。夏季无本批时刻。没有假设学生人数或把各个样表拼为一份排课输入。

穷举 88 个班别组合，13 个可见冲突，75 个无可见冲突，其中 19 个在各案例内不受其他方案支配。[comparisons.jsonl](data/comparisons.jsonl) 包含各案例边界与全部并列前沿见证。分钟区间左闭右开。以每周一至周五为单位，每天从第一段开始到最后一段结束的时长为跨度，跨度减上课时间为空档。分别最小化最大日跨度、全周空档总和、窗口以外的上课时间。三项均不更差且一项严格更好才算支配。测试另以逐分钟集合核对全部 88 个组合。未知组件后续可能改变所有结果。

```python
from university.catalogs.pathways.westwood_clock import records, trial

case = next(c for c in records.scenarios() if "COM SCI 31" in c["codes"])
print(case["columns"], case["catalog_weekly"])
print(trial.solve(case["layers"], edges=[9*60, 18*60]))
for row in trial.evaluate_all(case["layers"]):
    print(row["sections"], row["daily_contact"], row["daily_gap"], row["pareto"])
```

`records.rows()` 返回所有来源行，`meetings()` 返回有钟点的原行，`section_options()` 按班号键折叠。三者不重复计入已有 CS 31。定位为 [来源页键、课号组、组内表、表内行]，数字从 1 起。[tables.jsonl](data/tables.jsonl) 保留访问时刻与原始响应 SHA-256。前缀对应证据按公开索引人工核对，无原始摘要。课表可能变更，新抓取需另审。下列前两项只需标准库，网络采集另需 lxml。

```sh
python -B -m university.catalogs.pathways.westwood_clock.records
python -B -m unittest university.catalogs.pathways.westwood_clock.test_clock
python -B -m university.catalogs.pathways.westwood_clock.source --fetch --out tmp/catalogs/clock-new
python -B -m university.catalogs.pathways.westwood_clock.records --from-directory tmp/catalogs/clock-new --publish
```
