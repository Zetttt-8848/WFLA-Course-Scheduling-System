# P98 · UT Austin 秋季 UGS 调时、停课和外出地点

2026-12-26 依据 [2026 秋课程文件索引](AUSTIN_HB.md) 核对印刷表，提取涉及 37 个注册号的差异。`omissions()` 为逐号逐日、逐组件的**常规课停上**证据，共 68 行，其中主课 42、第二组件 26。已排除全校假日。同一主课可能对应多个号，68 行不能直接当作 68 个房间被释放。个别停课日仍有自主任务。文件链接和页码均随行返回。

## 有证据的当期差异

| 号码 | 当期文件所见 | 取用限制 |
|---|---|---|
| [67480](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17386645/)第 1–2 页 | 周一三 08:30–10:00，GDC 2.502。9 月 23、30 日及 10 月 21 日另有集合点 | 后两处未核可联排房号。10 月 21 日须提前五分钟 |
| [67535](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17401178/)第 1、5 页 | 周一三 11–12 时，RLP 4.102。周五小组项目另行安排 | 不按周五固定到场，不代表无工作量。10 月 14 日需提前至 10:50 集合 |
| [67565](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17724607/)第 1、3 页 | 周二四 11:00–12:30，10 月 8 日与另一班在 MEZ 1.306 | 未将单日地点套用到全学期 |
| [67700 等六号](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17361755/)第 1–2、10–12 页 | 周一三 4–5 时，周五讨论。按下午情景取 16–17 时 | 文件未给主课地点或上午下午，移时分支清空主课房号。12 页把同一周重复列出且活动不同，未据此删 11 月 30 日至 12 月 4 日 |
| [69000、69005](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17370884/)第 1、9–11 页 | 周一三 09:00–09:50，BUR 112，周五两个讨论均 50 分钟 | 假设教室占用到整点。按日历剔除另外六次主课和一次讨论，不推断其他课均为固定面授 |

另核 [67385](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17371293/)、[67525](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17364072/)、[68050 等](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17370572/)、[68095 等](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17361525/)、[68290 等](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17374774/)与[69010 等](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17375543/)的日历停课说明。只对明确落在原组件内的日期处理。未按公告取消行为释放教师和教室，也未擅自加入补课日。

## 接入

```python
from university.policies import austin, austin_hb, austin_exceptions as ex
rows = austin.sections("ut82-fall.jsonl")
docs = austin_hb.sections("ut87-hb.jsonl")
edited = ex.overlay(rows, docs, clocks="syllabus")
dated = list(ex.dated(next(r for r in edited if r["unique"] == "67480")))
```

`clocks="print"` 只按印刷时刻去掉 68 行常规课。`clocks="syllabus"` 再按大纲改 11 个号，7 个因无对应地点留下空值。使用地点必须展开 `dated(row)`，因为会覆盖五次单日例外；`student_start` 含提前集合，`start` 仍为原教学时段。若另作学生通勤、房间或上限分析，不能将外出集合点或未核地点当作可分配教室。加开活动另看 [P95](AUSTIN_EVENTS.md) 与 [P97](AUSTIN_UGS_DATES.md)。

设置 `WFLA_AUSTIN_PRINT` 及 `WFLA_AUSTIN_HB` 后可运行 `python -m pytest -q university/policies/test_austin_exceptions.py`。
