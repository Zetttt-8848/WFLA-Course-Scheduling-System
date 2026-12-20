# 联合排课与逐人复核

在仓库根目录安装依赖。每次试验使用新输出目录，保存匿名原始输入、冻结清单、可行候选、求解日志和完整校验记录。含非公开内容的文件只留在本地受保护目录，勿提交。

联合求解可在工作台选择「按班号合并时段选项」，或使用 `python -m university.campus demo joint --mode physical --out output/campus/physical`。若一个班的多个安排只有教师、房间、容量或时段不同，学生只需一条对应班号的选择。只要有人选用这个班，模型就要求全班共用一项符合每个人资格和可用时间的安排。若同一人选两个班，模型排除二者每一对日期冲突或转场不足的安排。不同学生之间无需额外的时间互斥。教师、房间和所有名额仍在全局计数。

该表示与 coverage 的可行集相同，仍须枚举不同班号的组合。六门课每门 30 种排法、六个不同时段、每时段五种选项的反例中，全部必选的等价请求组只需一条分班组合。测试覆盖无障碍、保留名额、时段、锁定、扩容、应急与原方案保护。舒适度模式需要完整班次时刻来计费，使用原联合表示。

~~~sh
python -m pip install -r requirements.txt
python -m university.campus demo capacity --out output/campus/one-hall
python -m university.campus demo joint --mode balanced --out output/campus/joint
python -m university.campus replay output/campus/joint
python -m university.campus audit output/campus/joint/instance.json output/campus/joint/timetable.json --manifest output/campus/joint/manifest.json
python -m university.campus.proofs
python -m university.campus.proofs --new output/research/repeat.json
~~~

`python -m university.campus validate path/to/instance.json` 检查结构，`solve path/to/instance.json --out output/campus/private` 求解。`demo` 还提供 linked、comfort、minority。以上生成的示例均为虚构的教学系统。所有演示与开发结果的正式 pass_95 留空，上传文件自称已经校验也不产生真实验收资格。真实场景需要签署范围、校方授权、独立封存、资源完整性与校外复核证据。

## 可复核的容量证据

同一堂课的多个目录名使用 aliases，归入同一个物理班。不同班次或不同课号另有共同人数上限时，使用 seat_pools。每个池给出 id、sections、capacity、source，可选 outside 表示尚未计入任何成员班 occupied 的其他占用。校验器逐项计算成员班选课人次、班内既有占用与池内额外占用之和。一个学生选两个组件会分别消耗一次，故池中只列实际扣减名额的组件。满池不代表教室、个体或其他池一定合格。原有座位预留仍在单班内生效。

班次可设 requires_tags、excludes_tags 和 allowed_courses，分别表示必须具备的全部资格、任一命中就拒绝的标签和允许登记的目录课号。入学届别由学校确认，不能用年级推断。课程的 prerequisite_groups 与 corequisite_groups 是多个必须同时成立的条件，每组列 courses 和需要的不同物理课程数 count，省略时取 1。前者只查已修，后者只查本次分班。原有 prerequisites 和 corequisites 继续作为必需条件。课程别名不得在同组里重复抵数。

[原始证书](../evidence/bounds/joint-v1-preflight.json)保存求解前代码指纹、基准提交、配置、运行环境、每个物理班次选项和每人的分配。preflight 记录来自提交前的源码，dirty 为真。复核时由固定生成器重建需求，检查逐人结果哈希与计数，上界另算。测试独立枚举两名学生的 64 种导出表，合法的 16 种里最多两人同时成功。四人版本用相同资源分别运行直接联合、先安排供给再分人和均衡方案。

| 合成案例 | 同时完整获配 | 硬违规 | 解读 |
|---|---:|---:|---|
| 一门课 90 席 | 90/100 | 0 | 一人至少占用一席，物理上界为 90 |
| 单独增加 4 席 | 94/100 | 0 | 仍低于目标 |
| 单独增加 5 席 | 95/100 | 0 | 本例仅增加席位的最小增量为 5 |
| 共享教师和教室 | 4/4 | 0 | B1 换到后一时段并使用另一教室和教师 |
| A、X 合班和必选实验 | 30/34 | 0 | 两个课号共用一间 30 人课堂 |
| 上例无人有预留资格 | 25/34 | 0 | 5 个保留席未被挪用 |

