# P99 · 同一课程的三个听课时段

UT Austin，2026 秋。2026-12-26 核对 P82 的 18 个 BIO 311C 注册号和 P87 的三条大纲链接。校方 [11 时组](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17384941/)、[12 时组](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17807389/)、[14 时组](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17807404/) 载有同一文件，SHA-256 见 `austin_bio_flex.FILE`。依据第 2–3 页的课堂、讨论、测验及考试条款，分别保留登记时间和听课时间。

| 登记讲课起点 | 注册号 | 期末时段 |
|---|---|---|
| 11:00 | 51545、51550、51555、51560、51565、51570 | 12 月 11 日 08:00–10:00 |
| 12:00 | 51595、51600、51605、51610、51615、51620 | 12 月 12 日 15:30–17:30 |
| 14:00 | 51685、51690、51695、51700、51705、51710 | 12 月 11 日 15:30–17:30 |

- 三组均为一三五 GSB 2.124，原课表中首组件教师标记一致。平日可按需改听另一时段。讨论课可不参加，参加时仍应到所登记的小班。
- 9 月 14 日、10 月 12 日及 11 月 9 日的课内考试按本组时刻和指定座位。经批准的缺考在同周另安排，未公布确切时间。期末也按本组参加，未据此确定考试教室。
- 10 次周五测验可在三场中择一参加。14 个校历周五是候选日期，不能给其中任意 10 次设必到。42 个校历日是按印刷课表展开的名义日期，未核实各日实际出勤。
- 每名注册者有 39 × 3 + 3 条按日听课候选。转听可能增加接收场次的资源压力。没有注册冲突豁免、临时席位余量或变更注册班号的证据。硬性注册审计须保留原时段。这 18 个期末号与 P92 不重叠。

```python
from university.policies import austin_bio_flex as bio

reg = bio.registration("51545")
busy = [dict(date="2026-09-16", start="11:00", end="12:00")]
other = [x for x in bio.screen("51545", busy)
         if x["date"] == "2026-09-16" and x["clock_clear"]]
delta = list(bio.daily_load_delta([("51545", {"2026-09-16": "12:00"})]))
```

`screen` 只检查传入的其他活动的当地半开时段。输入预先按日展开，排除正在评估的这节讲课，未知事件需单列。`daily_load_delta` 每个注册者一份变化提案，日内总量守恒，禁止改变期中场次。`verify(rows, docs)` 用 P82 和 P87 两份本地投影核对三组及链接。运行 `python -m pytest -q university/policies/test_austin_bio_flex.py`，设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 可启用原表核对。
