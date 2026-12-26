# P91 · UT Austin 2026 秋微积分与 UGS 联选

2026 年 12 月 26 日用四份当期公开大纲、[P82 印刷版](AUSTIN_PRINT.md)、[P87 课程索引](AUSTIN_HB.md) 和 TIP 项目说明相互核对。文件摘要在 `austin_tip.HASHES`，可用 `verify_directory` 复核本地合法副本。

## 实际适用范围

- [58750、58755 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17403578/)第 1 页要求同修指定题名的 UGS 303。[58760、58765 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415943/)与[58770、58775 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17415946/)的第 1 页列出各自号码，第 2 页均先说明同题课程配套再要求同修 UGS 303。因此按题名匹配的研究口径覆盖印刷版第 299 页组 6303 全六号，并非沿用组内相邻班的政策。[UGS 303 大纲](https://utdirect.utexas.edu/apps/student/coursedocs/courses/nlogon/download/17383736/)第 1 页列出 67955、67960。
- 根据印刷版第 351 页，两个 UGS 号均限本校第一年且为 TIP Scholars 的学生。文件未提供特定小班之间的一对一表，未单独证实反向要求。若选上述一个数学号，按题名联选情景至少须从 67955 和 67960 选一。仅约束为“任意 UGS 303”会得到较宽松的口径。满足联选仍不代表获得席位。
- 逐一核对 12 个时刻组合，58770 的讨论课与两个 UGS 主课均在周一、三 10 时开始。数学大纲给出 PAR 203 至 10:50，印刷时段至 11 时；UGS 在 ECJ 1.214 至 11 时。投影出现 28 个冲突日。保留为审查对象，未断言校方取消该班。其余四个数学号的考试不能套用下述前两号的考表。尤其后两份数学大纲第 4 页写 12 月 12 日周五，2026 年该日实为周六。
- 数学大纲第 4 页将 9 月 25 日、10 月 30 日和 11 月 20 日三次期中分为 10–11 时个人和 11–12 时小组两段。10–11 时恰好覆盖配套 UGS 的周五主课，11–12 时覆盖数学主课。平时两课相邻且都在 ECJ 1.214。学校未在这两份文件中同时明确当天替代关系、考试房间和合用许可。计为待复核，切勿自动取消试卷或叠加两份新教室占用。数学期末为 12 月 11 日 08–10 时。第 5 页教学支持时段未算成必到课。

## 尚需核对的资格

[TIP 项目说明](https://tip.cns.utexas.edu/)采用邀请制。[课程组页面](https://tip.cns.utexas.edu/linked-restricted-reserved-courses)指出微积分与该 UGS 组合供 UTMA 55–69 分学生选择，须配合顾问给定的课程组。该页未明确年度。首学期还需指定的 NSC 108 与专业科学课，印刷版第 263 页组 5724 共有 17 个同题 NSC 108 号，每个 1 学分。该页专业对应表没有明确列出神经科学，不能据此认定是否符合该专业特定安排，也不能将额外学分悄悄计入原 17 学分方案。

[新生说明](https://tip.cns.utexas.edu/new-student-orientation)另给出一般微积分门槛 70 分，且实际课程组编号在个人指导时提供。55–69 与 70 的差异需要项目方确认，不能自动认定豁免、拒绝或把 17 个 NSC 108 号全部视为可选。资格门槛、招收上限、座位和组内授权均须另核。

```python
from university.policies import austin, austin_hb, austin_tip as tip
rows = austin.sections("ut82-fall.jsonl")
docs = austin_hb.sections("ut87-hb.jsonl")
tip.verify(rows, docs)
assert tip.missing_corequisite(["58755", "67950"]) == ["58755"]
assert tip.missing_corequisite(["58755", "67955"]) == []
lectures = list(tip.overlaps(next(r for r in rows if r["unique"] == "67955")))
```

`requirements()` 输出六个单向必要条件，`paired_overlaps(rows)` 核查与 UGS 的常规授课重叠。`exams()` 仅针对 58750、58755只发出一份共享事件清单，`overlaps` 按来源组件日期求半开区间重叠，保留配套、本人课程和其他课程三类。`seminars(rows)` 仅筛选印刷组。设置 `WFLA_AUSTIN_PRINT` 和 `WFLA_AUSTIN_HB` 后，执行 `python -m pytest -q university/policies/test_austin_tip.py` 可同时复核两表。