一般上界只用原始请求里无法绕开的课程，按每个必需组件统计，每个物理班次只算最大的授权容量并扣除占用。放松时间、资格、设备、预留和其他竞争得到乐观上界。不可据此认定其余学生一定可排或一般资源增量最小。

## 模型与复核

- 每个物理班次可以关闭或选择至多一个许可组合。组合给出日期模式、教师团队、房间和实际容量。必开班、教师服务上下限、冻结安排、有效课时和全校同一套人房冲突约束共同生效。所有联选组件必须完整获配才可记一门课。跨列课号映射到一份物理容量。多种预留资格共享同一人次，独立校验用增广路验证分配存在性。
- 按完整需求、年级与专业、资格、偏好、保留状态、既有安排和受损状态对等价学生合并。每种合法选课包及其候选教学组合有整数人数，所有流出量相加等于组人数。解码时每人只取一个包。`expand=True` 可关掉合并，逐人对照。缺资料者仍保留空分配。请求组的 mandatory 标志只影响必修统计和优先级。预先要求的选修数量也必须满足才算完整。
- 硬约束永久生效。最先最大化完整人数，依次保护毕业生、必修单元与受损人群。修复时再减少班级变动及换班人数。均衡模式另保护最差组，优先首选，控制师生个人峰值、负荷及空档，最后减少多余开班和过大容量。分层求解只有在上一层证明最优后才锁定该层，超时保留限时内最后一张完整候选表。
- coverage 联合安排开班与分配。balanced 另含群体和负荷。published 固定原选项再配班。decomposed 先最大化名义供给再固定分配，属于受限对照。后两者无解不能推论整个模型无解。候选枚举的路线预算与时间预算超出时返回 UNKNOWN 或保留既有候选。时间以求解开始至整张候选表解码为准，复核用时另计。操作系统进程内存高水位含 Python 导入和同进程历史运行，超预算拒绝计分。
- 审核程序独立展开实际日期和原始可用性，复核时间、交通、设备、负荷、合同、课程组合、预留与每人结果。任何硬错误都阻止通过。周内时段例外按照学校教学日标签处理，个人可用性看实际星期。不同建筑间必须提供有向的转场下界，相同建筑默认 0。缺失视为无法认证，跨校区建筑须有不同标识。

模型求的是给定授权组合内的最优方案。授权组合不完整时，没有关于校方全部潜在时段或实际学生的结论。详见[评测规则](PROTOCOL.md)。

带有原课表的模型可另选 `match_before=True`。保留锁定个体、不同资格、不同请求和保护状态之间的区分。对其余等价成员，旧课包 h 有 a 个成员，新分配有 b 个同课包名额。最多保留 min(a,b) 人，且按课包一一匹配可同时取得所有这些上界。实现把原有人数减去各包最大匹配数作为换班代价，实际解码先兑现同包名额再分余量。新增请求不计为原有换班。班次本身改时另计。实验用三名原有成员、一名新增成员与三类课包，穷举 2,187 个输入并逐个对照全部 24 个置换。另用八人两班测试固定个体、组容量变化和两种求解模式。

## 舒适度与个人得失

在根目录执行 `python -m university.campus.comparison --export output/campus/pairs`。按证书重放 15 次合成对照并写入每日明细和共同获配者的成对差值。另用 `--new output/campus/replicate.json` 从头求解。每个案例的输入与资源固定，依次比较原表、覆盖优先和三组预先指定权重。公布的 [运行表](../evidence/load/concentration-v1.json) 中保留未提交源码的内容指纹和基准版本。

每日课堂负荷为实际分钟乘以 1 至 10 的强度之和。当前合成例用 5，未测量学生疲劳。作业、备课、批改及异步总量分开记录，缺资料记为空。只有 dated_work 给出日期与来源才作每日分配。共同授课的所有教师都占用全课时。已排课日中，备课时间只在教师明确可用的窗口内计算，扣除授课、通勤和额外不可用时间。用餐窗口指中午教学安排之间的可用时间。连续课按转场后间隔不超过 15 分钟相连，累计实际教学分钟。

采用最近秩 P90、P95 和常规中位数。既列全部学生与所有教师，也列两表同时完整获配的学生和同时有授课的教师。减少任一学生完整获配或必修数均阻止宣布双方改善。到校天数、备课种类和教学量不假设越低越好。对照分项会列出增加人数、减少人数和每人差异。

