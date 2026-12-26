# Berkeley · 本科课程组合与班次压力

## 登记人次如何进入联合排课

本阶段[登记](econ.json)在[经济系公开数](../census/faculty_detail/extension/berkeley_econ_current.md)和[逐班名额上界](../census/faculty_detail/extension/berkeley_econ_bounds.md)之后完成。200 个班号有时刻，其中 27 个讲授、173 个讨论。21 门课的关联讨论逐门对齐讲授登记。另 6 门只建模公开的讲授。5 个小组和 1 个独立学习班不在此投影。课号的本科标记不能确认每名登记者的本科身份。

对 5,431 个讲授登记人次和 4,507 个讨论登记人次，先保留各原班的数目，包括登记超过展示上限的情况。一个讲授及其关联讨论只构成一门课请求。讨论班原始标签只用于还原观测边际。按原分项生成的假设标签未经校验，不能拿来当已公布的可行排班。

[校方转学样表第二学期](https://econ.berkeley.edu/sites/default/files/2026-04/26-27%20Transfer%20Student%20Advising%20Handout.pdf#page=2)将中级经济理论与计量经济学排在同一栏。第一组选取 100A、101A、100B、101B，第二组为 140、141。使用[专业规则和样例核对](../census/faculty_detail/extension/berkeley_econ_paths.md)对应这两个位置。将两门组合投影到 2026 秋只用于测试，同学业进度不一定对应这一学期。没有按课号推断年级或补出学生所修的其他课。

| 计量登记参与同修的假设 | 两门请求人 | 一门请求人 | 模拟人数 | 讲授请求人次 |
|---|---:|---:|---:|---:|
| 0% | 0 | 5,431 | 5,431 | 5,431 |
| 50% | 303 | 4,825 | 5,128 | 5,431 |
| 100% | 606 | 4,219 | 4,825 | 5,431 |

按计量课程的登记数用最大余数法分配同修人数，逐行按理论课登记比例做第二次整数分配。组内按固定种子和匿名顺序散列排列，生成时不看钟点、结果或余位。未配对者仍留作单门请求。不得将同时选课的人数、实际总人数或个人资格解读为已确认。没有拿一次配班结果反推下一套名册。

## 资源和证据

- 对每套名册，冻结同一时间、教师、地点和公布上限。跨楼或转为线上按 0、10、15 分钟分别测试。按[预约政策](../policies/BERKELEY_BOOKING.md)还原系统结束标签，分开记录房间占用和课堂开始。未见起止日期时只作整个常规学期的压力假设，使用已核校历并剔除停课日。不能由这些假设保证考试和其他课程可行。
- [Wheeler 102 的校方教室库](https://classrooms.berkeley.edu/classroom-database/wheeler-0102)列 69，另一个[无障碍资料库](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-102)列最大 60、标准 64。[Wheeler 120 的教室库](https://classrooms.berkeley.edu/classroom-database/wheeler-0120)列 40，[无障碍资料库](https://odac.berkeley.edu/navigating-berkeley/classrooms/wheeler-120)列最大 40、标准 45。记录时间和字段含义不同。隔离方案停用这两间，另一个情景使用各记录中较小值作为假设的同时到场上限。其他房间按既有投影。不从额外座椅推导登记权。
- [Dwinelle 254](https://classrooms.berkeley.edu/classroom-database/dwinelle-0254)列 30 个座位。21860 的 31 次登记全部保留，按上限 30 重新选择讨论。课 C3 讲授在网上同步进行，限额仍为 130，不能用更多讨论席位补足讲授限额。
- 共 18 个情景，每个情景登记三种对照。分班前先固定同一名册，按课程组合跟踪最差组。涉及两个班次的学生必须取得所有必需讲授和讨论才贡献一个人。改进课堂负荷时固定人选并保护个人。没有实际需求全量、教师权利、院系之外的占用或入学资格，本批所有通过字段限于仿真假设。

~~~sh
python -m pytest -q university/berkeley/test_econ_grid.py
~~~
