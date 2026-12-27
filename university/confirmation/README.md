# 全校排课独立复核

[登记协议](protocol.json) · [证据核查与未闭合问题](RESEARCH.md) · [41 校统计来源](../provenance/ATLAS.md) · [基础教学输入](../campus/README.md)

**41 所学校的真实全校结果目前均无法验证。** 本模块可以执行和复查一项独立研究。没有任何校方为本项目确认真实全校分母、全部资源或完整留出学期。未经授权的公开材料不能进入正式分支。

## 在本机重放虚构示例

从仓库根目录在新的输出目录运行。Python 3.11 以上，测试环境采用项目的开发依赖。正式复核机只需基本依赖和可选的签名验证库。

~~~sh
python -m pip install -r requirements-dev.txt
python -m university.confirmation matrix --out output/current-review.json
python -m university.confirmation demo --out output/rehearsal
python -m university.confirmation check-demo output/rehearsal
python -m pytest -q university/confirmation
~~~

`matrix` 读取原始学校排名阈值、并列和已核查证据，逐校列出每个必测情景的未决资料，不借用 IPEDS 人数作为需求。输出的 `holdout_term` 为空。来源核查的年份与留出学期分开。它不会自动发现、摄取或上传任何私有输入。

演练使用 6 人、2 门课、每门 2 个联选组件，另有共享代课教师和替代教室。每个事件都从校验通过的原课表独立开始，事件前已授课时保持不变。合成压力回归可改用 `demo --full --out output/rehearsal-100`，登记见[百人演练协议](rehearsal-protocol.json)。程序只为虚构学校在内存中创建临时测试凭据，演练的评定始终为 `null`。使用不同的 Python 进程运行 `check-demo` 会读回每份保存的候选、核验对应收据并重新判定。

|输出|含义|
|---|---|
|`doc.json`、`recipes.json`|可运行的虚构输入模板和全部预先列明的事件。新增请求有独立 ID。|
|`study.json`|输入与分母摘要、代码、环境、事件、预选方法、目标和预算。|
|`actions/01.json` 等|每种方法的完整解、候选时间、交付时间、内存、受损者、变更和失败信息。|
|`trial.json`|同一顺序合并的全部尝试。已占用的序号不能被覆盖。|
|`trust.json` 和 `receipts.json`|仅供本次虚构演练使用的公钥和三段审核记录。|
|`report.json`|从原始材料重建的决策、分组、违例、受影响者和负荷比较。私有研究的同类内容只保留在本机。|

## 计分依据

每个学校独立登记。一套正常课表先比较原有教学时空和师资安排下的分配、覆盖优先、舒适度优先以及两种师生权重。各项单独计算交付时间。只允许预选的一种正常方案作为事故起点。它若缺失或硬约束无效，后续一律标明未能开始，不切换到成绩更好的对照。有效但迟到的方案仍可作事故诊断，常态已不能过线。

常态 1 项，加 7 类事件的轻、中、重 21 项，每项要求在同一份完整课表中 `100 × K ≥ 95 × N` 且独立硬违规为零。每起事件同时保留原样撤下不安全安排、局部重排和全局重排。另测一次所有场地关闭。极端项不参与 22 个正式单元的判定。总计 5 + 22 × 3 = 71 次方法执行。每种策略都以相同资源重新开始。超时记为未守时，禁止调换方法或拼接运行结果。无需求总体时保留无法评估状态。

- 按人重算全部联选、必修、获准组合、学分、资格、通勤和共享容量。重复 ID 内容冲突即拒绝。资料不全的有效需求仍计入 N。双专业可重复进组。每组独立列人数、原因、最差组与完整度。
- 事件先重放原分配。事件前完整且事后原计划失效者固定为受损组。新增人只扩充分母，不进入受损组。恢复不足 95%、新增原本完好者失配、改班比例超限或交付迟到，均不能通过该单元。受损为零时恢复率无定义。原有学生和新增学生分别计数。
- 搜索时钟和交付时钟分别记录。后者包含事故处理、校验、变更报告和完整 JSON 编码，止于本机可交付字节生成。检查点写盘、事后独立重放与离线研究报告另计。进程峰值内存含导入和同进程历史开销，无法取得有效值时不计通过。每条记录的内层变化报告可描述较早时刻的候选，最终判定用较晚的交付时钟。
- `comparisons` 对全体和共同获配者分别计算师生峰值、连续上课、长空档、早晚、跨楼及偏好等指标。以 `campus/preregistration.json` 中的主指标和保护项检验。人的取舍、必修损失、组内退化和登记状态保留。缺少有日期的工作量依据时，结果只支持输入中规定的代理量。
- 恢复原表前须核对未受影响的原始资料和原方案摘要，在资源实际恢复后调用 [rollback](../campus/recovery.py) 再校验。不存在原位写回教务系统的代码。

## 在授权的独立工作站使用

仅在实际已获授权时操作。学校或独立审核方保管和确认下列材料。仓库不附正式公钥、可签发真实记录的凭据或测试学校例外。基准不使用网络数据库。以下只描述文件约定，不能凭自填标志证明来源。

