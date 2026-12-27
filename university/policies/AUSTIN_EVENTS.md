# P95 · UT Austin 秋季校级讲座与额外周末课

2026-12-26 查阅的[项目页](https://undergraduates.utexas.edu/first-year-experience/herbert-family-university-lecture-series)仍把秋季信息标为待公布。因此只按 **2026 秋当期各课大纲** 记录活动，未将其写入全校硬课历。时刻为当地时间。本批 18 个号有可计算的晚间要求，另 17 个号单列核查。尚未覆盖所有 UGS 班级。

## 同一场活动只登记一次

[68635 等的大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17413167/)第 2、7、8 页与 [69010 等的大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17375543/)第 8 页列出 9 月 29、30 日 Hogg Memorial Auditorium 每晚 17:30–18:30 或 19:30–20:30。每晚两场为同晚讲座的重复场。`series()` 列出四个共享时段。`requirements()` 只给需要至少选一场的注册号分配备选事件键，附对应文件和页码。不对所有人同时占四场，不把相同活动按课程重复计容量。

[67605](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17384310/) 第 2、6 页限定 9 月 29 日，并明确当日常规课停上。[67980、67985](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17369068/) 第 1、4、9 页要求 9 月 25 日 17–21 时、26 日 08:30–18 时另参加周末课，9 月 25 日的原讨论课取消。两段是活动窗口，未把休息时间计入授课，也未推测场地。另有若干大纲可看录像、可选其他活动或内部日期不一致。`review()` 单列这些例子，含 [67315 所链文件](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17373493/)标题号 66740 不一致的情形。所有号只证明当期文件的排课信息。

[场地预订页](https://universityunions.utexas.edu/reserve/event-spaces)列 1,007 人，[学生事务场地表](https://studentlife.utexas.edu/so/find-a-space.php) HMA 主条目列 1,000 人，其中列出固定座位 634 加 363 等于 997。`venue()` 保留不同口径，活动当晚实际开放数、分给指定课程的席位和无障碍座位均未取得。不得按任一口径当作已分配席位。

## 复核和使用

```python
from university.policies import austin, austin_hb, austin_events as events
rows = austin.sections("ut82-fall.jsonl")
docs = austin_hb.sections("ut87-hb.jsonl")
events.verify(rows, docs)
basket = [r for r in rows if r["unique"] in {"68985", "54920"}]
options = list(events.screen(basket))
```

[68985](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17401374/) 的周三主课到 18 时，与 9 月 30 日早场交叉半小时。[CS 312](AUSTIN_CS312.md) 当日考试 18:30–20:30 与晚场重叠，且与早场无间隔。该例只有 29 日两场未发现上述时钟冲突；尚未核通勤、其他课或资格。

`screen` 接收未移除常规课的个人候选组合，内部先调用 `overlay`。自行建模时，需同时使用 `overlay(rows)` 更新常规课日期、`extra_events()` 追加周末两段、`requirements()` 对应 `series()` 建联选。不要只移除原课，也不要对已移除的版本重复操作。设置 `WFLA_AUSTIN_PRINT` 与 `WFLA_AUSTIN_HB` 后可用 `python -m pytest -q university/policies/test_austin_events.py` 复核。
