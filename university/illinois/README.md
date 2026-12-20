# Illinois Urbana-Champaign 本科联选仿真

**2026 秋，public_simulation。** 研究问题是，在相同的模拟需求、席位、师资条件下，允许三节讲课在原教室改时，能否比固定公开时段满足更多人的整组请求。这里的“完整”仅覆盖所选课程。学校真实选课成功率、全课表可行性、教师可用性和班次余位均未知。所有输出的正式通过字段 `pass_95` 必须为空。

[逐项目及课号对照](COVERAGE.md)列出 17 个专业的样表链接、每项纳入学分、未纳入学分、席位假设和事前上界。[研究登记](preregistration.json)给定两个模式、基础组和五组单因素敏感性分析。[输入登记](registry.json)固定各自的哈希、分母、种子和预算。这里没有正式求解结果。

## 本地复验

在项目根目录用已安装项目依赖的 Python 执行。输入构造全程离线。下面前三条只校验或生成数据。每次输出都使用新目录。

~~~sh
python -m university.illinois inspect base
python -m university.illinois generate base --out tmp/il-input
python -m university.campus validate tmp/il-input/instance.json
python -m pytest university/illinois -q
~~~

~~~python
from university.illinois import build, SCENARIOS
from university.illinois.registration import checked
from university.campus.schema import validate

data = build("base")
assert validate(data)
assert data == checked("base")  # 另核预登记摘要
~~~

`generate` 保存 `instance.json`、`manifest.json` 和 `coverage.json`。后者与输入内的 `evidence` 相同，含每个样表行的课号取舍、逐班号排除原因、混合课表总数、来源和各组件的席位上界。`demo` 是 3 个合成人的开发例。测试只对开发例执行求解。正式比较须先固定版本，以下各命令单独串行运行，并为每种情景更换名称和输出目录。

~~~sh
python -m university.illinois run base --mode published --out tmp/il-base-fixed
python -m university.illinois run base --mode coverage --out tmp/il-base-flex
python -m university.illinois replay tmp/il-base-fixed
python -m university.illinois replay tmp/il-base-flex
~~~

`run` 先复核登记再调用[联合排课引擎](../campus/README.md)，校验输出后返回摘要。`replay` 复验输入、分母、资源配置、见证及审计结果，不重新搜索。无候选或硬约束错误时返回非零状态，保留失败记录。求解预算每个正式单元 120 秒、1,152 MiB、一个工作线程，种子 260902。保留 `run.json` 的求解状态、各阶段的界和资源记录。结果比较条件见研究登记。既有输入或上游快照变化应单独审阅并另建版本，禁止以结果为依据替换当前登记。

## 证据链与筛选

