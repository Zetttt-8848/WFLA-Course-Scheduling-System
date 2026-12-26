# Berkeley 物理、数据科学和跨课日历核对

2026-12-26 UTC。复用已冻结的 [PHYSICS](../census/faculty_detail/extension/berkeley_physics.py) 与 [DATA](../census/faculty_detail/extension/berkeley_data.py) 公开登记事实。只读 2026 秋季。投影不含姓名或逐班选课人数，保留公开限额。各行有登记页与目录链接。新增时段中的授课人都未核对。

- `new_meetings()` 增加物理 116 个班号和 DATA 4 个讲授。`meetings()` 保留 [P63](BERKELEY_CATALOG.md) 的原始键，合计 1,166 个有时段 CCN、6 个无 CCN 课内标签，1,180 条周时段。将结果列表传入 [P62](BERKELEY_STAFF.md) 的 `rooms`、`overlaps`、`turnovers` 可复核 195 个教室和 63 对跨组相邻时段。161 个教室有名义上限，未补写缺地点的 24 个物理实验。两种在线讲授不占实体教室。
- `course_rules()` 按 [7A](https://undergraduate.catalog.berkeley.edu/courses/1184911)、[7B](https://undergraduate.catalog.berkeley.edu/courses/1184921)、[8A](https://undergraduate.catalog.berkeley.edu/courses/1184951/overview-aoYks)、[8B](https://undergraduate.catalog.berkeley.edu/courses/1184971/overview-aoYks)、[C8](https://undergraduate.catalog.berkeley.edu/courses/1245674/overview-aoYks)、[C88C](https://undergraduate.catalog.berkeley.edu/courses/1253642/overview-aoYks) 核对明确本科层次、学分、考核类型与先修。7A 目录的讨论为 1 小时，但当期登记讨论按起止标签跨度 119 分钟。未按目录缩短班表。
- [物理系政策](https://physics.berkeley.edu/academics/enrollment) 明确三种组件都必需，次级组件同样不能有时段冲突。通用问答先选择讲授，再选实验和讨论。当期班级说明另外指定由实验入口联动登记。两种表述分别保留，不能据此任意混搭。`physics_options()` 默认只提供四课各自明列的 104A、104B、001 示例。`include_extrapolated=True` 另加 50 组按编号对应的推断。均未声称个体登记成功。
- `concurrent_math()` 将 7A 可并修的 MATH 52、7B 可并修的 MATH 53 讲授分别与物理三组件逐一比较。明列组合得到 4 对候选，MATH 53 班号 26344 与 7B 示例的周二实验、周四讨论各有 29 分钟重叠。只看主讲授会漏掉两次冲突。数学讨论与完整资格仍有缺口。
- `data_routes()` 按课程列出两种讲授模式、共用 999L 登记标记与真实实验分派的缺口。C88C 的当期限制要求参加过 CS 61A 第一次期中，目录另列已完成 CS 61A 后不给学分，不等于两者已作同一资格判断。`excluded()` 排除两个实验标记与零限额的 STAT C8 讲授和次级别名。
- `fixed_exams()` 在 [P65](BERKELEY_EXAMS.md) 39 场上加 8 场未标暂定的 8A/8B 期中。`include_tentative=True` 另加 7A/7B 的 8 场暂定期中。`include_derived=True` 才加入由期末周星期与学校日历定位的 2 场 DATA 期末，保留备用的申请限制。`exam_cuts()` 只报新跨课程主场次对，默认多出 6 对，含 10 月 8 日 CS 161 对 8A、8B 各 1 对。全部打开则多出 10 对。课程重叠不代表实际有人同时修读，先修关系也可能排除某些组合。

运行 `python -B -m university.policies.berkeley_extension` 或 `python -B -m pytest -q university/policies/test_berkeley_extension.py` 离线核对。
