# WFLA Course Scheduling System

**[Three scheduling decisions](showcase/decisions/)** · [Who keeps a full schedule?](showcase/rights/) · [A canceled class](showcase/README.md) · [A building closes](showcase/illinois.md) · [Class conflicts](showcase/ithaca.md) · [Compare 41 universities](showcase/schools.md) · [Source atlas](university/provenance/ATLAS.md)

When a discussion section closes, who can keep their courses? This project schedules classes, allocates shared places, and checks each student’s assignments again after a disruption.

[![Two possible repairs for a simulated economics student. Moving the discussion to Monday gives 40 class dates and a peak of 100 minutes. A Thursday discussion gives 54 dates and a peak of 50 minutes.](showcase/week.svg)](showcase/README.md)

The example uses public UC Berkeley class times and synthetic students. **Under the original limits, none of the 24 displaced students recovered.** Allowing 23 extra registrations in existing rooms gave the same 23 students two options. One schedule uses fewer days. The other cuts the busiest day in half for this course. The whole simulated cohort still falls short of 95%. Real university-wide feasibility remains unverified.

- **Try the [interactive replay](showcase/index.html)** by choosing *Download raw file* and opening the saved HTML file. It includes 3,114 cancellation scenarios and works offline.
- [Check the data sources](university/provenance/SCHOOL_INDEX.md) · [See how the threshold is tested](university/campus/PROTOCOL.md) · [Reproduce the analysis](university/showcase/README.md)
- [Run the scheduling workbench](university/web/README.md) to import de-identified requests locally, generate assignments and audit the exported timetable.
- [Download the seven-sheet campus workbook](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/university/provenance/campus-sources.xlsx) for institutional headcounts, resource coverage and missing inputs.

## Five minutes short

An instructor finishes at 17:00 in one building and starts at 17:10 in another. Suppose the walk takes 15 minutes. Which lecture would you move? In one simulated plan, two repairs protect exactly the same students. One makes 450 students finish later. The other affects 673.

[![A lecture moved on Wednesdays can change the transfer window, student end times and long staff breaks.](showcase/decisions/berkeley.png)](showcase/decisions/)

[Read the three illustrated cases on GitHub](showcase/decisions/) · [Try the controls offline](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/decisions/index.html) · [Check the calculations](university/showcase/decisions/)

The other two cases distinguish first placements from recoveries at UT Austin and test who could use a reserved place at UC Irvine. The simulations and historic counts cannot establish real campus-wide feasibility.

## Who keeps a full schedule?

Two plans each give 72 of 128 simulated students a full schedule. One major goes from 2 complete schedules to 34. **32 students gain a full schedule and 32 lose one.** With only 72 places in a shared requirement, neither plan can reach the target of 122. Keep every existing enrollment and 12 people can still gain one more course. All 12 also see a heavier day.

[![Two grids compare the same 128 simulated students. Matched squares show who gained or lost a complete schedule.](showcase/rights/comparison.png)](showcase/rights/)

[Read the illustrated case](showcase/rights/) · [Download the interactive comparison](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/rights/index.html) · [Audit the individual protections](university/coordination/CALENDAR-COMFORT-VETOES.md)

The explorer uses 41 university calendars with synthetic requests and resources. It runs offline. All 902 real university and scenario tests still lack the full inputs needed for a decision. [See the evidence standard](university/confirmation/README.md) and [why class totals cannot settle the question](university/provenance/request_supply/COUNTEREXAMPLE.md).

## What if a whole building closes?

In a simulated closure of David Kinley Hall at Illinois, 344 of 350 teaching blocks can move at their original times. For the other six, existing classes already occupy every suitable room on at least one meeting date. The study counts scheduled room time. Whether every student could still reach class is unknown.

[![The destinations of 350 teaching blocks in a simulated closure at Illinois. Six remain without a room.](showcase/illinois-flow.svg)](showcase/illinois.md)

[Read the Illinois case](showcase/illinois.md) · [Download the offline explorer](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/illinois.html) · [Check the three searches](university/champaign/CERTIFIED.md) · [Read actual university notices](university/provenance/disruptions/README.md)

## Who gets a clear schedule?

Start with the same 118,314 historical registrations from Cornell. Assign the classes to 20 hypothetical time slots. One change in how the solver counts conflicts leaves 13 fewer people with clashes. **123 people gain a clear schedule and 110 lose one.** The original enrollment archive omits unmet requests, so the experiment cannot measure university-wide registration success.

