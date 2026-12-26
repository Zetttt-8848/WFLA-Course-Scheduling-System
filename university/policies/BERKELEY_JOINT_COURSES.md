# 伯克利工程联合培养样表及课程登记补核

2026 年 12 月 26 日核验 2026 年秋季公开班次。新批次只增加 9 门课的 24 个班号。9 个主班与 15 个讨论班逐个读取公开登记页，主班下列出的关联班号、上课时刻、教室和限额再与讨论班直页核对。观察范围限于所列主班及对应关联面板。未搜索到某一班次，不能推断停开。

## 样表与可用证据

[EECS 本科建议学习计划](https://eecs.berkeley.edu/resources/undergrads/eecs-2/study-plans/) 中 46 份秋季样表拆成 70 项明确选项，沿用 `berkeley_paths.bundles()` 的表号和课号拼写。上一批次加上本批次，32 个字面课号中有 30 个找到班号和固定学分。余下 ENGIN 7、PHYSICS 12 暂留空。核对 [PHYSICS 12 的 001 讲授候选路径](https://classes.berkeley.edu/content/2026-fall-physics-12-001-lec-001) 得到 HTTP 404，未推定替代课或班号。

表 40 两个选项分别对应 15、16 学分，表 44 对应 16、17 学分。表 45 的选项 1、3 各 15 学分。其余选项含待定课程槽或缺课号。`fully_named_selection` 只判断能否按原课号为明确方案找到上课记录和学分，学生背景、在读人数、实际选课和可用名额均保持未知。只采录样表对应的秋季一段，不对完整学位进度作推断。

## 表 45 可以独立检查的一项冲突

[ENGIN 40](https://classes.berkeley.edu/content/2026-fall-engin-40-001-lec-001)、[MATSCI 102](https://classes.berkeley.edu/content/2026-fall-matsci-102-001-lec-001) 和 [PHYSICS 137A](https://classes.berkeley.edu/content/2026-fall-physics-137a-001-lec-001) 共 11 学分。三门课的关联面板形成 3 个组合。MATSCI 102 主班 29298 周四占用 12:30–14:00，PHYSICS 137A 讨论班 23998 占用 13:00–14:00。按既有校历剔除停课日，在 8 月 27 日至 12 月 3 日内重合 14 个候选日。剩余讨论班 22996 与 22997 的登记限额分别为 55、57。两条路径共用 MATSCI 102 主班的 83 个登记名额，同一主班不得逐路径重复分配。上述数字没有扣除其他专业需求、先修限制和保留名额。组入第四门 ELENG 64 或 COMPSCI 61C、考试和转场前，尚不能断言完整可行。

[物理 137A 目录](https://undergraduate.catalog.berkeley.edu/courses/1183731) 列出 5A–5C 或 7A–7C 的先修序列，不自行判定混合修读、转学分及免修。[ENGIN 40](https://undergraduate.catalog.berkeley.edu/courses/1545451) 列 PHYSICS 7B、MATH 54，另列建议的 CHEM 1B。[MATSCI 102](https://undergraduate.catalog.berkeley.edu/courses/1147831) 列 MATSCI 45。`rules()` 对每课附上本科课程目录链接、秋季课内外周学时、考核形式与先修条件摘要。未将目录学时用于改写占室分钟或认定学生资格。

## 房间和考试

24 条记录均给出上课时刻和地点，18 条有名义座数。其中 [UAB 129](https://classrooms.berkeley.edu/uab-129) 的教室资料于 2026 年 6 月更新，列 108 座。Hearst Mining 348、Physics Building 325、GSPP 150 仍缺确认的现期座数。只将 [GSPP 150 的 86 座陈设举例](https://registrar.berkeley.edu/sites/default/files/pdf/CS_Room_Characteristics.pdf#page=5) 存作旁证。PHYSICS 5A 主班 24559 登记限额 144，超过 [Physics Building 3 的名义 107 座](https://odac.berkeley.edu/navigating-cal/classrooms/3-physics)，并列保留两值。没有超额许可、分流或实际到场证明。

8 个主班列出期末考试。[MATSCI 131 目录](https://undergraduate.catalog.berkeley.edu/courses/1648471) 无期末考试，登记页也未列时段。PHYSICS 137A 和 5A 分别有两个考场，未公布分配表，不按普通课室座数猜测考场座次。其余未覆盖课程、期中、分流及临时变更仍需逐班查证。

## 重放

```sh
python -B -m university.policies.berkeley_joint_courses
python -B -m pytest -q university/policies/test_berkeley_joint_courses.py
```

- `meetings()` 输出 24 个增量班次，`enhanced()` 合并前次后共 1,271 条会议记录。`options()` 返回 18 种主班或主班加讨论班的局部组合。
- `plans()` 保留旧字段并追加 `course_units`、`projected_missing`、`projected_named_units`、`projected_units`。后者在有未决课程时为空。`table45_core()` 保留冲突和无冲突的三个局部组合。
- `finals()` 仅输出新增期末，`fixed_exams()` 延续已有考试证据。`berkeley-joint-courses.json` 保存公开事实最小字段、班次和关联链接、采集时间及网页摘要。摘要用于检查版本，原页变化须重新核对。没有保存人员、个人成绩、名单或网页副本。
