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