1. 在工作树外创建本地案例目录。放置 `doc.json` 和 `recipes.json`。真实案例只接收 `real_full`、正常学期、已核定的 `population.confirmed` 和可对账的 `enrolled_count`。匿名学号、教师和场地键须跨表稳定。仅允许有理由且明确没有需求的记录退出。校名取排名校区域名，校历开学须晚于登记日，开发期和[额外暴露期](exposures.json)不可用。
2. `doc.confirmation` 中记录 `holdout`、`independent_review`、`not_used_for_tuning`、`registration_ref` 及 `sources`。后者恰有下表 12 项。每项用对应本地 `evidence/<field>.record` 原始字节的 SHA-256 小写十六进制值。记录可为授权源本身或可由保管人独立查验的最小来源清单。程序校验文件是否存在、非空、摘要相符。内容、合法使用条件和校内范围仍须保管人逐项核实。
3. 明示每项事故的对象和强度，见演练中的 `recipes.json`。用 `basis` 注明本校历史依据或明确假设，附本地证据和时间。输入列出受影响的教师、实验室、楼、班、通勤分钟和新增学生，按轻、中、重非递减。需求激增须保留目标必修课的新增原始请求，正式渠道无自动克隆。多事件至少包含两类变化。事件表在求解前锁定，事件开始时再绑定唯一被选正常课表。无法用历史数据证明发生频率时不解释为实际概率。
4. 保管人和观察者须独立于算法开发和彼此。学校或审核方在项目外管理一次性登记台账，核实身份、授权、公钥和封存状态。任何人自行提供的密钥对、命令行地址或签名本身都不能证明身份或材料真实。每次新研究先固定源版本和所有方法。所有真实材料、签名和导出只留在学校批准的环境内。

|字段|至少需核对的内容|
|---|---|
|population|同一学期在册、跨院去重、零需求及排除原因|
|requests|原始必修与选修、首选、候补、被拒和替代组合|
|qualifications|每人先修、资格限制及允许例外|
|capacity|授权席位和共享、外部占用、预留池|
|calendar|教学日、节假日、补课与非标准学段|
|policies|校区、院系、年级、项目及优先级版本|
|faculty|当期教师任命、任课授权、可用时间与合同负荷|
|rooms|允许使用的房间、容量、设备、可用窗口与预订|
|travel|实际跨楼、跨校区时间和无障碍约束|
|catalog|学校本科目录、班次、跨列、合班和联选关系|
|coverage|与校方独立台账的逐级对账和漏项|
|exceptions|例外、历史变更、实际事件或登记的情景假设|

### 封存、交付与复查

以下路径是代号。按独立审核方批准的预选方法、研究编号与预算使用本地目录。每次实际运行只占用一个尝试目录。

~~~sh
python -m pip install -r requirements.txt -r requirements-confirmation.txt
python -m university.confirmation register --case CASE --run-id ID --variant stress --normal balanced --remedy global
python -m university.confirmation run --case CASE --trust REGISTER
python -m university.confirmation review --case CASE --trust REGISTER
~~~

第一步在 `CASE/study.json` 生成只写一次的登记。由外部审核方独立维护 `REGISTER`。其 JSON 字段恰为 `channel`、`run_id`、`registration`、`valid_from`、`valid_until`、`register_ref`、`custodian`、`observer`。前两项来自本次登记，`registration` 为程序打印的登记摘要。有效时间用以 Z 结尾的 UTC 时间。最后两项是独立确认的两个 32 字节 Ed25519 原始公钥的小写十六进制。登记须先于取得留出集结果，审核方应拒绝重复登记或登记后调参。

审核方按[声明字段和签名格式](custody.py)在自己控制的环境中审阅并签发三份独立声明。调用 `statement(study, registry, stage, when, prior, result)` 得到 payload。对 `message(payload)` 的原始字节签名。每份收据含 `payload` 和 64 字节签名的小写十六进制 `signature`。程序只读公钥。摘要按[规范化 JSON](../campus/protocol.py)生成，禁止非有限数和重复键。

- `freeze` 由保管人签，前项与结果均为空。`start` 由观察者签，绑定完整的前一收据，结果为空。写入 `CASE/release.json` 的两个同名字段。
- 执行 `run`。材料、身份、代码、预算和机型经核对后写入 `CASE/attempt`，包含逐次检查点和 `trial.json`。此时通过值仍为空。中断、超时和故障须保留，禁止删除后重跑挑选结果。观察者须独立记录唯一尝试、交付时刻和资源消耗。
- `finish` 由观察者签，前项为完整 `start` 收据，结果为完整 `trial.json`。单独写入 `CASE/finish.json`。复核机执行 `review`，重新用原始资料检查所有方案与变化。只有外部独立台账及内容审核都成立，本机受信结果才有相应意义。已知失败不会被其他单元平均抵消。

发布脚本从不搜寻 `CASE` 或将本机结果写进公共进度表。发布汇总前还需审核小群体披露风险。未来若更换算法、数据或规则，封存旧记录为回归集，另取独立学期。

## A complete rehearsal with the original failures

[Read the 100-person study](EXERCISE.md) · [Download its fictional evidence](exercise.json) · [Follow-up specification](frontier.json)

Run `python -m university.confirmation.publication` to rebuild all 71 actions from the archived data. Add `--expand output/exercise-copy` to inspect the input, per-action plans, study manifest and every group in the full report. The exercise contains no real names, signing secrets or university authorizations. The exporter accepts only this simulated input and trial digest. Test keys are public and synthetic. Every acceptance result remains unavailable.

The selected remedies in 14 of the 22 required scenarios missed 95% coverage. Five also exceeded their section-change limits. The normal balanced plan reduced some individual peaks. The 95th percentile stayed at 480 for both groups. One instructor had a higher peak than in the coverage-only proposal. No method earns an overall comfort improvement. The follow-up keeps the existing exercise fixed and records any hypothetical new offerings separately.
