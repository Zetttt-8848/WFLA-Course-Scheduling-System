# Gateway 和 Wheeler 场地增量、CS 170 到课限制

2026-12-26 UTC。`berkeley_gateway.enhanced()` 在 [P66](BERKELEY_EXTENSION.md) 原字段之外增加 `space_supplement`、`combined_nominal_seats` 和 `inconsistent_nominal_seats`，可传入既有时段列表。旧字段保持原值，来源互异时合并列为空。`linked()` 只返回涉及这批教室的记录。

[CDSS 公开预约页](https://cdss.berkeley.edu/reserve-space) 的公开房间选择器同时发布房号、楼层与容量。只投影讲堂和教室的容量，未读取任何预约日历。另列的设施详情和政策页需要登录，未访问受限内容。若在允许的环境中保存了公开预约首页 HTML，可用 `compare_local(path)` 核对整页摘要与九项容量字段。两次独立读取的整页摘要与九项投影均相同。

| Gateway 房号 | 1210 | 1220 | B1012 | B1015 | B1016 | B1019 | B1022 | B1023 | B1026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 公开预约容量 | 252 | 150 | 43 | 30 | 73 | 68 | 72 | 40 | 34 |

[Wheeler 300 教室档案](https://classrooms.berkeley.edu/wheeler-300) 标 49 座，2024 年 8 月更新。ELENG 66 两个讨论班 29745、29746 的旧登记限额均为 48。[Cory 111/117 当期教学分配](https://esg.eecs.berkeley.edu/lab-assignment-fall-2026/) 明列 EE 66，未给 Cory 117 单室容量。该室四个对应实验班的旧登记限额各 30，不能由此还原空间上限。设备数也不作为可到场人数。

合计给 156 条时段记录增加空间参考，195 间中有 171 间可查某种名义上限。8 条记录的旧登记限额高于预约页容量。[学校的排课规定](https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/) 区分登记上限、教室座位与例外审批。预约容量和普通教学座位可能适用不同布置。这里保留两个数供复核，不能认定违规、人数超限或获批。历史登记量与当堂实际出席都没有纳入。

[CS 170 当期规则](https://cs170.org/policies/) 要求参加讲授，并有 4 次出席扣减豁免。第一周无讨论，讨论可任选且不强制到场，仍记录出席。登记环节是否要求选一个讨论班仍需独立处理。[实际活动表](https://cs170.org/discussions/) 列 6 项，`discussion_activities()` 按校内星期、开始钟点与场地找到 4 个候选班号。保留地点简称和终点差异。17 个登记讨论班中，B1026 的 29119、29134 限额均为 34，仅 29119 的周三 10 时在这份活动表出现。没有发现 29134 的活动行不能用来推断取消，亦不能把 34 登记名额当作实际可再安排的 34 人。

运行 `python -B -m university.policies.berkeley_gateway` 或 `python -B -m pytest -q university/policies/test_berkeley_gateway.py` 复核。
