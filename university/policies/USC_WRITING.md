# USC 写作课逐班日期 · 2026 秋

对[秋季写作课表](https://classes.usc.edu/term/20263/catalogue/program/WRIT/school/DRNS)的 287 个班号逐一读取 View More。每个班号都有明确周内起止，只有 277 个可与[注册处 9 月版 session 表](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf)按 001 代码和九个日期字段一致对应。其余 10 个班号保留面板日期，不能默认为 001 或洛杉矶主校区。

| 课号 | session | 班号数 | 表列分母和 | 课程起止 | 加课截止 | 考试期 |
|---|---|---:|---:|---|---|---|
| WRIT 150 | 001 | 154 | 2,002 | 8 月 24 日至 12 月 4 日 | 9 月 11 日 | 12 月 9–16 日 |
| WRIT 150 | 592 | 8 | 118 | 8 月 24 日至 12 月 4 日 | 9 月 11 日 | 12 月 9–16 日 |
| WRIT 340 | 001 | 123 | 2,240 | 8 月 24 日至 12 月 4 日 | 9 月 11 日 | 12 月 9–16 日 |
| WRIT 340 | 902 | 2 | 25 | 8 月 2 日至 12 月 4 日 | 8 月 26 日 | 12 月 4 日 |

* 592 对应 64976、64977、64983、64987、64989、64993、64994、64999。日历端点即使与 001 相同，独立代码仍然保留。
* 902 对应 66822、66832。8 月 2 日是面板所列 session 起点，不能据此断言每班当天开讲。无 W 退课截止 9 月 25 日，带 W 退课截止 11 月 10 日。
* 证据范围限于日期和公布时刻。WRIT 340 所附 130、150 的课程链接没有给出完整的先修、免修或替代逻辑。所有班的 syllabus 区在观察时均显示获取错误。资格、申请范围以及 66820 分母冲突见[专项说明](USC_FOCUS.md)。没有核实教室、个人资格和剩余名额，分母不可换算为实际可注册供给。

按[面板方法](USC_DIALOGS.md)附加日期，原始课表保持不变。可通过 `usc_dialogs.observations("writing")` 逐班取值。 `usc_dialogs.meetings("writing")` 为 001 提供校历日期投影，另外两个代码留空。

```text
python -m university.policies.usc_dialogs --batch writing
python -m pytest university/policies/test_usc_writing.py -q
```
