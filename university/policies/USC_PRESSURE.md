# USC 2026 秋季 · 工业工程与微积分的逐班核对

按[工业工程](https://classes.usc.edu/term/20263/catalogue/program/ISE/school/ENGV)和[数学](https://classes.usc.edu/term/20263/catalogue/program/MATH/school/DRNS)的 View More 面板核对 29 个独立班号。26 个于 12 月 20 日读取，39586、39587、39588 于 12 月 26 日读取。所有班号均为 001，9 项日期与[注册处](https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf)吻合，8 月 24 日至 12 月 4 日。开课时刻和分母沿用[原班表](USC_CAMPUS.md)在学期结束后的观察，面板仅追加日期。所有 syllabus 栏在读取时均出现获取错误。

| 课程 | 组件与原表班号或班数 | 表列分母 |
|---|---|---|
| ISE 315 | Lecture/Lab 31683，周一三 12:00–13:50 | 65 |
| ISE 370 | Lecture 31607，周二四 14:00–15:50。Lab 31637，周三 16:00–18:20 | 55、55 |
| ISE 382 | Lecture 31628，周一三 10:00–11:50。Discussion 31629，周五 09:30–10:50 | 40、40 |
| MATH 226 | 6 个周一三五 Lecture，12 个周二或周四 Discussion | 各类合计均为 298 |
| MATH 229 | 2 个周一三五 Lecture，4 个周二或周四 Discussion | 各类合计均为 98 |

31628 和 31629 也列于 TAC 383，重复 ID 只计一次。班表中能看到 ISE 225 和 MATH 126、127、129 等链接，未获完整的免修、先修或替代逻辑。两门数学课的[集中期末窗口](https://arr.usc.edu/final-exam-schedule/)同为 12 月 9 日 14:00–16:00，单独记录在 `usc_focus.exam_events()`。未将该窗口当作常规上课。

## 可复核的时刻阻塞

假设一名学生同时需要 ISE 315、ISE 382 和 MATH 226 或 229，组件按[学校多组件说明](https://academicprograms.usc.edu/wp-content/uploads/2025/08/AEA-Navigation-Guides-Course-Types.pdf)每种选一。先放宽到任意讲课都可搭配任意讨论。MATH 226 的 72 种、MATH 229 的 8 种全部撞课。按[校历](https://arr.usc.edu/registration-calendar/)投影的共同上课日可直接复核。

- 09:00 数学课与 ISE 382 讨论周五重合 20 分钟，例如 8 月 28 日的 39580 与 31629。
- 10:00 和 11:00 数学课与 ISE 382 讲课周一三重合。
- 12:00 和 13:00 数学课与 ISE 315 周一三重合。

任一课程移出该假设请求后，余下两门至少有一个不重叠组合。调整讨论配对或加席无法单独解决这组三课在公布时刻下的交叠。该推论要求保留原时刻及上述必到组件。未核个人资格、[系统联选](https://ask.usc.edu/s/article/000002229)、缺席豁免、临时调课、教师、地点、转场或实际余位。它仅描述一个假设请求，没有观测到受影响的人数。

## 离线复现

```python
from university.policies import usc_dialogs, usc_witnesses as w
rows = list(usc_dialogs.meetings("pressure"))
for choice in w.inspect(["ISE 315", "ISE 382", "MATH 229"]):
    print(choice["sections"], choice["overlaps"])
```

`inspect` 适合小规模逐组合复核。它将同一标签视为择一，Lecture/Lab 保持单个 ID。日期只使用 `calendar_dates`，细则见[面板方法](USC_DIALOGS.md)。`regular_overlap` 有非测验重合，`quiz_window_overlap` 只发现测验预留交叠，`unresolved` 尚有时刻或日期缺失，`no_listed_overlap` 仅表示未见交叠。每条选择另存未解班号和交叠明细。该方法不适用于要求同类型选多次的课程，不提供注册许可。

```text
python -m university.policies.usc_witnesses
python -m pytest university/policies/test_usc_pressure.py -q
```

重新查证时可用 `usc_detail_source.cjs` 的 `pressure` 参数，在新目录保存日期观察。`usc_witnesses.progress_rows()` 提供本批次实际复核日和独立版本，原 `usc_dialogs` 的默认进度模板沿用首版日期。
