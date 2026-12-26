# Berkeley · 本科课程组合与班次压力

## 登记人次如何进入联合排课

本阶段[登记](econ.json)在[经济系公开数](../census/faculty_detail/extension/berkeley_econ_current.md)和[逐班名额上界](../census/faculty_detail/extension/berkeley_econ_bounds.md)之后完成。200 个班号有时刻，其中 27 个讲授、173 个讨论。21 门课的关联讨论逐门对齐讲授登记。另 6 门只建模公开的讲授。5 个小组和 1 个独立学习班不在此投影。课号的本科标记不能确认每名登记者的本科身份。

对 5,431 个讲授登记人次和 4,507 个讨论登记人次，先保留各原班的数目，包括登记超过展示上限的情况。一个讲授及其关联讨论只构成一门课请求。讨论班原始标签只用于还原观测边际。按原分项生成的假设标签未经校验，不能拿来当已公布的可行排班。

[校方转学样表第二学期](https://econ.berkeley.edu/sites/default/files/2026-04/26-27%20Transfer%20Student%20Advising%20Handout.pdf#page=2)将中级经济理论与计量经济学排在同一栏。第一组选取 100A、101A、100B、101B，第二组为 140、141。使用[专业规则和样例核对](../census/faculty_detail/extension/berkeley_econ_paths.md)对应这两个位置。将两门组合投影到 2026 秋只用于测试，同学业进度不一定对应这一学期。没有按课号推断年级或补出学生所修的其他课。

| 计量登记参与同修的假设 | 两门请求人 | 一门请求人 | 模拟人数 | 讲授请求人次 |
|---|---:|---:|---:|---:|
| 0% | 0 | 5,431 | 5,431 | 5,431 |
| 50% | 303 | 4,825 | 5,128 | 5,431 |
| 100% | 606 | 4,219 | 4,825 | 5,431 |

按计量课程的登记数用最大余数法分配同修人数，逐行按理论课登记比例做第二次整数分配。组内按固定种子和匿名顺序散列排列，生成时不看钟点、结果或余位。未配对者仍留作单门请求。不得将同时选课的人数、实际总人数或个人资格解读为已确认。没有拿一次配班结果反推下一套名册。

## 资源和证据

- 对每套名册，冻结同一时间、教师、地点和公布上限。跨楼或转为线上按 0、10、15 分钟分别测试。按[预约政策](../policies/BERKELEY_BOOKING.md)还原系统结束标签，分开记录房间占用和课堂开始。未见起止日期时只作整个常规学期的压力假设，使用已核校历并剔除停课日。不能由这些假设保证考试和其他课程可行。
- [Wheeler 102 的校方教室库](https://classrooms.berkeley.edu/classroom-database/wheeler-0102)列 69，另一个[无障碍资料库](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-102)列最大 60、标准 64。[Wheeler 120 的教室库](https://classrooms.berkeley.edu/classroom-database/wheeler-0120)列 40，[无障碍资料库](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-120)列最大 40、标准 45。记录时间和字段含义不同。隔离方案停用这两间，另一个情景使用各记录中较小值作为假设的同时到场上限。其他房间按既有投影。不从额外座椅推导登记权。
- [Dwinelle 254](https://classrooms.berkeley.edu/classroom-database/dwinelle-0254)列 30 个座位。21860 的 31 次登记全部保留，按上限 30 重新选择讨论。课 C3 讲授在网上同步进行，限额仍为 130，不能用更多讨论席位补足讲授限额。
- 共 18 个情景，每个情景登记三种对照。分班前先固定同一名册，按课程组合跟踪最差组。涉及两个班次的学生必须取得所有必需讲授和讨论才贡献一个人。改进课堂负荷时固定人选并保护个人。没有实际需求全量、教师权利、院系之外的占用或入学资格，本批所有通过字段限于仿真假设。

~~~sh
python -m pytest -q university/berkeley/test_econ_grid.py
~~~

## 固定课表结果与重放

[逐人分配](econ_results.json)保留 18 个情景、各 3 份可拆解的完整方案。按 `econ_grid.cohort` 的模拟编号顺序解码连续重复的方案。空串表示整人未获配，单号为一个讨论班或独立讲授，带加号为两门课。讲授由子班唯一还原。输入版本为 [b805d55](https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System/commit/b805d55663e7f829dacbdb2f47bcbe1ae4ab269b)，实验代码另记录内容摘要。每个情景只运行一个序列，每个求解单线程上限 30 秒。所有 54 次求解器报告最优，导出后三种方案逐人独立重放，模型内发现的硬违规均为零。

| 同修比例 | N | 跨楼 0 或 10 分钟，隔离 | 跨楼 0 或 10 分钟，取低 | 跨楼 15 分钟，隔离 | 跨楼 15 分钟，取低 |
|---:|---:|---:|---:|---:|---:|
| 0% | 5,431 | 5,241 | 5,428 | 4,898 | 5,086 |
| 50% | 5,128 | 4,917 | 5,104 | 4,685 | 4,873 |
| 100% | 4,825 | 4,593 | 4,780 | 4,377 | 4,565 |

表内为整人取得所有请求的人数。0 与 10 分钟分别计算，数值相同。每种策略有 13/18 个情景达到模拟总体阈值，2/18 个情景所有请求组均过线。前两种策略允许替换人选，第三种固定第二种获配者。教师端 24 个可见署名标签的课堂单日峰值 P95 均为 170 分钟。173 个讨论未取得可入模的署名，170 个班号在这一版按完整常规学期投影。教师计划保持不变。课堂峰值按要求出席时长汇总，高强度相邻课用时长代理，课后作业和备课没有被填成零。

**一个取舍。** 100% 同修、10 分钟、教室取低时有 4,780 人取得完整组合。42 个 ECON 101A + 140 的双课请求面对讲授碰撞，另 3 人受 ECON C3 讲授上限限制。在同一组 4,780 人中，保护方案相对均衡方案让 311 人峰值下降，32 人紧邻长课次数下降，这两项无人上升。平均个人单日峰值 120.96 降至 117.72 分钟。但有 218 人上课天数增加、173 人长空档次数增加、161 人跨楼次数增加、11 人最长连续时长上升。不能把该方案推荐为人人都更便利的方案。另一个 15 分钟、同样教室条件的案例中，原 474 个完成双课的学生增至 479 个，而总 K 仍为 4,565，讲授硬碰撞组依然 0/42。

**上界的独立检查。** [每个整数权重](econ_cuts.json)对应一个班的容量或一个请求组的人数。对每种可行完整组合，检查其所有必用班次和请求组权重之和至少为一百万。总获配人数不可能超过各上限乘相应权重之和除以一百万取整。价格搜索使用线性规划，证明只用整数，不读取求解器最优标记。18 个上界均与见证相等。这只证明固定模拟名册、时间与资源假设下的最大完整人数，不证明某人必定无法获配，也不证明偏好最优。另见[同修上界](../census/faculty_detail/extension/berkeley_econ_pairs.md)。

~~~sh
python -m university.berkeley.econ_run verify
python -m university.berkeley.econ_bound verify
python -m university.berkeley.econ_ledger --xlsx output/research/berkeley-econ-v1.xlsx
python -m pytest -q university/berkeley

# 新目录重做一次全套求解，允许在同一目录重启，已写入的情景仅重放
python -m university.berkeley.econ_run run --root output/berkeley/repeat
python -m university.berkeley.econ_run collect --root output/berkeley/repeat --archive output/berkeley/repeat.json
python -m university.berkeley.econ_bound build --plans output/berkeley/repeat.json --certificates output/berkeley/cuts.json
~~~

新运行的耗时、环境、散列与并列方案可能不同。对比时以逐人校验结果和上界为准，不能用不同方案中成功学生的并集计分。

## 补核和两组已登记追试

[缺日期班次补核](../census/faculty_detail/extension/berkeley_econ_dates.md)单独查证原有 170 个常规学期假设。3,013 条日期、地点与时刻逐条相同。200 个班的页面都列 8 月 26 日至 12 月 11 日，常规教学截止 12 月 4 日。没有据此把复习周算作常规授课。旧版信息缺失标记保留。

- [多项保护](protection.json)固定 v1 均衡方案同一批已获配人，以五组预先指定的限制与优先级检查峰值、紧邻长课、天数、跨楼、连续时间、长空档等能否共同改进。90 个对照全部来自同一批 18 个情景。
- [取消讨论班](cancel.json)从 v1 的受保护方案开始，18 个情景各取消 173 个讨论中的一个，分别记录不修复、只修复受影响人、保护未受损者的全局重排。3,114 次独立取消包括零受损，受损数和班号已在进度表登记。恢复目标 95%，原无关已成功人群不得丢失，允许更改其中至多 2% 的个人分班。每种策略预建索引后的限时 30 秒，须包含独立核验。仿真满足率与正式验收分开。

## 五种个人保护对照

[90 套模拟分配](protection_results.json)中，306 次依次优化都返回最优。逐人验证每个对照的获配名单、课程资格假设、时间、席位和教师标签与同情景均衡方案的对应关系。个人负荷的九个量是峰值、相邻长课次数、最大连续时长、长空档次数、用餐窗口不足次数、跨楼次数、上课天数、9 至 17 时以外的分钟和单日不同课程最大数。天数包括同步线上课，不等同于实际到校。所有方案按相应保护限制执行。

| 限制范围 | 首要目标 | 有人峰值下降的情景 | 有人天数减少 | 有人跨楼减少 | 有人至少一项恶化 |
|---|---|---:|---:|---:|---:|
| 峰值、紧邻长课、天数 | 峰值 | 12 | 10 | 10 | 16 |
| 再加连续时长、跨楼和长空档 | 峰值 | 10 | 0 | 10 | 4 |
| 九项 | 峰值 | 6 | 0 | 6 | 0 |
| 九项 | 天数 | 6 | 18 | 6 | 0 |
| 九项 | 跨楼 | 4 | 0 | 12 | 0 |

每行分母均为 18，各列可重叠。压力最大的一天更轻和每周少来一天可能相互制约。例如 100% 同修、10 分钟、教室取低的同一批 4,780 人中，仅保护峰值、紧邻和天数可使 140 人峰值下降。九项均不许恶化时，无法再降低峰值总和，优先减少天数可使 104 人少上课几天，优先跨楼可使 190 人减少跨楼次数。两种分法不合并计分。个人偏好未调查，不能声称体验得到主观认可。教师的公开署名负荷不变。

~~~sh
python -m university.berkeley.protect_run verify
python -m university.berkeley.protect_ledger --xlsx output/research/berkeley-guard-v1b.xlsx
python -m university.berkeley.protect_run run --root output/berkeley/guard
python -m university.berkeley.protect_run collect --root output/berkeley/guard --archive output/berkeley/guard.json
~~~

## 讨论班取消与恢复上限

[取消清单与验证摘要](closures/checks.json)逐案保留三种策略对应的匿名变更。数据口径和 30 秒策略时限见[预登记](cancel.json)。每次均在开课前取消一个讨论，不使用空房增开班。18 种常态分别覆盖 173 个讨论班。242 次没有已获配者直接受损，恢复率记作不适用。其余 2,872 次有受损者。

| 策略 | 无人恢复 | 受损者恢复至少 95% | 模拟总体过线 | 恢复、扰动、时间及总体均过线 | 未受损者有改班 | 新增失配 |
|---|---:|---:|---:|---:|---:|---:|
| 撤下失效方案 | 2,872 | 0 | 1,636 | 0 | 0 | 0 |
| 仅修复受损者 | 1,434 | 628 | 1,773 | 505 | 0 | 0 |
| 保护未受损者的全局重排 | 1,422 | 644 | 1,776 | 521 | 22 | 0 |

这里只按有受损的事件计数，非同一独立人群。全局方案优先恢复受损，再最大化完整获配人数，再减少无关人员改班。未受损者始终保持完整，最多允许其中 2% 更换班次。三种方法均未超本机登记时限，测得最慢一次约 0.963 秒，含增量复核，不含每份基准的一次性建索引和归档写盘。有 36 次让原先没有完整课表的人新获配，另算在 K，不能算作受损恢复。即使全局重排，2,758 个有受损的情景仍有某个请求组未过线。班次取消涉及的讨论无可核署名，无法确认老师实际负荷变动。

**为什么修不回来。** [逐班证书](cancellation_limits.json)先扣除关闭的讨论席位，再扣除必须保护的同课未受损者。仅凭名额可证明 1,748 次未过线。进一步去掉所有原完整请求组都无法通过时刻与跨楼要求使用的班次，另有 480 次未过线。任何恢复方案仍要在这个上限内，每次都已有同数的完整分配见证。旧未获配者仍计算在总需求内。该证明只适用于不让其他已成功者失去完整课表的恢复目标。扩大到其他课表、重新定时、未核实资格或增加位次，都须另算。

**具体变动。** 50% 同修、跨楼 0 分钟、隔离两间教室时，取消 ECON 140 的 21857 班使 30 人失效。仅修复无法排回任何人。全局调整另外 30 人讨论时间后，30 人都恢复，完整人数回到 4,917/5,128。总请求和席位没有变化。22 个全局改善案例包括 ECON 140 的 16 个和 101B 的 6 个。

**重放与回滚。** 每个常态文件以 CCN 分组，再按 manifest 里的三种策略顺序排列。每一行第一个列表记录从零开始的名册位置和整套新班号，空串代表整人未获配。其后是列值、独立复核摘要、求解日志、复核秒数和策略总秒数。没有变更的人逐一沿用原 protected 分配。先核对原文件和完整课表哈希，再应用变动。复原时丢弃这层变动并重新核对原分配，只有事件解除后原方案才可用。未连接任何校务系统。

~~~sh
python -m university.berkeley.cancel_run verify
python -m university.berkeley.cancel_bounds verify
python -m university.berkeley.cancel_ledger --xlsx output/research/berkeley-cancellations-v2.xlsx
python -m pytest -q university/berkeley/test_cancel.py

# 从原基准重做。已完成的单个事件在重启时只重新核验。
python -m university.berkeley.cancel_run run --folder output/berkeley/cancellations
python -m university.berkeley.cancel_run collect --folder output/berkeley/cancellations
python -m university.berkeley.cancel_bounds build --folder output/berkeley/cancellations --file output/berkeley/bounds.json
~~~

[名额增量对照](headroom.json)单独登记。固定其他课与时段，仅在已有室容内考虑假设批准的登记增量，不得代替原预算结论。

## 只替换被撤的讨论班需要多少名额

[预登记](headroom.json)固定所有未受损者、已失败名册、主班和每个人原有的另一门课。不同于允许改变另一门课的第二轮方案。第一步只用已有空位，第二步允许申请超出原班注册上限的位次，但不超过原有名义房间容量。网络课无增额，两间公布值不一致的房间沿用各自隔离或保守上限。实际获批、师资承载和批改工时均未知。不能替代原预算或整校验收。

|受损恢复目标|无需增加|须增加才可达|增额中位数 / 最大|仍不可达|可达且模拟总 K/N 达到 95%|
|---|---:|---:|---:|---:|---:|
|95%|628|1,692|21 / 48|552|1,730|
|100%|628|1,674|22 / 50|570|1,726|

每行分母 2,872 次有受损的事件，242 次无人受损，恢复率和最低费用不适用。两个目标共用一次匹配计算，不能叠加计时或相加人数。最慢一次含独立验证约 0.105 秒，未计一次性建表与写盘。另有 1,377 次 95% 目标方案中至少一名共同获配者的峰值变高，170 次有人相邻长课增加。两列可能交叠，不以恢复达标代替体验改善。

**可复核的最小值。** 每人只可换到完整课堂组合仍合格的同课讨论班。受损人数 A，任意受损子集 H，只能使用其相邻班的剩余席位。总恢复人数至多为 A − |H| 加相邻剩余席位总和。[记录](headroom_results.json)逐例给出两套匹配与达到相同上界的 H。若两次最大匹配数为 F₀、F₁，目标人数 T 超过 F₁ 则不可达。否则最少新增 max(0,T−F₀) 席。删去所有超额注册后必须是原容量下的匹配，证明下界。增广路只在终点增加一个人，原有免费席位数保持最大，按需删去多余的付费位次即可取等。不可达时保留人数最优解，单独列其增额，目标费用留空。

~~~sh
python -m university.berkeley.headroom_run verify
python -m university.berkeley.headroom_ledger --xlsx output/research/berkeley-headroom-v2a.xlsx
python -m pytest -q university/berkeley/test_headroom.py
python -m university.berkeley.headroom_run run --folder output/berkeley/room
python -m university.berkeley.headroom_run collect --folder output/berkeley/room --archive output/berkeley/room.json
python -m university.berkeley.headroom_run verify --archive output/berkeley/room.json
~~~

[体验复查](burden.json)冻结每次恢复的具体名单、名额成本和受影响范围。另对[讲授调时](retime.json)登记原时刻与全部历史时段组合，保持课时、容量与考试边界。二者都是看过此前失败后的开发实验。

## 恢复同一批人后还能让谁轻松一点

[登记的两组对照](burden.json)沿用名额实验选中的每个人、同一总增额和未恢复名册。第一种锁定每个班的增额。第二种允许在不增加总额的情况下调剂到其他有物理余量的讨论班。两个版本都需另获校方批准。各班课堂与已知署名时段均不变，没有把新增批改工作记为零。

|恢复目标|可否调剂|撤班后的恢复名单不变|负荷恶化人数下降的情景|负荷恶化人次，优化前 → 后|与最低增额方案比，峰值下降 / 上升人次|
|---|---|---:|---:|---:|---:|
|95%|否|3,114|40|23,346 → 23,150|212 / 68|
|95%|是|3,114|762|23,346 → 17,899|5,453 / 2,409|
|100%|否|3,114|40|24,049 → 23,849|224 / 68|
|100%|是|3,114|754|24,049 → 18,415|5,646 / 2,183|

恶化指与撤班前相比，个人单日峰值或紧邻长课增加，任一项恶化只计一次。表的最后一列另与最低增额方案直接比较。计数跨独立事件，不能当作独立学生人数。每种目标 242 次无人受损，2,872 次有受损，2,850 次至少恢复一人。允许调剂时，1,197 次实际改动增额去向，137 次消除全部主要恶化。仍有 1,262 次存在个人恶化。两种方法保持前批结果中的目标不可达、未恢复人数与未获配学生，不靠换人改变负荷。两人交换导致一人获益、一人恶化时也逐项记账。

**检验。** [12,456 份结果](burden_results.json)以相对最低增额方案的差异储存。每位恢复者向一个选项送一单位流。接收班将流量分给免费和需申请两端，后者总流量固定。在优先压低主要恶化人数后，按登记顺序减少个人峰值上升人数、超出分钟、额外相邻次数、其余七项恶化数，最后减少相对前案的改动。每一层的权重都大于下层能改善的总量。[独立检查器](burden_check.py)还原允许的课程组合，按六元整数向量对残差网络检查负环。如果存在严格更好的分配，两份流量之差是环流，必有负费用环。仅凭求解器标记不足以通过。每次额外求解及复核均在 30 秒内完成，最慢约 0.134 秒。

~~~sh
python -m university.berkeley.burden_run verify
python -m university.berkeley.burden_ledger --xlsx output/research/berkeley-burden-v2b.xlsx
python -m pytest -q university/berkeley/test_burden.py
python -m university.berkeley.burden_run run --folder output/berkeley/burden
python -m university.berkeley.burden_run collect --folder output/berkeley/burden --archive output/berkeley/burden.json
python -m university.berkeley.burden_run verify --archive output/berkeley/burden.json
~~~

[个人保护对照](no_regress.json)另行冻结两项与九项不退化要求，基准设为原最低增额方案。

## 同一批学生的两项与九项个人保护 · v2c

[协议](no_regress.json)先于运行冻结在 0a41e36。对所有 18 组推算需求与校内转场、房间设置和 173 个逐班取消事件，分别锁定 v2a 的 95% 与全数恢复名单。原有学生、未恢复者、其他课程、教师时间和总增额都不变。增额在班间移动仍须另批。与 v2b 的相同总预算方案对照，不合并不同次分配。

| 恢复目标 | 保护 | 初始受损人次 | v2b 调剂 | 逐人保护后 | 保留的改善 | 较增额方案峰值升高 | 紧邻长课增加 |
|---|---|---:|---:|---:|---:|---:|---:|
| 95% | 日峰值及紧邻长课 | 23,346 | 17,899 | 17,911 | 99.78% | 0 | 0 |
| 95% | 全部九项 | 23,346 | 17,899 | 23,320 | 0.48% | 0 | 0 |
| 全数 | 日峰值及紧邻长课 | 24,049 | 18,415 | 18,427 | 99.79% | 0 | 0 |
| 全数 | 全部九项 | 24,049 | 18,415 | 24,029 | 0.35% | 0 | 0 |

表中受损是已恢复者的峰值或紧邻长课次数高于**撤班前**。个人保护基准为**最低增额恢复后**，所以两项零新增仍可能留下原有的恶化。保留的改善按减少的恶化人次之比计算。2,872 个非空受损事件中，95% 恢复目标仅有 2,320 个可达，全部恢复仅 2,302 个可达。242 个零受损事件单列不计。每项均为公开课表结合模拟需求的开发测算，名额审批与助教安排未确认。

95% 目标下，两项保护共 66,118 恢复人次。相较最低增额安排，5,924 人次峰值下降，660 人次紧邻长课减少。另有 5,588 人次的到校天数代理值上升，548 人次长空档增加，449 人次早晚课时间增加，396 人次跨楼次数增加，162 人次连续上课时长增加。指标可能重叠。这里的天数是有该课程组合教学的实际日期数，未获得个人通勤偏好。下一批 [到校天数对照](days.json) 单独测量这个取舍。

每人只能使用满足保护界限的完整路线。将完全相同的代价和可达集合合并为供给节点。使用 Python 任意精度整数将八级目标编码为无舍入的词典序代价，每级权重超过所有较低级的总变化。按残量最短路增广，再按原 ID 展开。[独立检查](guard_check.py)从原组件重建名单和收费，使用原始八维向量检查负环，核对两套基准和全部九项指标。结果保存相对最低增额方案的变更、校验值、耗时和内存。归档校验值 `6237e5d97744093eb5ed3e288d0f57e00b5d67611dc2f921f2ac0f4a9c972aae`。

~~~sh
python -m pytest -q university/berkeley/test_guard.py
python -m university.berkeley.guard_run verify
python -m university.berkeley.guard_ledger --xlsx output/research/berkeley-guard-v2c.xlsx
python -m university.berkeley.guard_run run --folder output/berkeley/guard
python -m university.berkeley.guard_run collect --folder output/berkeley/guard --archive output/berkeley/guard.json
python -m university.berkeley.guard_run verify --archive output/berkeley/guard.json
~~~

## 讲课时段与完整获配 · v3

[预登记](retime.json)比较 2023 春至 2026 春同一课的公开历史时段，加上 2026 秋原时钟。ECON 101A 和 ECON 140 的 7 × 6 种组合中，39 组违反至少一个等课时、教室或其他前置条件。逐项理由在[运行档案](retime_results.json)的 screen。[现行规则](https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)、[正向占用](../policies/BERKELEY_ROOM_AUDIT.md)和[期末考](../census/faculty_detail/extension/berkeley_econ_finals.md)分开核对。不能用没有查到授课记录推定可订房，变更学期期末考也需要重新批准。

保留 v1 每个场景原获配者的身份、同一份 5,431 项需求、课程、组件、容量、任课标签、场地和总授课分钟。ECON 140 每周一三 18:30，原共同考试不变。ECON 101A 原周三 17:00，改周一 15:00 或 16:00 时仍有 13 次、合计 2,210 分钟教学。按分组指引在同一考室分别代入 12 月 15 日 19 点和 17 日 8 点期末考。已知的终考冲突和授课冲突均禁止。ECON 191 的期末时刻未确认，样本中无联选，不能据此视为免考。

下表为**每个策略各 18 个场景**。第一种只保护原获配身份，第二种额外禁止任一共同学生或可见教师的峰值或紧邻长课次数增加。两者下表数字相同。全部是局部仿真，不计入学校验收。不将不同需求或场地口径相加。

| ECON 101A | 保留所有人可行 | 有新增 | 样本总额达 95% | 所有需求组各达 95% | 无法保留所有人 |
|---|---:|---:|---:|---:|---:|
| 周三 17 点 | 18 | 0 | 13 | 2 | 0 |
| 周一 15 点 | 16 | 8 | 13 | 6 | 2 |
| 周一 16 点 | 18 | 0 | 13 | 2 | 0 |

- 两种允许场地口径下，转场为 0 或 10 分钟且有联选的场景，15 点方案分别可新增 21 或 42 名完整获配者。全联选、10 分钟、按较低室容的样本从 4,780/4,825 到 4,822/4,825，最低需求组 ECON C3 为 130/133。16 点方案仍与 140 撞课。
- 15 分钟时，周一 14 点讨论班 21874 在 Etcheverry 3119 结束后仅有 10 分钟到 Valley Life Sciences 2060。其余三个班共 90 席。零联选的两个口径都需保留 111 人，至少差 21 席。整组最多各保留 4,877/4,898 和 5,065/5,086。4 次失败的 K 留空。另在全联选时，140 的四个异楼讨论班无法按时接上讲课，其他可用班次 390 席已占满。尚有合法的单人路线并不代表有名额。
- 两项保护没有覆盖所有指标。例如零联选、10 分钟、较低室容时，15 点方案为 111 名原获配者和一个教师标签减少早晚时段，但有 30 名学生连续上课变长。没有对未知助教和课外工作作出结论。[下一轮](linked.json)同时调整六个讨论班，另比较连续授课及早晚时段限制。

[求解](retime_model.py)按原组合和原班次压缩同类学生，联合选择完整路线后展开至原 ID。[独立复核](retime_review.py)从授课日、房间、考试、原选课和人员标签重建。排序目标先新增完整人数，再减少峰值或相邻长课恶化人数，最后少换讨论组件。若总人数为 N，三项的绝对权重为 (N+1)(2N+1)、2N+1、1。每人最多两项组件，较低层目标不能抵销较高层的单位改善。

[整数上界](retime_certificate.py)将所有资源价格乘以 100,000。对每一类，取所有合法路线中缩放后奖励减所占价格之和的最大值。原已获配必须恰好分配，允许负值，其他类再与零取大。各类人数乘这个值，加上各资源价格乘其上限，除以 100,000 向下取整。每个可行分配都满足这个界。GLOP 仅提供建议价格，复核按整数重新算所有路线。104 个有解结果的新增人数和全目标都达上界。另 4 个用只计算能保留原有多少人的上界证实不足。档案校验值 `8b97a8575ddfc6a9ae859b28c6aa0605a88b2c57110b0dc3fb31bf872cd3e755`。

~~~sh
python -m pytest -q university/berkeley/test_retime.py
python -m university.berkeley.retime_run verify
python -m university.berkeley.retime_ledger --xlsx output/research/berkeley-clocks-v3.xlsx
python -m university.berkeley.retime_run run --folder output/berkeley/clocks
python -m university.berkeley.retime_run collect --folder output/berkeley/clocks --archive output/berkeley/clocks.json
python -m university.berkeley.retime_run verify --archive output/berkeley/clocks.json
~~~

## 同一预算下个人上课天数的代价 · v2d

[冻结的四个方案](days.json)逐个复算 18 种需求和时空设置、每次 173 个讨论班取消、两个目标，计 24,912 项。始终保留最低增额方案的每个已恢复者、每个未恢复者、所有其他课程、名额增量总数和原有日历。每个目标内 2,872 个有受损者的事件，另有 242 个不适用。95% 恢复目标有 2,320 个事件能达到，全数恢复有 2,302 个。名额审批、其他课程、助教及真实偏好未知。

| 恢复目标 | 个人限制 | 主要负荷恶化人次 | 比 v2a 减少 | 上课日增加人次 | 上课日减少人次 | 最多增加天数 |
|---|---|---:|---:|---:|---:|---:|
| 95% | 峰值、紧邻长课和天数 | 22,952 | 394 | 0 | 378 | 0 |
| 95% | 八项，不限天数 | 18,661 | 4,685 | 5,294 | 378 | 28 |
| 95% | 八项，加至多 1 天 | 23,320 | 26 | 0 | 378 | 0 |
| 95% | 八项，加至多 14 天 | 19,920 | 3,426 | 3,916 | 378 | 14 |
| 全部 | 峰值、紧邻长课和天数 | 23,691 | 358 | 0 | 378 | 0 |
| 全部 | 八项，不限天数 | 19,194 | 4,855 | 5,513 | 378 | 28 |
| 全部 | 八项，加至多 1 天 | 24,029 | 20 | 0 | 378 | 0 |
| 全部 | 八项，加至多 14 天 | 20,419 | 3,630 | 4,145 | 378 | 14 |

上课日为该组合出现授课的不同日期。个人限制和上课日增减都以 v2a 为基准。主要负荷恶化指恢复后峰值或紧邻长课次数任何一项比撤班前更高。95% 目标和全数目标的 v2a 原数各为 23,346 与 24,049 人次。每行分别有 66,118 或 67,674 个恢复人次。个人保护与集体改善不能相互替代，也不能把不同情景的人次相加作独立人数。所有四种方法均在分配与复核的 30 秒增量预算内，基础数据和网络准备另计。

八项含个人课堂峰值、紧邻长课次数、连续上课时间、长空档、缺午餐窗口、跨楼次数、早晚课分钟和单日课程种类。14 天指整学期最多多上课 14 个日期。即使减少主要指标，也须向本人说明到校负担。无意愿数据时保留备选，不为个人自动选定额外天数。

[逐人检查](days_policy.py)重建每个候选的日期消耗，按原始八维代价检验残量负环，另核所有嵌套约束的八维目标次序。档案 SHA-256 为 `b29b253eb97093dbb436900bee694918f3bbda9424e23ba4605f30db95ec7774`。课表的共同获配者和原受损后恢复者各自独立统计。

~~~sh
python -m pytest -q university/berkeley/test_days.py
python -m university.berkeley.days_run verify
python -m university.berkeley.days_ledger --xlsx output/research/berkeley-days-v2d.xlsx
python -m university.berkeley.days_run run --folder output/berkeley/days
python -m university.berkeley.days_run collect --folder output/berkeley/days --archive output/berkeley/days.json
python -m university.berkeley.days_run verify --archive output/berkeley/days.json
~~~