| 合成场景 | 原表 P95 学生／教师 | 覆盖优先 | 均衡三种权重 |
|---|---|---|---|
| 同一学生组、同一教师 | 900／900 | 300／300 | 300／300 |
| 同一学生组、不同教师 | 900／300 | 300／300 | 300／300 |
| 不同学生组、同一教师 | 300／900 | 300／600 | 300／300 |

三例各有 12 人，两周均完整获配，硬违规为零。第一例的到校天数由 2 增至 6，连续授课由 180 分钟降至 60 分钟。覆盖优先也可能找到分散排法，第三例才显示均衡目标相对覆盖优先进一步降低教师峰值。小案例没有证明大型学校、具体学生或教师的实际体验改善。

### 授权增加的名额

可选的 `seat_expansion` 包含授权依据 `source` 与整数总额 `budget`。一个班只能选一个版本。带 `increase_from` 的选项须指向本班原始选项且只改名额和标识。额度按启用后的班额差支付，空余名额也计费。教室容量、占用、资格和保留席位照常复核。增加教室容量必须另行提供输入和来源。独立校验会按班列明已用份额并拒绝超支，重排时调班额也算一次班次变动。

在新增需求重排时可用 `entry_guard=True` 配合 `service_first=True` 加验新增组获配人数。该检查和全校整数门槛、受损组、扰动上限分别核验。即使新增门槛无法达到，仍报告原始全校分子与所有新增申请者。

### 跨课程开班配额

`seat_pools` 除了共享选课容量和外部占用，还可设置整数 `max_open`。关联班次只要已开就计一次，包括空班。求解器约束各班次全部可选时段的开班决定，校验器从导出的开班表重新计数并按池报告 `shared_opening_limit`。Excel 扩展字段支持无损往返。

## 允许的联选组合与整组注册

课程的 `registration_sets` 列出允许登记的物理班号集合。未给此字段时，按原组件和 link 规则检查。字段存在且为空数组时不允许登记。课程的 components 始终全部必需，additional_components 只在精确列入某组时随组必选。每个组合给出唯一 id、sections、source，可另列 requires_tags（全部具备）、any_tags（至少一个）、excludes_tags（任一命中即拒绝）及 allowed_courses（允许的目录课号）。同一物理组合只列一次。各组合学分不同时必须全部逐项列 credits。不会自动把两个许可组合交叉拼成新组合。

学生的 `atomic_requests` 逐组写 id、requests、source。一个组中全部请求均达到各自选课数量，或整组均不登记。是否完成独立请求仍由原规则决定。多组可交叉。取消班次、资格失效、换教师和改期都不能打散约束。明确获准的退课例外应另行登记、重新锁定，不能由求解器推定。

共享池的 capacity 管实际占用。max_open 管打开的班数。max_offered 管开班总名额，按每个成员班选中容量加上池外占用 outside，不因尚有空位而放宽。班内既有占用已在该班总额中。一个池内不同班的教师和教室仍分别校验。

### 可复核的资格缺口

对必选的课程和组件，按可能登记的班号集合合并学生，构造从请求组到物理班的最大流。容量为该班单个最大名额方案扣除已占用数。最小割导出一组学生及其能用的全部班号，独立求和复核缺额。忽略日期和其他课程等限制仅用于计算乐观上界。不同割的缺额不可直接求和。此项不会缩减真实求解模型。

~~~sh
python -m university.campus demo registration --mode physical --out output/registration/fixed
python -m university.campus demo redistribute --mode balanced --out output/registration/transfer
python -m university.campus replay output/registration/transfer
python -m university.campus.proofs --case linked-registration --new output/registration/fixed-rerun.json
python -m university.campus.proofs --case registration-plus-one --case registration-plus-two --case registration-move --new output/registration/other-permissions.json
~~~

合成示例中 12 人受资格约束只能进 A1，另 2 人只能进 A2。两组讨论与额外课程 B 一起校验。原班额 10 和 4，理论最多 12/14，固定班表、联合、按班号合并及均衡四种方法均达到上界。只允许在 A1 加席时加 1 席只能到 13/14，加 2 席可到 14/14。另行预授权调剂时，模型在相同教师、教室、时段和总名额内选择 12 和 2，也达到 14/14。调剂授权没有加入原场景。见[原始四种分班](../evidence/bounds/registration-v1.json)和[另行授权的三个情景](../evidence/bounds/registration-budget-v1.json)。
