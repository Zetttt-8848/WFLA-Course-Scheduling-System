# USC 秋季 2026 · 63 个班号日期

按[逐班日期方法](USC_DIALOGS.md)复核 [ENGR 102](https://classes.usc.edu/term/20263/catalogue/program/ENGR/school/ENGV) 的 20 个、[MATH 125](https://classes.usc.edu/term/20263/catalogue/program/MATH/school/DRNS) 的 35 个及 [EE 109](https://classes.usc.edu/term/20263/catalogue/program/EE/school/ENGV) 的 8 个班号。63 个均为 001，授课范围 8 月 24 日至 12 月 4 日。9 项同名日期逐班与[注册处 PDF](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf)一致。加课与 P/NP 均截止 9 月 11 日，P/NP 仅以面板为证。

62 个班号时刻完整。ENGR 102 的 28645 虽有起止日期仍无时刻。MATH 125 的课号链接指向 MATH 108，先修、替代和免修条件需要[单独查验](USC_FOCUS.md)。61 个 syllabus 区显示获取失败，另 2 个未观察到链接。无论页面如何呈现，均不表示该课程没有大纲。

[EE 109](USC_CASES.md) 的 30997 可投影到 15 个周二晚上，合计 1,650 分钟。[课程大纲](https://bytes.usc.edu/files/ee109/documents/EE109_Syllabus.pdf)限定只用两次，按两次预留计 220 分钟，另有[小测](https://bytes.usc.edu/ee109/quiz-info.html)与[期中](https://bytes.usc.edu/ee109/mt-info.html)公告合计 175 分钟。三个数字分别表示常规日历投影、指定两次预留和文档考试时长，均不代表出勤或学生专注结果。该特殊规则不能套到其他课程。

```text
python -m university.policies.usc_dialogs --batch core
python -m pytest university/policies/test_usc_core.py -q
```

离线接口为 `usc_dialogs.observations("core")` 和 `usc_dialogs.meetings("core")`。未读取身份、课室登录页、学生个人记录或授权状态。
