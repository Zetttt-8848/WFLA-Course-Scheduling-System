# P93 · UT Austin 生物和微积分的场地、时刻变化

2026-12-26 按 [P82 印刷课表](AUSTIN_PRINT.md) 及 [P87 公开班号索引](AUSTIN_HB.md) 逐班核对 2026 秋学期大纲。本批提供 36 个不同注册号的差异，另有两个只能确认主课的新增号。保留 2 月版，供比较版本变化对选课时段与教室的影响。未从大纲推定新教师、可用席位、实际出勤或校方改动时间。本批与 [P88](AUSTIN_REVISIONS.md) 和 [P89](AUSTIN_CS312.md) 的改动键不重合。

| 注册号 | 差异 | 处理 |
|---|---|---|
| [51365–51390](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17371846/)、[51455–51480](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17807353/) | 12 个 BIO 311C 号从周一三五改为周一三 08:00–09:30 或 09:30–11:00，GSB 2.124 | 第 1 页逐号主课与第 3 页逐个讨论课相互核对。讨论课与印刷时地相同，主课按日历从 42 个候选日期改为 28 个 |
| [51485–51510](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17384463/) | BIO 311C 主课从 PAI 3.02 改指 GEA 105 | 第 1 页授课 10:00–10:50，保留印刷占用至 11:00。共同使用教学平台未当成合班 |
| [51770](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17376369/) | BIO 311C 周四 09:30 讨论课有 ETC 2.132 | 第 3 页按班号核对 |
| [58385、58390](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17375055/)、[58510、58515](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17365981/) | M 408C 主课分别改指 PMA 4.102、ECJ 1.202 | 第 1 页。前两号用标题简写和同一索引链接共同核验 |
| [58400](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415933/)、[58440](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415937/)、[58470](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17371830/) | M 408C 讨论课分别改指 UTC 1.104、CPE 2.212，补出 UTC 3.124 | 第 1 页逐号核验 |
| [51335–51360](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364335/)、[51575–51594](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17807384/) | BIO 311C 主课分别为周二四 12:30–14:00 WEL 1.308 与 15:30–17:00 WEL 1.316 | 第 1 页给出号码范围，限定在 P87 实际号。未重获讨论表，默认不改。51593、51594 只有新表，单列为不完整 |

上述范围只包括 P87 实际号码，不能对范围做整数填充。若用新主课叠加旧讨论，51580 和 51585 将在 14 个周四各出现一次内部重叠，分别为 15:30–16:30 与 16:30–17:00。该现象说明版本之间需要复核，不证明学校实际把学生排进冲突课。

```python
from university.policies import austin, austin_hb, austin_updates as rev
rows = austin.sections("ut82-fall.jsonl")
docs = austin_hb.sections("ut87-hb.jsonl")
updated = rev.overlay(rows, docs)
uncertain = rev.overlay(rows, docs, retain_unverified_discussions=True)
contradictions = [r for r in rev.review(rows, docs) if r["mixed_version_overlap"]]
```

`overlay` 是显式选择的情景，默认只改 26 个号。赋值前核对旧时地与公开索引，保留原打印版人员标识但不确认其后续有效性，不给缺人员的组件补名。两条新增记录只从 `additions()` 获取。`changes()` 输出含原值、改值、文档号和页码的全部差异。设置 `WFLA_AUSTIN_PRINT`、`WFLA_AUSTIN_HB` 后执行 `python -m pytest -q university/policies/test_austin_updates.py`，检验全组、日期和两处内部重叠。
