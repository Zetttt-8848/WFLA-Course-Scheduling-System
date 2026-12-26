# Berkeley 通用教室申请条件与课程钟表

按 2026-12-26 UTC 可查的[注册处排课规则](https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/)与[期末考试政策](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/final-exam-scheduling/)整理。仅适用于相应类型的申请。既有班表不说明教室归属、完整部门申请分母或审批结果。

- `slot(days,start,end)` 保留原钟点，把学生信息系统的 :29、:59 结束标签按校方说明恢复到下一半点或整点。预约按公布的起点开始，教学通常晚 10 分钟，前一堂不能借用。考试或其他准确截止时刻不作这个转换。`transfer("09:59","10:00")` 中两段预约间隔为 0，下一课通常有 10 分钟转场和准备。没有核到楼间官方逐对步行耗时，传入 `walk_minutes`、`setup_minutes` 仅作情景计算。
- `patterns("MWF")` 得 38 个普通时段，`patterns("TR")` 得 45 个。T 为周二，R 为周四。表中 Tu/Th Only 专属列在单日情形下默认不开放，`include_single_day_review=True` 可另看待核候选。通用教室须在标准表内，非标准时段需要部门控制空间。`meeting_audit()` 核对 [P67](BERKELEY_GATEWAY.md) 的 1,140 条实体时段，其中 950 条落在表内，66 条涉及单日歧义，124 条未在通用表内。无法由此断言违规。
- `priority(rows, prior_enrolled_minutes=…)` 只接受一个完整院系或部门组的优先申请清单。以申请班数分别计算主班和次级班 70% 高峰比例，不按课时数。总请求至多 5 项时这一比例豁免。总周时数限制仍由上一对应学期至少 1 人登记的通用教室课时加 10% 得出。对表格与文字不一致的高峰项保留未知。后续申请阶段不套用上述优先期总时数限制。
- `request(...)` 检查 15 周标准学期的常规授课、已批组件与周时长。98、198 课程不能参加优先排教室，98BC 等后缀不自动触发此限制。DeCal 课程不能用主动学习教室。`transfer_request(...)` 只识别同一部门或部门组内的整套星期、钟点、教室转让。改变其中任一项须走普通申请。其他限制继续有效。`deadlines()` 从 8 月 26 日开课及第一周按首次周末截断的规则推算出普通申请至 9 月 4 日、调换至 9 月 11 日、结果通知至 9 月 18 日，均为推算值。
- `room_exception(limit,teaching_seats)` 的第二项必须是教学座位数，不能直接用建筑最大人数或活动预约容量。录播课程可按需走书面例外审批，需有避免拥挤的安排。例外本身不提高实体出席上限，附加教室也没有保障。
- `exam_change()` 记录改授课时间可能影响考试分组、部分经济学等课程有共同考试组。个别考试冲突可申请另日补考，由教师裁定。不得把每场考试作为学生可自由变更的时段。新增或取消整门课程的期末考试另参 COCI 2.1.3.2。已知具体考试另见 [P65](BERKELEY_EXAMS.md)。

运行 `python -B -m university.policies.berkeley_booking` 与 `python -B -m pytest -q university/policies/test_berkeley_booking.py`。
