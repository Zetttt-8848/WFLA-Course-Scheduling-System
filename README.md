# WFLA 校园运筹与排课系统

[![验证](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/workflows/verify.yml/badge.svg)](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/actions/workflows/verify.yml)

**v0.3.0** · 用现有课表核对第四节去向，按铃声对齐走廊记录，在离线副本中比较送餐顺序和教室互换。另有六科排课、社团、考试、志愿岗位和运动场预约工具。全套示例均为合成数据，尚未完成现场试点。

[下载完整程序](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/archive/refs/heads/main.zip) · [264 人离线课表](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/main/wfla/static/timetable-demo.html) · [单文件观察簿](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/raw/refs/heads/main/WFLA_Corridor_Log.html) · [五页可打印表单](docs/WFLA-pilot-forms.pdf) · [试用指南](docs/operations.md)

无需安装即可查看一份已生成的可行课表。下载后双击 `wfla/static/timetable-demo.html`，可切换学生、教师、教室和教学班，打印当前周表。这是一次固定的合成快照，重新求解可能产生不同的可行安排。

![工作台中的七分钟铃声对齐示例和试点工具](docs/images/workbench.png)

## 先看三个结果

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

尚未交付：完整最小松弛诊断、锁课重排、六项完整软评分、A/B双周、自动TOK跨行政班重组、学校真实数据验收、全规模任意输入分钟级保证。当前TOK按用户确认的行政班分别上课。

[原设计文档](docs/设计文档.md)保留作为历史方案；[v0.2规则变更](docs/v0.2规则变更.md)优先于其中“严格六区块”的旧默认要求。

默认仅监听127.0.0.1，无多人权限系统。请勿向公开仓库提交真实名单、禁排表或数据库。仓库使用[MIT License](LICENSE)。