[![A flow diagram shows 759 affected people before and 746 after. The same 636 people have a clash in both schedules.](showcase/ithaca-flow.svg)](showcase/ithaca.md)

**[What if one slot has to go?](showcase/cornell/)** A later assignment fits all 22,051 historical registrants into 28 abstract slots without a time conflict. Even the best direct merger leaves 492 people double-booked. Allowing individual classes to move reduced that count to two in a separate 27-slot search. [Download the interactive study](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/cornell/index.html) to compare all 2,360 mergers across seven assignments.

[Read the Cornell case](showcase/ithaca.md) · [Download the offline comparison](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/showcase/ithaca.html) · [Download the source atlas](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/codex/top40-undergrad-scheduling/university/provenance/campus-atlas.xlsx)

In a follow-up, the search found a clash-free assignment in 28 slots for both enrollment levels and 20 slots for the undergraduate code. The two groups have different membership. [Check the 16 complete comparisons](university/ithaca/CLUSTERS.md) and the [integer lower bounds](university/ithaca/WEIGHTS.md).

## Can it build a new timetable?

With **50,000 synthetic students**, the first attempt without a prior timetable ran out of time. A second method split the placement step into 125 groups, then checked every assignment against shared resources. All 50,000 students received complete schedules with 150,000 first choices and zero hard violations. The solve took 34.29 seconds. The first checked delivery took 65.20 seconds. [See all four sizes and the original timeout](university/coordination/CONNECTED-OFFERINGS.md).

Changing 119 meeting times in the second plan reduced gaps or early starts for 7,400 students and 29 instructors without taking away a course. The busiest-day load at the 95th percentile stayed the same for both groups. [Inspect the paired results](university/coordination/PROTECTED-CLOCKS.md).

The same scale exposes a weakness. When two instructors and their rooms become unavailable, 49,850 of 50,000 retain or recover complete schedules, yet only 150 of 300 directly affected students recover. [Check the staffing limit](university/coordination/DUTIES.md) · [See what changes with timing permissions](university/windows/RESULTS.md) · [Verify a local input](university/coordination/LOCAL-REVIEW.md).

## WFLA 校园运筹与排课系统

[图文研究](showcase/README.md) · [逐校统计与证据](university/provenance/README.md) · [研究恢复记录](RESTART.md)

## 大学研究开发分支

**[打开大学排课工作台](university/web/README.md)**　Windows 双击 [start-university.bat](start-university.bat)。也可在仓库根目录执行 `python -m pip install -r requirements.txt` 和 `python -m university.web --open`。本机运行，支持匿名 Excel、联合排课、班次与个人周视图、师生负荷、事故修复及独立复核包。

本分支保留原中学系统，并增加[美国大学本科联合排课](university/campus/README.md)。可逐人分班、重新安排师资与教室、独立复核并比较[应急恢复](university/campus/INCIDENTS.md)。[统计和目录入口](university/README.md) · [评测口径](university/campus/PROTOCOL.md) · [进度明细](university/ledger_data/README.md) · [本分支下载](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/archive/refs/heads/codex/top40-undergrad-scheduling.zip)

**研究未完成。** 本科目录、人员统计和上课时段有各自口径。尚无满足封存要求的真实全体志愿、可授课工时和可用教学资源，真实全校 95% 仍无法验证。下方 v0.4.0 链接指向原中学工具。

## 原 WFLA 本地工具

[![验证](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/workflows/verify.yml/badge.svg)](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/workflows/verify.yml)

**v0.4.0 · 临时调课**　已经通知师生的课表遇到教室停用、教师缺席，哪些课必须改？在本机比较只改受影响课次和允许联动两种方案，检查连堂、人员、容量和冻结安排，复核通过后另存副本。支持 WFLA 走班表和其他学校的四张 CSV。另有六科排课、午餐走廊、社团、考试、志愿岗位及场地预约工具。

[下载完整程序](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/archive/refs/heads/main.zip) · [264 人离线课表](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/main/wfla/static/timetable-demo.html) · [单文件观察簿](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/main/WFLA_Corridor_Log.html) · [五页可打印表单](docs/WFLA-pilot-forms.pdf) · [试用指南](docs/operations.md)

## 先看一次临时调课

**无需安装**　下载后双击 [924 组对照实验离线页](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/main/wfla/static/repair-evidence.html)，拖动改动上限、切换停用类型、逐例查看变动。也可以在解压目录打开 `wfla/static/repair-evidence.html`。

