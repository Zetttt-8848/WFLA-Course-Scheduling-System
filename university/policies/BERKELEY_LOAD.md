# Berkeley 表 44 · 课程负荷、组队与课表变更

2026-12-26 复查 38 个 [Class Search 课程页](berkeley-load-review.json)，涵盖 7 个讲授、32 个 7B 组件及 61B 111L，口径有重叠。包含 [P73 的 27 个室容缺口](BERKELEY_CAPACITY.md)。限额和地点与早先提取相符。15 个 7B 实验的主页面仍未列出地点，且这些 LAB 页面没有可补位置的 Class Notes。[讲授 001](https://classes.berkeley.edu/content/2026-fall-physics-7b-001-lec-001) 和 [002](https://classes.berkeley.edu/content/2026-fall-physics-7b-002-lec-002) 里的考试地点不作平时实验室使用。

## 16 学分的几个时间口径

[本科目录](https://undergraduate.catalog.berkeley.edu/policies/units-courses)以每学分每周 3 小时估计学生总投入，包括到课、准备和课外工作。四门合计 48 小时是学分对应的参考量。下表目录字段使用各页 Fall and Spring、15 周的组合，保留校方报出的先后顺序。

| 课程 | 讲授时数/周 | 讨论 | 实验 | 课外 | 每组件选一班的占室分钟/周 | 按通常迟开约定的授课分钟/周 |
|---|---:|---:|---:|---:|---:|---:|
| [MATH 53](https://undergraduate.catalog.berkeley.edu/courses/1147021) | 3 | 2–3 | — | 7–8 | 360 | 310 |
| [MATH 54](https://undergraduate.catalog.berkeley.edu/courses/1147051) | 3 | 2–3 | — | 8 → 7 | 360 | 300 |
| [COMPSCI 61B](https://undergraduate.catalog.berkeley.edu/courses/1044261) | 3 | 1 | 2 | 6 | 360 | 310 |
| [PHYSICS 7B](https://undergraduate.catalog.berkeley.edu/courses/1184921) | 3 | 2 | 2 | 5 | 420 | 370 或 380 |

- 54 目录课外下限 8、上限 7，[001](https://classes.berkeley.edu/content/2026-fall-math-54-001-lec-001) 与 [002](https://classes.berkeley.edu/content/2026-fall-math-54-002-lec-002) 的 Hours & Workload 同样倒置。`courses()` 将可用课外区间置空。未擅自交换上、下限或选某一端。53 也未指定讨论时长与课外时长如何配对，不独立取各自最大值相加。
- `periods()` 按 161 个 CCN 分别计算周场地时段、通常上课时段和候选学期合计。`courses()` 同时提供每种组件所有公布时段之和，未按教师归属分配。按 [Berkeley Time](BERKELEY_BOOKING.md)，7B 的 001 是 3×50 分钟，002 为 2×80 分钟，所以讲授周时数相同不保证实际起止差相同。
- `burden()` 的假设为四门各取一个讲授及每种相应定时组件，包括 61B 的讨论与实验。典型周占室合计 1,500 分钟，按通常起点估算 1,290–1,300 分钟。此算术比较不检查联选、时段可行性、停课、到场、真实报名或专注程度，不能加到 48 小时上。学分也不直接反映教师备课与批改时间。
- `participation()` 区分必须登记和实际出勤。[数学系](https://math.berkeley.edu/courses/enrollment)要求对应讨论，[54 大纲](https://math.berkeley.edu/~kwohm/Syllabus54-FA26.html)建议出勤，未作日常强制，讨论仍有测验。53 未找到明确的当期出勤条款。7B 需从实验登记，前两周不到讨论及实验有风险。[61B](https://fa26.datastructur.es/policies/)讲授可不出席，讨论和实验分别可选计出勤分，目录允许的线上形式不能直接取代已排的现场时段。

## 组队和变更

[61B 总纲](https://fa26.datastructur.es/policies/)写第 5 项目组队两人。[项目专门细则](https://fa26.datastructur.es/proj5/partnerships/)允许两人或三人，三人组另有额外工作。`project_rules()` 同时保留两种口径，使用项目细则评估组规模。61B 强制同课组队，重修者只能与重修者组队，个别例外须另行审查。[47B](https://fa26.datastructur.es/policies/cs47b/)可选择组队，也只能在本课内。开发过程不要求始终同室，[项目当面检查](https://fa26.datastructur.es/proj5/checkoff/)有独立预约要求。

- 11 月 10 日 23:59 前建立组队，之后未组队者由课程安排。解散要复核，重组需对方接受，截止 11 月 16 日 23:59。重组后的 [5A 设计](https://fa26.datastructur.es/proj5/proj5a/)需在 11 月 20 日 23:59 前重交。
- `group_shapes(n)` 只解同一可配池内的整数分组。若假定 621 人均为同一组队资格，2 人组和 3 人组的数量共有 104 种组合，每组占一次检查则需 207 至 310 个预约。621 是登记标签边际，未核对实际项目参与、重修、退出或豁免。真实分池须分别调用，不能把奇数解释成无法成组。
- [工程学院 2026 秋期限](https://engineering.berkeley.edu/students/)以 Berkeley 当地时间 23:59 为准。提前退课 9 月 4 日，[物理系](https://physics.berkeley.edu/academics/enrollment)列入 7B。常规加退与可变学分调整 9 月 16 日。非学位技术课评分变更 9 月 25 日，人社或其他非技术课 10 月 30 日。迟改申请 12 月 4 日，需按[困难情况政策](https://engineering.berkeley.edu/students/undergraduate-guide/policies-procedures/enrollment/)复核，最多涉及两个学期，不能当作任意重排权限。
- [SIS 2017 年取消指引](https://sis.berkeley.edu/sites/default/files/how_to_cancel_a_class_section_after_enrollment.pdf#page=1)提示，取消已有人登记的次级非登记组件可能连带退掉主登记，系统当时不会自动通知。`changes()` 保留指引年份，当前系统行为未实测。不能仅删讨论而继续把原主班算作完整登记。

## 复核

```powershell
python -B -m university.policies.berkeley_load
python -B -m pytest -q university/policies/test_berkeley_load.py
# 仅在校方继续允许时使用，需 Beautiful Soup 4，指定未存在的文件
python -B -m university.policies.berkeley_load_source --verify-online tmp/berkeley-load-check.jsonl
```

复核器只读公开表的 38 个课程链接，间隔至少 9 秒，输出字段差异和摘要。登记页的时长标签按组件对应至目录字段，保留倒置区间。课程及学院细则仍按直接来源复查。旧抓取包含的原网页、姓名和教学材料均未归档。
