# 伯克利 CS 61C 与 EE 105 登记、出勤及机考

2026 年 12 月 26 日核对 2026 年秋季 [CS 61C](https://classes.berkeley.edu/content/2026-fall-compsci-61c-001-lec-001) 和 [EE 105](https://classes.berkeley.edu/content/2026-fall-eleng-105-001-lec-001) 的 46 个登记班。两个主班各自关联 37、7 个班号，关联面板另与每个班的登记页比对。44 条带时刻的记录与原 EECS 教学表的课号、班号、组件、星期、时刻、房间和学分一致。保留原先匿名键。CS 61C 的 999 和 999A（29607、29608）直页只有日期，面板不列时刻。两者均未取得与 EE 64 同等明确的登记指令，不凭相似编号自动套用。

## 登记数字为什么不能直接当教学限额

CS 61C 主班 29121 登记限额 560。[Gateway 1210 公开预约资料](https://cdss.berkeley.edu/reserve-space) 列 252 座。[当期院系说明](https://www2.eecs.berkeley.edu/Courses/CS61C/) 允许带时间冲突登记，有录播和备选期末，内部项目许可名额不对外。没有得到超额到场许可。另一个超出名义座数的班级为 29142，登记上限 33，对应 Gateway B1015 的 30 座。

[秋季课程政策](https://cs61c.org/fa26/policies/) 指出讲授时长为 50 分钟。19 个有时刻的讨论班只见周一和周二，课程政策另提周三。缺少可靠班号对照，不编造周三班次。实体讨论第 2、3 周可旁听，第 4 周起只对已登记参加的对应小班记出勤，满足 10 次可得完整的讨论分。另设视频讨论，无同步会面要求。16 个实验班中，13 个登记上限为 0，3 个为 1。教学政策允许参加任一实验时段或异步完成，个人独立提交。上限相加得 3 并不等于可参与人数。

[课程日程](https://cs61c.org/fa26/) 中核到 11 月 23 日为止的 37 个讲授编号和日期。只用已公开索引中的日期标签。校方课程站的自动访问规则页返回 403 后停止直接采集，不把后续日期视为已核实。[当周通知](https://cs61c.org/fa26/?ytplid=PLnvUoC1Ghb7wQo0yy_mV_0cAabtbhk6gm) 另列 11 月 25、27 日无讲授。日历中的日期记录不能证明当天已实际举行。

[EE 105 课程说明](https://www2.eecs.berkeley.edu/Courses/EE105/) 指出首两轮面向 ECE、EECS、CS 和其他工学院专业，调整期才开放剩余名额，内部许可名额另列。[目录](https://undergraduate.catalog.berkeley.edu/courses/1062821) 要求 ELENG 66 及 ELENG 64。EE 105 的四个 Cory 125 实验班各列上限 28。与[上一批 EE 64](BERKELEY_ENGINEERING.md) 周时刻完全重合的两对班号在两边登记期限及教学日历内分别有 13、14 个候选重合日。仍无同室许可或工位分配确认。44 班中 39 个有名义座数，其余为这四个实验和 [Wheeler 120](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-120)，其标准容量 45 大于最大容量 40，两值并列且不选用。

## 表 45 选项 3 的课堂时刻

固定包括[共同三门课](BERKELEY_JOINT_COURSES.md)和 CS 61C 讲授，每人选一个讨论形式和一个实验形式。3 × 20 × 17 共 1,020 组中，490 组在候选教学日内无表定课堂重叠。包括 429 组实体讨论与实验、33 组实体讨论与异步实验、26 组视频讨论与实体实验、2 组视频讨论与异步实验。零上限标记保留，不删去实际教学选择。计数未核验班级授予、出勤周次变化、真实席位、学生、交通和考试。视频讨论和异步实验仍有课业负担，替代形式不计作新班次、额外容量或无条件可选资源。

## 预约考试和固定考试

[课程考试页](https://cs61c.org/fa26/exam/) 单列 Quest、两段期中及各自可选重考，共六个预约窗。正式场各 50 分钟，提前 10 分钟报到。重考时长只标为设施标准。开放预约的具体时间与可考试的日期范围分开。预约窗口不展开成固定全天占用，11 月 9–13 日窗口含 11 月 11 日假日，不能从窗口推定当天营业。

[秋季机考中心简介](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf) 列工作日 10:00–18:00。[Moffitt 175](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/cbtf-location-175-moffitt) 有 72 个常规位和 16 个减少干扰的专用位。[教学人员指南](https://rtl.berkeley.edu/services-programs/computer-based-testing-facility-cbtf/instructors) 说明共用、预约及标准时长。单项测验若假设 560 个常规需求，至少相当于 8 批 72 座服务，向上取整。未加专用位，也未核准 560 人实际到考或可用场次数。

CS 61C 正常期末排在 12 月 14 日 11:30–14:30，三个考场未列个人分配。不可避免的冲突可申请当日 14:30 开始的备选场，结束时刻和批准情况未知。EE 105 的 12 月 18 日 08:00–11:00 期末与 MATSCI 102 的考试重合，不能将两班共修当作无条件可用路径。

## 重放与接口

```sh
python -B -m university.policies.berkeley_machine_structures
python -B -m pytest -q university/policies/test_berkeley_machine_structures.py
```

- `registration()` 含 46 个班号，`meetings()` 只取新增核验的 44 个有时刻的班。`enhanced()` 逐班衔接前次 1,286 条会议记录，不重复添加。`rules()` 保存正式先修、学分与学时摘要。`instruction()`、`dated_lectures()` 和 `no_lecture()` 分列到课、讲授标签和明确停课证据。
- `table45_candidates()` 保留所有时刻冲突和限额为零的班号。`cory_overlaps()` 追加两次来源交集，不自动开放并用。`finals()` 只给本批两个固定期末，`alternate_final()`、`windows()`、`cbtf()` 和 `regular_seat_bound(n)` 单列非固定约束。
- `berkeley-machine-structures.json` 保留公开最小记录、链接和摘要。`verify_hours_local(html_bytes)` 可在持有校方公开介绍页面副本时检查秋季时段表格和响应摘要。未读取登录系统、预约记录、个人需求或名单。