1. [Siebel School](https://siebelschool.illinois.edu/about/facts-and-rankings) 的本科 Fall 2026 CS + X 表包含 CS 主专业、组合与交叉项目。使用已核[分项及总计](../census/margins.json)。17 项合计 2,528，未说明跨项目去重或按年级分布。同期 X + DS 可见 1,253、表列 1,287，相差 34，完全不参与分配。校级参照来自 [DAIR](https://dair.illinois.edu/access-data/student-enrollment/) 的 [Enrollment Snapshot](https://tableau.admin.uillinois.edu/views/SnapshotTotalEnrollment_17830328858640/EnrollmentSnapshot.pdf)，学期 Fall 2026，其余筛选 All，Student Level 下 Undergraduate 39,393。动态 PDF 下载字节可能变化，`rules.json` 保留当次文件摘要和定位。校级人数仅说明范围，绝不当作本研究分母。
2. [本科项目清单](../catalogs/programs/illinois.edu.jsonl)按官方网址与 17 项一对一匹配。[programs.json](programs.json)保存 2026–27 本科目录 Sample Sequence 第三个学期每行课号及样例学分。CS 主专业逐格比对[既有课程表抽取](../catalogs/plans/illinois.edu-01.jsonl)。其他项目通过 Exa 读取对应官方页面后逐项核对。缺失年级标题时只记顺序第 3 学期。把所有组视为二年级秋季以及把本版样表应用到这一届均属情景假设，未确认入学届别、转学、提前修课或实际培养方案。
3. [课程与教室快照](../policies/PUBLIC.md)为本研混合目录。仅纳入本科样表指向的十门课，按目录学分、[教务明细及路径规则](rules.json)和本学期班次核验。课程层学分没有本科标记时依靠本科样表及班别限制核对，未用数字课号推断层次。STAT 400 明列本科及研究生四学分，这里只模拟本科路径，别名 MATH 463 不另开席位。CHEM 232 仅用明列四学分的现场讲课加 AQ 讨论，联选计一次学分。入选路径的班次仍可能与未模拟人群共用。
4. 全部保留班次均为单时段行、固定钟点、完整学期、日期与校历吻合、精确匹配教室。其他多时段班次整组剔除。按 `(课号, CRN)` 归组，先筛单行、班别范围，再查日期时间、附加联选审批、房间和学分。排除记录仅给首个命中原因。状态码 A 原样保留，不能证明仍可注册。`rules.json` 的 SHA-256 指当日教务明细 XML，留作核对线索，重建使用本地已整理的规则和带分片摘要的时地快照。未保存授课人名。
5. [校历](https://registrar.illinois.edu/fall-2026-academic-calendar/)给出 8 月 24 日至 12 月 9 日的上课范围，去除 9 月 7 日及 11 月 21–29 日。[通用教室表](https://www.registrar.illinois.edu/faculty-staff/course-catalog-and-scheduling/classroom-capacities/)未标适用学期，数值只作房间标称上限。所有源在 2026-12-20 核对。学期外、考试、办公时间、非公开预约、设备及无障碍需求未建模。

## 课程请求如何产生

只取已核十门中与样表该行学分一致的选项。同一行多项时选一，默认偏好第一项。每条模拟记录有 2–4 个必需请求，合计 5–13 学分。没有具体课号、尚未编译的课号和学分不一致的候选都明确分开。比如 MATH 225 秋季为 2 学分，标准表把选择行写成 3 学分的项目不取该课。CS + Economics 的样表在 CS 233 与 CS 340 间给出选项，后者的[当学期条件](https://courses.illinois.edu/cisapp/explorer/schedule/2026/fall/CS/340.xml?mode=detail)要求已修 CS 225 且为 3 学分，本例只取 CS 233。样表额外选修和其他专业课没有作为空闲时间的事实证据。忽略这些课程会改变冲突和压力，结论只适用于本面板。

- CS 225 选讲课 AL1 和一节 LBD。AL2 虽与 AL1 同时同室，面向其他群体，剔除。CS 233 同理只取 AL1。CS 222 和 CS 233 的“已修或同修 CS 225”均选同修路径，未获 CS 225 时这些课也无法单独成立。
- MATH 241 同一首字母的讲课与讨论配对，排除荣誉、Merit、LLC 等路径。STAT 400 保留 U 组完整配对。CS 173 只取 BL1 与 BD，组件代码为 LBD。ECON 202 讲课与实验联选。
- CS + Chemistry 采用先前已修 CHEM 204 分支，因此可在 CHEM 232 或 236 中二选一，不能双计。先修只编码所选分支。其余资格、豁免、成绩、冲突学分及限制动态变化没有个人档案可核实，均以本例假定条件为限。

## 事前假设与敏感性分析

基础组人数取项目登记总数的 1/4 四舍五入，各专业用最大余数法分配，同余数按标签排序。把每个分得的项目登记视作一名独立合成人。每个专业内所有人同一请求模板。`light` 与 `surge` 仅改比例至 1/6、1/3。这些选择用于探查需求压力，无法从登记数据识别真实分布。

每班给本组分配的模拟席位取房间标称座位的 3/4 向下取整。`tight` 与 `ceiling` 仅改比例至 1/2、1。没有实测注册上限、余量、占座、配额或其他群体需求数据。跨楼距离统一按 10 分钟，`travel15` 改为 15 分钟，同楼零分钟。合成教学岗位各只负责一个班，按候选时段假定可用，上限每学期 4,000 分钟，强度统一为 1。不能由这些岗位推断师资人数与超负荷情况。

所有模式要求保留全部入选班。`published` 锁定公开时地，仍为合成学生求联合分班。`coverage` 仅为 MATH 241 的 47044、47058 和 STAT 400 的 49234 各增一个备选。对原 MWF 11:00–11:50 的上述两门讲课，从[校方时段政策](https://cam.illinois.edu/policies/asa-06/)示例 10、9、8 时中依次找同室、同星期、同授课日期与时长的第一项。不分学段地排除与全公开索引同室冲突或时段未知的情形。结果依次为 09:00、08:00、09:00 开始。公开索引未发现占用只能用于筛选，新的时间及师资、教室权限均属假设。

例如基础组 548 人需要 CS 222，符合路径的 SL1 注册处标称教室容量 483，假设给本组 362 席，至少 186 人无法完整满足本组请求。因此即使放宽时间冲突，完整满足人数也至多 446。该上界来自模拟分母与筛选口径，不能据此认定校方有缺口。
