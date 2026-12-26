# UT Austin · 化学课教室逐周交替 P85

[2026 秋注册处打印页](https://registrar.utexas.edu/schedules/269/print)的 [PDF](https://utexas.box.com/v/UT20269CSpdf) 在 CH 104M 与 CH 104N 的课程备注中明确写有 “location will alternate week to week”，并指定首日去班号所列教室。核验的是 [P82](AUSTIN_PRINT.md) 的同一版本。印刷原件不随仓库提供。

| 课号 | 班号数 | 第一处 | 第二处 | 同时段、互补首日地点的号对 |
|---|---:|---|---|---:|
| CH 104M | 150 | WEL 2.110 | WEL 5.130、5.132、5.134、5.136、5.146 之一 | 75 |
| CH 104N | 30 | WEL 3.134 | WEL 5.140 | 15 |

不同位置及交替要求是学校明文。`pairs(rows)` 列出的号对只表示同一课号、同一周时、同两处候选地点且首日相反，未指定学生必须同时注册。对应页码和组号来自 P82。CH 104M 的 75 个首日位于 WEL 2.110 的号另有同课联上字样，不提供对方具体班号。另 75 个首日在五楼。不能从相邻编号或地点相同推断助教或合用名额。

## 两种可复核的推算

`expand` 需要完整 P82 或 P83 投影，含这 180 个号。使用所得按日期的记录时，替换原 CH 104M/N 的每周地点，以免重复占用。单人登记仍只选择一个班号。展开后的 `date` 为当日，`dates` 沿用该班完整候选日期列表。

```python
from university.policies import austin, austin_rotation as rotation

rows = austin.sections("local-austin.jsonl")
by_week = list(rotation.expand(rows, basis="calendar_week"))
by_occurrence = list(rotation.expand(rows, basis="meeting_index"))
assert rotation.statistics(rows) == rotation.summary()
```

[校历](https://registrar.utexas.edu/calendars/26-27)给出一般教学周。以第一个可上课日为首日，`calendar_week` 计自然周奇偶，每过七日切换；`meeting_index` 按有课的课次切换。两种情景各 2,520 条候选记录，秋假后的 12 月 1–4 日共 180 条的地点相反。首周实验是否另有延期、假期是否照常推进轮换均未证实。两种情景下 WEL 2.110 都有 210 个日期时段同时对应 5 个化学班号。应另核联上与合计人数，不能把房间重复计作五间，也不能直接认定为五个独立教学事件违规。

```sh
python -m university.policies.austin_rotation --pdf fall2026.pdf --projection local-austin.jsonl
python -m pytest -q university/policies/test_austin_rotation.py
```

无印刷原件时省略 `--pdf` 即跳过 180 条备注复核。无明细时命令仅显示冻结统计。测试使用虚构编号校验相位，设置 `WFLA_AUSTIN_PRINT` 可再跑全量检查。
