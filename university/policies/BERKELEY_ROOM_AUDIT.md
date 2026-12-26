# 伯克利两个教室及经济课历史改时方案复核

2026 年 12 月 26 日复查秋季常规教学时段。Wheeler 150 有 15 个已观察班号，Valley Life Sciences 2060 有 3 个。所有结果只证明所列的正向占用记录。公开[排课操作说明](https://registrar.berkeley.edu/sites/default/files/pdf/CS_Room_Assignment_Checklist.pdf#page=4) 指向需校内认证的 25Live，本批没有登录，也没有取得两室可证明完整的公开日程。未命中的时间仍可能有课程、考试、维修、活动、临时借用或预留。

## 比已有班表多确认的三项占用

| 房间 | 日期模式及占用时段 | 来源 |
| --- | --- | --- |
| Wheeler 150 | 周二、四 12:30–14:00 | [DATA C100 主班 20882](https://classes.berkeley.edu/content/2026-fall-data-c100-001-lec-001) |
| Wheeler 150 | 周二、四 17:00–18:30 | [MATH 51 讨论班 27459](https://classes.berkeley.edu/content/2026-fall-math-51-203-dis-203) |
| Valley Life Sciences 2060 | 周一 12:00–13:00 | [MCELLBI 32L 主班 22473](https://classes.berkeley.edu/content/2026-fall-mcellbi-32l-001-lec-001) |

MATH 51 的 [002 主班](https://classes.berkeley.edu/content/2026-fall-math-51-002-lec-002) 关联上述 203 讨论。[当季课程说明](https://math.berkeley.edu/~apaulin/51%20%28Fall%202026%29.html) 也列相同时段的 Wheeler Auditorium 开放讨论实验。学生可自愿参加，出席不计分，教学安排仍占用场地。不能由可选出席推出可将教室转给其他课。

共另核 22 个登记直页，7 个主班面板下 74 个关联记录按目标房间筛查。直页中 8 个列出两间目标教室，14 个当前在别处。检索摘要曾含目标教室字样，可能是旧地点、考试或邻近条目，不追认旧地点或搬迁。与 [CS 和工程教学表](BERKELEY_MACHINE_STRUCTURES.md) 及[公开经济学班号核查](../census/faculty_detail/extension/berkeley_econ_current.md) 合并时按实际班号比对，避免重复。公开日期范围与候选教学日分开。登记结束时刻和排课占室结束时刻相差的末分钟遵循[既有时刻处理](BERKELEY_BOOKING.md)。

## 11 项历史时段的当季约束

以[经济系历史时段及考试分组](../census/faculty_detail/extension/berkeley_econ_finals.md) 为母表，在保留 2026 年秋季原教室的条件下筛查。所列冲突仅含每周占用及同课讨论，未表示全校排课结果。

| 课号 | 历史起点 | 其他班占同室 | 本课讨论时刻重叠 | 按秋季指南推得的期末组 |
| --- | --- | --- | --- | --- |
| ECON 101A | 周一 15:00 | 未观察到 | 未观察到 | 8 |
| ECON 101A | 周一 16:00 | 未观察到 | 未观察到 | 13 |
| ECON 101A | 周五 14:00 | 32398 从 15:00 起 | 未观察到 | 15 |
| ECON 101A | 周二、四 09:30 | 未观察到 | 未观察到 | 7 |
| ECON 101A | 周二、四 11:00 | 未观察到 | 21875 | 9 |
| ECON 101A | 周二、四 17:00 | 未观察到 | 未观察到 | 14 |
| ECON 140 | 周二、四 09:30 | 27288 | 24315、26201 | 3 |
| ECON 140 | 周二、四 11:00 | 未观察到 | 26200 | 3 |
| ECON 140 | 周二、四 14:00 | 22302 | 21854、24313、26199 | 3 |
| ECON 140 | 周二、四 15:30 | 26344 | 21869 | 3 |
| ECON 140 | 周二、四 17:00 | 27459 | 未观察到 | 3 |

[注册处说明](https://www.registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/final-exam-scheduling/)规定周一、三、五子集同用 MWF 开始时间规则，周二、四亦然。部分课程按共同考试组处理。ECON 140 的共同组 3 在这些试算中保持不变，12 月 14 日 15:00–18:00。[ECON 101A 当季主班](https://classes.berkeley.edu/content/2026-fall-econ-101a-001-lec-001) 现排 12 月 18 日 15:00–18:00。改课后是否更换考场、考试组或获批，必须另行核验。`moves()` 将现有正式考试和理论分组分开。

## 教学团队缺口

[经济系公开课表](https://econ.berkeley.edu/courses/courses?term_reference=29&page=0) 连续四页共 344 行，非人员字段逐行核对已有院系快照。临时在内存中比较完整非空授课署名单元格，使用 Unicode 规范化、大小写折叠和空白合并。101A 的 21868 仅与自身同值。140 的 21852 另与 13615、18347 两个独立研究条目同值，二者没有公开上课时刻。比较结果不能证明特定个人身份，也无法排除跨院系授课、别名、多人合署或临时安排。101A 的 4 个讨论和 140 的 17 个讨论署名均为空，不能由此判断助教可用。

`verify_staff_local(raw_pages)` 可对依法持有的四个公开页面按页序在内存重核。存档仅有班号关联、缺口数量、整页响应摘要、抓取时间和公共链接，未保存个人署名、个人散列或联系方式。

## 离线使用

```sh
python -B -m university.policies.berkeley_room_audit
python -B -m pytest -q university/policies/test_berkeley_room_audit.py
```

`meetings()` 使用从午夜起算的分钟，`end` 记录原表，`room_end` 为半开区间右端。`conflicts(room, days, start, end)` 只返回已观察的相交记录。`target_checks()`、`math51_lab()`、`staff()` 和 `moves()` 各自保留证据链接、缺口和条件状态。无登录访问、未操作实际课程或预约系统。
