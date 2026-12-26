# Berkeley · 工程样表 44 的四课同季核对

用 2026 秋季的实际班次检查 MATH 53、MATH 54、COMPSCI 61B、PHYSICS 7B 的组合。四个课号在目录各 4 学分。这里只核对课程、注册组件和公开时段，不假定某人已通过先修或能登记全部课程。

## 四门课的接口

`berkeley_table44.meetings()` 返回 161 行带日期、星期和起止的实际时段，CCN 不重复。`enhanced()` 将同样核对带回 [P70](BERKELEY_MATH_DATES.md) 的 1,240 行。`section_limit` 表示页面登记上限，`combined_nominal_seats` 只表示核过的名义室容。`room_end` 统一还原 SIS 少一分钟的结束标签。`regular_dates` 是校历筛选的教学日。`candidate_dates` 再应用可核课程例外。未确认的房间、签到、许可、其他校内占用保留缺失。

| 课号 | CCN 数 | 主班 | 子班 | 衔接方式 |
|---|---:|---:|---:|---|
| MATH 53 | 30 | 2 | 28 | [关联面板](BERKELEY_DISCUSSIONS.md)指定每讲授可选的讨论，`berkeley_discussions.options("MATH 53")` |
| MATH 54 | 34 | 2 | 32 | 同上，另有 [10 次讨论测验](BERKELEY_MATH_DATES.md) |
| COMPSCI 61B | 65 | 1 | 64 | 实际时段和选组报名分开，另有两个登记标签不进入此表 |
| PHYSICS 7B | 32 | 2 | 30 | [当季 LAB 入口与条件组](BERKELEY_PHYSICS_LINKS.md)，`berkeley_physics_links.physics_options()` 只返回明例 |

[物理系班表](../census/faculty_detail/extension/berkeley_physics.md)15 个实验有明确时刻，均缺房间，不能视为已可调配。7B 要求[物理 7A、数学 51、52、53](https://undergraduate.catalog.berkeley.edu/courses/1184921)，其中 53 可同修。四课 7 场期末和其他考试由 `berkeley_physics_links.fixed_exams()` 给出，独立参数 `include_tentative=True` 再加暂定期中。尚缺 53 期中与部分考场分流。

## 61B 的 67 个登记班号

2026-12-26 对[讲授](https://classes.berkeley.edu/content/2026-fall-compsci-61b-001-lec-001)和[公开关联面板](https://classes.berkeley.edu/sections/associated/517736)指向的 66 个子班，按网页逐个取日期。保存[最小投影](berkeley-61b-dates.json)、链接、检索 UTC 时刻和原响应 SHA-256。逐班校验原[登记边际](../census/faculty_detail/extension/berkeley_eecs.md)的班号、学期、课程、组件、班别、教学模式、授课时段、教室、上限、候补上限。各班均标注 8 月 26 日至 12 月 11 日，包含复习周，4 学分不可按组件累加。

| 组件 | CCN 数 | 登记上限合计 | 当次公开登记人次 | 时段处理 |
|---|---:|---:|---:|---|
| 001 LEC | 1 | 800 | 621 | 主班 MWF 14:00，上课地点 Wheeler 150 |
| [999 DIS](https://classes.berkeley.edu/content/2026-fall-compsci-61b-999-dis-999) | 1 | 800 | 621 | 周日 00:04–00:05，无地点 |
| [999A LAB](https://classes.berkeley.edu/content/2026-fall-compsci-61b-999a-lab-999a) | 1 | 800 | 621 | 周日 00:06–00:07，无地点 |
| 定时 DIS | 32 | 234 | 0 | 周一、二或三，一小时场地段 |
| 定时 LAB | 32 | 324 | 0 | 周三、四或五，两小时场地段 |

`margins()` 保留五行不同口径，不能相加。`registration_only()` 单列两个一分钟标签，不作为教学、空闲或每人可得的教室席位。定时子班有多条上限 0 或 1，公开登记合计为零，无法由此推断实际选组或到场人数。没有把同数字讨论和实验强行成对，也没有将两个登记标签的 800 席移到定时班。讲授允许时间冲突的标志不能覆盖数学与物理的禁止规则。

## 出勤、预约和关联课程

- [课程大纲](https://fa26.datastructur.es/policies/)允许不参加讲授，提供录像。实验、讨论的出勤计分分别可选，选择后每类出席 10 次可得该项满分。原大纲预计 12 次讨论与 13 次实验，实验不含首次。对应报名与个人选项未知。`participation()` 不把计分规则转换成强制登记或确定的线下容量。
- 根据[当期课程表](https://fa26.datastructur.es/)，`calendar_exclusions` 列出讨论排除的开学周、9 月 7 日周和 11 月 23 日周，实验排除 11 月 16 日周、23 日周和 30 日周。9 月 7 日周仍有练习材料，按表中停课标注处理。最后一周实验取消，全班获对应出勤分，项目检查另计。课程网页的变动与大纲预计次数分别保留。这里按周映射 SIS 候选时段，未确认这些 CCN 与课程专用报名班次的对应。
- [项目 5 当面检查](https://fa26.datastructur.es/proj5/checkoff/)另需预约，11 月 30 日至 12 月 4 日，主要日期 12 月 2 至 4 日。`checkoff()` 明列不适用通常的十分钟迟开惯例。具体预约时间、房间和容量留空，不能把取消的实验直接当作已安排的检查。
- [47B 当期大纲](https://fa26.datastructur.es/policies/cs47b/)明确 47B 只修部分任务，与 61B 共用项目检查，免 61B 固定到课且没有考试。[秋季 EECS 表](https://www2.eecs.berkeley.edu/Scheduling/CS/schedule-f.html)中 29974 为自修。[目录](https://undergraduate.catalog.berkeley.edu/courses/1044141/overview-aoYks)规定 1 学分，另需先修及教师同意，工程生替代申请还需学院和 EECS 批准。[61BL](https://undergraduate.catalog.berkeley.edu/courses/1044271)为 4 学分的另一种组织形式，在本次秋表未见。先完成这两门之一再修 [61B](https://undergraduate.catalog.berkeley.edu/courses/1044261)不再取得其学分。`related()` 不把内容关联转为同一登记池，不用 47B 自动补四学分。

## 复核

```powershell
python -B -m university.policies.berkeley_table44
python -B -m pytest -q university/policies/test_berkeley_table44.py
# 仅在校方继续允许公开读取时，需 Beautiful Soup 4。输出到新的本地文件
python -B -m university.policies.berkeley_table44_source --verify-online all --output tmp/recheck-44.jsonl
```

可单选 `cs` 或 `exams`。核验只走校方公开课程链接与随页关联面板，按至少 8 秒的间隔串行请求。输出限于地址、时间、摘要和改变的字段名。课程政策、项目安排和资格条款仍需按所列直接来源复查。没有访问学生报名、受限日历或评分系统。
