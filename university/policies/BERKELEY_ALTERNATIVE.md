# Berkeley 双专业方向表 40 和 44 的第二种物理路径

2026-12-26 按 [EECS 建议学年表](https://eecs.berkeley.edu/resources/undergrads/eecs-2/study-plans/)及[既有表号](../census/faculty_detail/extension/berkeley_paths.md)接入本校秋季课程，保留原编号与例表中出现的写法。新增 [7 个独立 Class Search 班号及一个关联面板](berkeley-alternative.json)，含来源、检索 UTC、原响应 SHA-256。`meetings()` 为增量，`teaching()` 为两表合计 168 个时段，`enhanced()` 合回全切片 1,247 行。没有修改已发布的四课口径。

| 表 | 秋季例表 | 物理分支 1 | 物理分支 2 |
|---|---|---:|---:|
| 40 · EECS/NE 二年级 | MATH 53、54、MATSCI 45 和物理 | 7B 合计 15 学分 | 5B 及 5BL 合计 16 学分 |
| 44 · EECS/MSE 二年级 | MATH 53、54、COMPSCI 61B 和物理 | 7B 合计 16 学分 | 5B 及 5BL 合计 17 学分 |

`plans()` 保留旧切片的 `known_units`、`missing_in_slice`，新对照见 `projected_units`、`course_units` 及 `current_missing_course_codes`。示例计划不确定个人是否在该专业、能否转入或满足全部条件。

## 物理讲授、讨论与独立实验

- [5B 001](https://classes.berkeley.edu/content/2026-fall-physics-5b-001-lec-001) CCN 23581，MWF 09–10，限 80。[关联面板](https://classes.berkeley.edu/sections/associated/522990)指向 [101](https://classes.berkeley.edu/content/2026-fall-physics-5b-101-dis-101) 周二 16–18 和 [102](https://classes.berkeley.edu/content/2026-fall-physics-5b-102-dis-102) 周三 10–12，各限 40。直接读取两个讨论页复核。三个班号只计一次 [5B 的 3 学分](https://undergraduate.catalog.berkeley.edu/courses/1254301/overview-aoYks)。需已修 5A 或 7A，MATH 53 可并修。
- [5BL 目录](https://undergraduate.catalog.berkeley.edu/courses/1254311/overview-aoYks)另计 2 学分。已修 5A 或 7A，5B 或 7B 可并修。已核 [101](https://classes.berkeley.edu/content/2026-fall-physics-5bl-101-lab-101) TR 10–12:30、[102](https://classes.berkeley.edu/content/2026-fall-physics-5bl-102-lab-102) MW 11–13:30、[103](https://classes.berkeley.edu/content/2026-fall-physics-5bl-103-lab-103) TR 13–15:30，各限 24，同在 Birge 31，未核物理座位上限。检索的 104 地址无页面，不能据此推断完整名单。5BL 在[物理系提前退课名单](https://physics.berkeley.edu/academics/enrollment)内。实验每周 5 小时，目录另列课外 2 小时，保留与每单位 3 小时参考值的差异。
- 两门课各自有独立 CCN。`physics_options()` 枚举例表要求的组合。5B 主班与讨论确有面板关系，5BL 的搭配来自例表及并修条款，未认定为系统自动联选。5BL 102 与 5B 102 在周三 11–12 重叠，六对中五对无内部时刻冲突。
- 表 40 中 [MATSCI 45 001](https://classes.berkeley.edu/content/2026-fall-matsci-45-001-lec-001) CCN 29454，MWF 12–13，限 160。[目录](https://undergraduate.catalog.berkeley.edu/courses/1543181/overview-aoYks)提示先修高中 AP 或荣誉化学、物理。该例表未列 45L，未自行增补。[Hearst Mining 390](https://odac.berkeley.edu/navigating-berkeley/classrooms/hearst-mining-390) 名义上限为 160。`finals()` 另取期末 12 月 18 日 11:30–14:30 在 Latimer 120。5B 期末为 12 月 17 日 19–22 在 Physics Building 3。5BL 为替代考核，未计空闲。

## 条件容量界

`lab_bounds()` 的两个上界不可相加。表 40 的 MATSCI 45 周一和周三 12–13 与 5BL 102 冲突。限定当前观察集合、选择第二分支且按登记上限计算，表 40 至多使用另外两个实验的 48 席。两表同修者共用 3 个实验，合计至多 72 席。没有计入先修、其他讨论冲突、实验室设备和审批，不证明上界可达。`cross_checks()` 另列会触发同日冲突的潜在选择，只有当两端均在同一人的实际组合中才适用，不能把互斥分支一并加入。

```powershell
python -B -m university.policies.berkeley_alternative
python -B -m pytest -q university/policies/test_berkeley_alternative.py
```

按逐班直接 URL、关联面板和本地投影可复核。保留 SIS 的 :29、:59 标记，正文按[时段边界](BERKELEY_BOOKING.md)显示。取用 [P71](BERKELEY_PHYSICS_LINKS.md) 其他期末时勿重复计入。