**一键演练**　Windows 解压后双击 `try-repair.bat`，使用独立的 264 人合成演示库。选择 `MAT-11-HL__1::1` 并点击「教师缺席」。若其他课程都不能动，数学课无处可排。允许联动后，数学和语文在同一教室互换周一第五、六节。这个例子假设两节都还没开始。临时通知请先设置最早可调整节次。

**其他学校**　打开「从四张 CSV 调课」，可下载日历、教室、课次和可用时间模板。也可以执行 `python -m repair`。见[通用输入与命令行](repair/README.md)与[教务试用说明](docs/repair-operations.md)。

![在合成演示中模拟教师缺席，对比单课调整与两个课次互换](docs/images/repair.png)

## 同日修复实验

| 课表来源 | 模拟停用 | 只改受影响课次 | 允许联动 | 新增可行 | 同日无解 |
|---|---:|---:|---:|---:|---:|
| [264 人合成中学](benchmarks/school-pairs.json) | 780 | 382 | 643 | 261 | 137 |
| [Udine 六份大学基准](benchmarks/udine/README.md) | 144 | 92 | 138 | 46 | 6 |

这是事先得知停用、当天仍可整体调整的计算实验。教师和学生分班不变，没有取消课程或自动代课。中学新增的 261 个方案中，196 个只要改两节课。公开大学基准中 138 份联动方案有 135 份使原赛制罚分上升，7 份尚未证明最优。所有停用均为模拟，现场采纳率和节省时间未知。

**通知时间会改变结论。** 同一批中学案例改成开课时才接报，联动可行数降至 547，少掉的 96 例全部是教师缺席。此时只改受影响课次可解决 378 例。复测不计真实的消息传递和步行时间。

[研究设计与证据](docs/repair-research.md) · [通知时间复测](benchmarks/notice.md) · [跨日对调](benchmarks/second-day.md) · [公开基准软约束分析](benchmarks/udine/stability.md) · [独立穷举核对](benchmarks/oracle-results.json)

## 排课与校园试点

下载后双击 `wfla/static/timetable-demo.html`，可切换学生、教师、教室和教学班，打印当前周表。这是一次固定的合成快照，重新求解可能产生不同的可行安排。

![工作台中的七分钟铃声对齐示例和试点工具](docs/images/workbench.png)

### 三项合成复算

| 合成复算 | 可检查的结果 | 解释 |
| --- | --- | --- |
| [第四节走廊](docs/corridor.md) | 42 个小格，严重对堵 100 秒，物品占用 200 秒，同格重叠 80 秒 | 区分无需求和双侧受阻。重叠不能说明因果 |
| [交接顺序](scenario/README.md) | 只看准时选 Q → P → R，同时考虑晚 30 秒选 P → R → Q | 最坏分从原顺序的 8 降为 5。分值不代表改善秒数 |
| [264 人预分班](docs/fast-feasible.md) | 两个年级共 84 个教学班，390 个学科课次，72 个公共课次，独立审计 0 项冲突 | 已取得可行解，不能据此承诺任意全校输入的速度或最优性 |

![离线观察簿合成示例](docs/images/log.png)

**只用观察簿**时，保存 HTML 后双击即可离线使用。点击「合成示例」练习，切回「现场记录」可打印空白表。数据不自动保存，请在关闭页面前导出 CSV。使用真实输入前需要校方授权，不向公开仓库提交实际名单、观察记录或路线图。

## 下载与启动

