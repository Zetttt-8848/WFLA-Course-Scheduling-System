# Berkeley EECS 2026 秋联选、候补与课堂时间

本批于 2026-12-26 逐页核对[课程显示条目](BERKELEY_JOINT.md)下的当季 Class Notes，并与[院系和 Class Search 班表](BERKELEY_SPACE.md)联结。`rules()` 保留 42 门的部分明示条件和逐课 URL。仅有目录依据的先修条件单列为 `catalog_prerequisites`。缺字段不能解作允许。`prerequisites` 的外层各组需全部满足，内层为替代选项。不自动核发选课许可、跨项目身份、学分等价、考试安排或免修。

- [EECS 151](https://www2.eecs.berkeley.edu/Courses/EECS151/) 要求先候补讲授和 999 讨论，确认实验班后在调整期办理讲授登记，讨论班由教学团队分配。[151LA](https://www2.eecs.berkeley.edu/Courses/EECS151LA/) 和 [151LB](https://www2.eecs.berkeley.edu/Courses/EECS151LB/) 反向要求同修讲授，已在以前学期修过讲授者例外。两者的前两阶段开放名单不同，目录对 ELENG 105 分别列作先修和建议。LB 文字也提到 251LA 候补，保留歧义。不能因[上层课号](https://www2.eecs.berkeley.edu/Courses/EECS251A/)同列就让本科学生占用研究生席位。
- [COMPSCI 180](https://www2.eecs.berkeley.edu/Courses/CS180/) 列出 61B、MATH 53 及四选一先修，并注明 C182 或 189 同修，授课方会在开课前复核。[C182](https://www2.eecs.berkeley.edu/Courses/CSC182/) 仅在无需另考时允许时间冲突，授课录像无保证。[189](https://www2.eecs.berkeley.edu/Courses/CS189/) 明示不允许时间冲突。[170](https://www2.eecs.berkeley.edu/Courses/CS170/) 注明自 7 月 7 日起不再允许冲突，虽然提供录像。[161](https://www2.eecs.berkeley.edu/Courses/CS161/) 要求另一门能另排期末考试。这些条件不放宽本批的课堂出席检查。
- [EECS C106A](https://www2.eecs.berkeley.edu/Courses/EECSC106A/) 与 [ELENG 143](https://www2.eecs.berkeley.edu/Courses/EE143/) 分列分阶段专业开放条件、非工程学院限制。CS 身份与学院归属有交叉时须人工复核。143 还要求头两周完成培训，未取得具体安排。其物理先修原式存在简写，保留原码。[EECS 183](https://www2.eecs.berkeley.edu/Courses/EECS183/) 的最低成绩要求为三门中至少一门 A−，其中 CS 182 不擅自改写成 C182。

## 三个独立计数

1. `markers()` 只收录 16 个在所选当季说明中明确为教学团队后续分配的班号，保留初次操作是候补还是登记。所有其它 999 系列仍须复查。不把表面登记号作为已到课的小班。
2. `nominal_limits()` 按 15 个讲课主班和 19 个关联组件类别复查，按具体 CCN 去重求和，不重复计算同班多时段，也不加上 999。14 项有时刻的子班表面限额之和低于主班。例如 [ELENG 66](https://www2.eecs.berkeley.edu/Courses/EE66/) 讲课 325，7 个讨论共 337，4 个实验共 120。教学人员实际分配数量未知，这个差异不能证明资源不足。
3. `weekly_choices(root)` 将每类具体组件各选一个作为实验条件，不把所有组合视为获准。EECS 151 限本科课号，COMPSCI 180 假定同修课也选一个讨论班。按当地星期和显示起止时刻检查重叠。未核对各班教学日交集、转场、个人资格、余位或教师许可。仅 ELENG 66 与 EECS 183 的组合能核到所有组件的表面上限，真实到课容量都不明。

| 入口 | 组合 | 无周时刻重叠 |
| --- | ---: | ---: |
| ELENG 64 | 32 | 28 |
| ELENG 66 | 28 | 26 |
| ELENG 120 | 4 | 4 |
| EECS C106A | 30 | 26 |
| EECS 126 | 4 | 4 |
| EECS 127 | 7 | 7 |
| EECS 151 | 30 | 29 |
| EECS 183 | 4 | 4 |
| COMPSCI 180 | 192 | 150 |
| 合计 | 331 | 278 |

151 的唯一相交组合由 30128 讨论和 29815 实验在周五产生。180 配 C182 的 64 个组合周时刻均不相交，配 189 的 128 个有 86 个不相交。另有 8 个组合包含限额为零的 30476，按 `reported_zero_limit` 单独识别，不改写纯时刻结果。这些分母均为候选组合，未涉及真实申请人数。

## 周表之外

`supplements()` 并列 [ELENG 194](https://www2.eecs.berkeley.edu/Courses/EE194/) 和 [290-6](https://www2.eecs.berkeley.edu/Courses/EE290/) 说明。两者周五讲课表均为 14:00–15:59，备注写至 16:00，16:00–17:00 另有 BWRC 实验。未另造班号、房间或席位。`tentative()` 单列 [ELENG 375](https://www2.eecs.berkeley.edu/Courses/EE375/) 的七个暂定日，Cory 540AB，首端缺午别而只保留 17:00 候选。未改动原班号 29263 的未定时刻状态。

~~~sh
python -B -m university.policies.berkeley_enrollment
python -B -m pytest -q university/policies/test_berkeley_enrollment.py
~~~
