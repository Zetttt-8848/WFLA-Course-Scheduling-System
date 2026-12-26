# Brown 秋季计算机入门课的实验组和助教工时

## 同期证据

[CSCI 0111](https://cs111-docs.cs.brown.edu/s/syllabus-f26) 和 [CSCI 0111E](https://cs.brown.edu/courses/csci0111e/fall26/resources/syllabus.html) 的 2026 秋大纲均规定每周面授实验 1 次，每次 120 分钟。描述组规模 18–24 名学生、2 名 TA。两位 TA 都全程在场时，每组产生 240 助教人分钟。每人每周还预期听课 3 小时、实验 2 小时、课外 7–12 小时。讲授课表实际 MWF 每次 50 分钟，这里把 3 小时保留为教学大纲的负荷描述，不改写成实际接触时间。

| 课程标识 | CRN | 页面 Max Seats | 免罚实验缺席次数 | 申请临时换组 |
|---|---|---:|---:|---|
| CSCI0111 S01 | 13666 | 50 | 2 | 需提交申请，临近开课可能来不及处理 |
| CSCI0111-E | 16127 | 40 | 1 | 实验当周周二晚前提交 |

CRN、时段和页面容量来自[已冻结的系级表](../../../policies/BROWN.md)。两课同时上讲授，学生不能据此选两门。不可合并 CRN、容量或实验名额。两门课均提到 20 分钟内到场，还需实际参加练习。临时空间用尽时可被拒绝。缺席免罚未视作此人的席位释放。[0111E 实验日历](https://cs.brown.edu/courses/csci0111e/fall26/labs.html)列 11 周、21 个日期，不能当作 21 次必上实验，也不向 0111 借用日期。

[系级 UTA 项目](https://cs.brown.edu/courses/ta/)称每学期雇用超过 400 名本科生。[UTA 职责](https://cs.brown.edu/degrees/undergrad/jobs/uta/)给出每周不超过 10 小时，含实验、答疑、批改和其他工作。两份网页均未指定某一学期。400 是开区间端点，不能作为 Fall 2026 全系人头、两班可用人数或可排 4,000 小时。两份大纲没有写明每个实验组两人都只可由 UTA 担任。

## 条件计算

`scenario(50, 40)` 只假设这两个不同的组各自达到页面所示主班人数、两门课在同一周开实验、每组两人全程各由一位 UTA 承担。班额阶段未知。计算对分组采用 24 为上限的情景，并报告若 18 也视作硬下限会怎样。

- 50 人需要至少 3 组。2 组只能容纳 48 人，3 组均达 18 则需要 54 人。若坚持上下限，50 人没有恰好覆盖的分组。40 人允许两组 20。
- 只约束上限时，两门课在共同实验周合计 5 组、10 个 TA 班次、1,200 人分钟。若 0111E 每周都上 2 组，11 周合计 5,280 人分钟。未按周重复另一个课程。
- `other_minutes` 表示每位 UTA 每周另留多少分钟给其他任务，缺省 0 是宽松边界。设每门课有 g 组，q 为剩余分钟可完整带的组数。忽略时段时至少需 max(2, ceil(2g/q)) 位不同 UTA。若 q 为零且有课则无解。将 2g 个班次按组依次排成一串，按此人数循环派发，每组二人必不同，各自最多 q 班。此构造只证无时刻条件下的界。假设两门课的助教池互斥，零预留时最少 2+2 人，每人另留 360 分钟时最少 3+2 人。未核实两课是否共享助教、任何人是否有空、其他任务时间、真实名额或实际在读，均未据此报告通过率。

`rows()` 输出两门课程与同届时刻表的连接，`progress_rows()` 只报告三条原始参考。两种估算均为 `public_simulation`。测试独立枚举小实例的不同人配对，验证条件界。离线检查仅需项目核心依赖，重读须有 BeautifulSoup。HedgeDoc 页面可能改变动态内容，重读按选中的事实而非整个 HTTP 响应比较，并标出原始摘要变化。

```powershell
python -B -m university.census.faculty_detail.extension.brown_labs check
python -B -m university.census.faculty_detail.extension.brown_labs replay
python -B -m pytest -p no:cacheprovider -q university/census/faculty_detail/extension/test_brown_labs.py
```
