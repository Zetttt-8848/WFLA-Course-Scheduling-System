# 应急恢复、回放与撤销

从已保存并通过独立校验的版本开始。默认输出目录只能新建，不会覆盖原方案。以下案例的需求与资源均为合成。

~~~sh
python -m university.campus demo linked --mode published --out output/campus/incident-demo
python -m university.campus.incidents inject output/campus/incident-demo --event demand_surge --severity medium --out output/campus/surge
python -m university.campus.incidents verify output/campus/surge
python -m university.campus.incidents minority
python -m university.campus.incidents minority --new output/campus/repeat-10000.json
~~~

新需求必须在所有重排前登记。合成需求上升时先定位单一必修课请求中人数最多的课程，再重抽整份课程组合，保留先修、共修和同选结构。用相同种子生成分层嵌套的教师、实验场地、建筑和班次集合。事件参数和改动预算见[事前登记](preregistration.json)。一般时间取学期第一天，使用 `--cutoff 2026-09-10` 可改为某日开始。按实际时间冻结过去，保留不可变的原课表、上课记录、已用合同课时和每周负荷。未上完的班可换后续教师、教室和时段，不推定学生有权转入已经开始的班次。没有逐日工作量的异步课不能可靠分段，拒绝自动拆分。需要以原表和全部事件重新登记，不能把同一段过去重复扣除。

| 策略 | 可改范围 |
|---|---|
| none | 仅停用不安全的课次或撤下失效的个人组合，不尝试找替代方案 |
| local | 可变动直接失效的班次与受影响学生，并可使用事件前已声明的同课程候选班 |
| global | 在原定资源、人员、冻结与硬约束下让全校重新协调 |

两种重排均保护先前未受损的完整获配者，先比较恢复与覆盖，再减小改动。额外保护形成受限搜索，失败不能推论原始物理资源必然无解。停用资源和原硬锁冲突时，不写出不安全的建议表。原始受损名单来自失效前完整获配、在事件后照搬原安排无法完整获配的人。没有受损者时恢复率保留空值。恢复用时包括识别受损者、生成改后候选与复核。三个方法分别核对时限、最大变动占比和新增失配，不能合并得分。

### 一万人中只有一个专业失去实验室

[合成记录](../evidence/minority/minority-v1.json)使用用户指定的失效位置，和按固定种子抽取目标的场景分列。实验室关闭前有 100 个班，每班 100 人。一个普通教室在事前具备实验条件，周二空闲。关闭原实验室后，撤下受损班的安全对照仍有 9,900/10,000 人完整获配，Lab 专业 0/100。局部与全局重排均只动一个班，恢复 100/100。首轮分别耗时约 3.53 与 14.24 秒。机器差异会影响时限，代码变更前的证书包含源码指纹及基准提交。这里没有真实大学的恢复率。

### 本地故障记录和回滚

导出目录包含原输入、原安排、incident.json、实际受损者、错误定位、重排前的新清单和策略子目录。每种策略保留变更、人员得失、教学量与偏好变化。有安全候选时另存课表、逐人校验和逐日工作量。处理真实事件时只读取本地授权的明确故障文件 `--actual path/to/incident.json`，不能用合成抽样冒充校方记录。应急数据限本地使用。

恢复原资源后，将重新确认的输入传给 `python -m university.campus.incidents rollback output/campus/surge --restored-input path/to/restored.json --out output/campus/restored-plan.json`。仅当完整资源、名册和事件均已回到原始状态且通过复核，才允许导出原表副本。仍有新增需求或场地未恢复时须继续使用新名册重新安排。程序不会写入校务系统。
