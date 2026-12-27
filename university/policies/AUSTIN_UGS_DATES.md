# P97 · UT Austin 2026 秋 UGS 303 上课方式与额外日期

2026-12-26 根据两份公开大纲复核 [P82](AUSTIN_PRINT.md) 与 [P87](AUSTIN_HB.md) 里的时刻。两种课程均有常规周表无法表达的要求。这里仅供约束审查，不推定出勤、免修或教室是否释放。

## 同一组九个讨论班

[注册号 68715 等的大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17363072/)第 1–4、6–7、10 页。八个号直接同链。68710 的自身链接为外部页面，另据该文件第 2 页列明的班号核对，默认不套用。九个讨论班的星期、起止和房号均与印刷版相符。

- 首周 8 月 25 或 27 日参加一次导入。两天均无逐场指定房间和时长，示例沿用印刷时段。个人只选一次，不代表另一场的房间可释放。
- 后续有 12 次周二面授，6 次周四录播，6 次周四写作及可选辅导，10 次周五讨论。讨论于 9 月 4 日开始，10 月 16 日无课，11 月 13 日结束。12 月 1、3、4 日留给任务或可能的补作，均未计为全员到场。第 1 页的 09:30–11:00 与第 3 页 09:30–10:20 有差异，按两种接触时长作情景，不把 10:20 视为教室可释放时间。
- 第 7 页写周二 11 月 2 日，实际是周一。`hold_both` 为保守冲突检查多留两个候选日中的另一日，不能将其当成双倍课时。`use_tuesday` 假设 11 月 3 日，`use_calendar_date` 假设 11 月 2 日。后者并无独立的周一房间预约证据。任何分支均须基于日期集判断，不能把 `days` 当全期周课表，也不能把出席情景当成注册系统放行的证明。

## 67885 的四次校内活动

[当期大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364429/)第 1、3–6 页。除了周一三课与周三晚间分段，还列出 9 月 25、10 月 23、11 月 15 和 12 月 5 日的校内活动。9–11 月每月至少参加两次相关活动，只有一次校内日程，其他活动的个人选择、具体日期和地点不作推断。未把 12 月那次折抵前几个月要求。缺席补作与常规课堂缺勤扣分另有规定，不能把两次普通缺课的计分规则变成免除 [CS 312 两次期中重叠](AUSTIN_CS312.md) 的排课许可。

```python
from university.policies import austin, austin_hb, austin_ugs_dates as modes
rows = austin.sections("ut82-fall.jsonl")
modes.verify(rows, austin_hb.sections("ut87-hb.jsonl"))
projected = modes.projections(rows, first="2026-08-25", november="hold_both", clock="hold_90")
events = list(modes.campus_events())
```

`calendar()` 保留各活动、原日期及冲突。`projections` 只处理上述导入、讲课与讨论组的候选学生出席。`contact_50` 是对未确定首周和冲突日同样套用短时段的敏感性分支。`campus_events()` 的活动须根据所选注册号另加，不在 `projections` 中自动插入。设置 `WFLA_AUSTIN_PRINT` 及 `WFLA_AUSTIN_HB` 后执行 `python -m pytest -q university/policies/test_austin_ugs_dates.py`。