下载完整程序并解压，Windows 双击 `start.bat`。需先安装 Python 3.11—3.13 并加入 PATH。首次启动下载依赖，依赖齐全后可离线运行。[工作台](http://127.0.0.1:5000/lab) 和 [排课系统](http://127.0.0.1:5000/) 共用本机服务。Flask 配合 Waitress 仅监听本机，排课数据库保存在 `instance/`，不包含在程序下载包中。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -X utf8 run.py --open
```

macOS/Linux 使用 `.venv/bin/python`。端口占用时可用 `--port 5001`。加上 `--demo` 使用独立的演示数据库，适合在正式录入前试用。

## 复算与模型

从仓库根目录在安装好依赖的 Python 环境中运行。复算目录须为新目录。最后一项 400 人社团报名为独立合成压力测试，不代表真实学校规模。

```sh
python scenario/replay.py
python -m wfla.room_swap --demo
python -m wfla.fast_feasible --seconds 60 --out local/stress-264
python -m wfla audit local/stress-264/input.json local/stress-264/result.json
python -m wfla.rehearsal local/stress-264
python -m wfla.showcase local/stress-264/result.json local/timetable-demo.html
python -m allocations clubs --scale -o local/clubs-400.json
```

压力测试目录内有输入、课表 JSON、CSV、四视图 Excel 与审计摘要。演练命令只接受原版 264 人合成输入，在 `pilot/` 另建虚拟分区和午餐点，保留未核实路线。每周一至周五各按课次代号取最多六对，逐一与同一份原课表比较。查看 `checks.csv`、`line.csv`、`comparison.csv` 和 `swaps.json`。这些随机分区不表示实际楼层布局。

| 模块 | 操作说明 |
| --- | --- |
| 第四节去向、路径不确定性和房间副本审计 | [课表适配器](bridge/README.md) |
| 交接时窗、分值、完整配对、中止披露 | [交接与复盘](scenario/README.md) |
| 社团志愿、共同考生、志愿者休息、整场和分区 | [资源分配实验](allocations/README.md) |

## 老师怎么用

1. 从工作台进入 **排课系统**，点 **新建学期**，在“规则”确认年级节次、学科课时和自修要求。
2. **录入选课**：下载“一行一名学生”或“一行一个组合”的 Excel 模板后上传，也可在网页选择六门课并填写行政班、人数。组合模式生成匿名学号；补齐姓名/学号后才能对应真实个人。
3. **配置资源**：按学科、HL/SL、任教年级填写教师人数，或提供姓名。跨层级、跨年级同一老师只算一个资源，跨科资格在高级数据表增加，不能重复登记成两人。
4. **公共课分工**：TOK、Career Navigation 按两个行政班一位老师建立分工，两个班分别上课。六个行政班默认需要三位不同老师。
5. **教室**：确认实际容量，补上真实实验室及备用C楼教室房号；默认配置不虚构实验室。
6. **检查并生成**：校验失败会给出定位；成功方案经过独立检查，可切换学生、教师、教室、教学班课表，并导出 Excel/CSV、打印或手动移动学科课次。

首轮配置完成后，可在当前学期继续导入选课。导入会追加学生，重复学号拒绝整次导入；完整模板恢复则另建输入版本。所有编辑保存新版本，不覆盖旧课表。历史版本在“数据 → 备份与版本”。

只有“Physics HL 共多少人”这样的各科边际人数无法恢复学生的六科组合。本系统需要组合人数或逐人选课，不能据边际人数编造学生组合。只有教师人数时会建立明确标注的教师名额；老师有不同禁排或资格时应补充具体身份。

## 当前学校规则

以下为需求方提供的校内规则，不是声称所有 IB 学校均如此。更正后的默认模式为 **每生六门选课、具体课次灵活并行**。旧的严格六区块模式保留兼容，不与新模式混用。

| 项目 | 11年级 | 12年级 |
|---|---|---|
| 周一至周四 | 每天9节，上午4/下午5 | 每天8节，上午4/下午4 |
| 周五 | 8节，上午4/下午4 | 7节，上午4/下午3 |
| 周总节数 | 44 | 39 |
| English B HL/SL | 各5节 | 各6节 |
| Chinese A、MAA、Physics、Chemistry、Biology、Economics、History HL/SL | 各5节 | 各5节 |
| TOK | 4节 | 3节 |
| 体育、会考地理、会考历史、会考政治、Career Navigation | 各1节 | 不安排 |
| 每生自修 | 5节 | 4节 |
| 待安排 | 0 | 暂留1节，仍需确认用途 |

网页只显示星期和节次，不标钟点；第4节后不可连堂。不同年级同一编号节次暂按同步处理。12年级典型选课合计31节，另加TOK3、自修4，为38节，剩余1节不自动冒充自修。其他选课路径必须配置其实际课时，并通过逐人周总量校验。

G11/G12 默认3 HL＋3 SL，4 HL＋2 SL须按学期记录有效批准。G10 仍用 NONE、不允许 English A；G10 新的每日节数和自修课时尚未提供，可在高级数据表配置，不能推断与11年级完全一致。新学期课程初值只含本轮明确课时的学科，English A、小语种、艺术等可在课程表添加。

## 教室与自修

- A3—5楼24间教室优先；A2楼8间为较低优先级。每层只建立01、03、04、06、07、08、09、10，02/05办公室禁止加入。A1楼房号尚未提供，不自行猜测。
- 普通教室暂按22座初始化；C201/C202按44座，C301/C302按22座。容量是“每行政班约22人”的换算初值，使用前应核实实际座位。
- G11/G12 自修仅用C301/C302，两个年级统一占用座位，不能各自重复计算容量。G10自修应配置C201/C202。
- 体育使用操场，默认同时容纳一个约22人的行政班；若可分区并行，应按实际场地另行登记。
- C楼普通备用教室的房号和实验室均需补充，不把自修室自动当普通课堂。普通教室不能自动当实验室。
- 理科默认2节实验（含1次双节）只是可修改的初值，包含在总5节内。实验室的真实房号、类型、容量尚待提供。

## 求解与结果含义

`flex_solver.py` 用统一 CP-SAT 联合安排分班、教师、教室、学科课次、公共课和自修。硬约束包括逐人不重叠、年级关闭节次、师资资格/禁排/周负荷、教室类型/容量、规定课时、连续实验课及自修座位。

自修占用实际教室座位，未安排的空堂只显示“待安排”。公共课可与其他班学科课并行，共享师生和房间统一检查。常规模型逐人安排自修。符合条件的预分班快速求解先按相同课次组合汇总座位需求，再还原到个人，允许分流到不同房间。两条路径都必须通过逐人审计。

常规优化按有界权重依次考虑较少教学班、较低教室使用代价、学科课在各天的集中超额。`FEASIBLE` 表示通过审计的可行方案。`OPTIMAL` 只表示当前候选班数和这三个目标下已证明最优。其他教学偏好、完整六项软评分仍未实现。网页新学期和 12 人演示默认在 60 秒预算内继续优化。264 人压力样例启用 `quick_feasible`，取得审计通过的首解即可返回。

`max_sections=0` 暂用容量下限＋1个候选班的有限范围，校方可调大。`INFEASIBLE` 仅针对该范围；`UNKNOWN` 是未得出结论，不能写成无解。当前中文诊断是资源核查方向，尚非经重算证明的最小松弛方案。

## 演示与测试

排课页展开「体验演示 / 历史记录」可载入新规则的 12 人或 264 人样例。名单、教师、实验室完全虚构，含预设分班，具体课次、教师和房间由求解器计算。[历史验收记录](docs/验收记录.md)中的 v0.2.0 压力测试保留原结果，新增快速路径见[本版验证记录](docs/fast-feasible.md)。安装 Node.js 22 或更新版本后可运行观察簿及跨语言测试。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -X utf8 -m pytest -q --basetemp=instance/pytest-run
node --test tests/corridor.test.mjs
```

`--basetemp` 只指向专用测试目录，pytest 会清理它。请勿指向存放学校数据的目录。测试范围为 `tests`、`bridge` 和 `scenario`。

## 独立命令行

网页“数据 → 备份与版本”导出的完整输入可直接交给CLI：

```powershell
.\.venv\Scripts\python.exe -X utf8 -m wfla validate input.xlsx
.\.venv\Scripts\python.exe -X utf8 -m wfla solve input.xlsx result.json --seconds 120
.\.venv\Scripts\python.exe -X utf8 -m wfla audit input.xlsx result.json
.\.venv\Scripts\python.exe -X utf8 -m wfla export input.xlsx result.json schedule.xlsx
```

`python -m wfla demo demo.xlsx --per-grade 12`仍生成旧六区块演示，供兼容回归；新规则演示可从网页载入再导出完整输入。模板、JSON、结果均使用共用数据契约。

## 模块与边界

`schema`/`storage`：表契约与SQLite版本快照；`validation`/`school_validation`：规则与周总量；`intake`/`io`：简化录入、模板与导出；`solver`：旧六区块兼容；`flex_solver`：新模式；`audit`：独立重算；`web`/`templates`：中文页面。

临时修复支持冻结课次，原始全校生成器的锁课能力仍受排课模式限制。完整最小松弛诊断、六项完整软评分、A/B 双周、自动 TOK 跨行政班重组、真实校内数据验收和任意输入的分钟级保证仍未实现。当前 TOK 按行政班分别上课。

[原设计文档](docs/设计文档.md)保留作为历史方案；[v0.2规则变更](docs/v0.2规则变更.md)优先于其中“严格六区块”的旧默认要求。

默认仅监听127.0.0.1，无多人权限系统。请勿向公开仓库提交真实名单、禁排表或数据库。仓库使用[MIT License](LICENSE)。
