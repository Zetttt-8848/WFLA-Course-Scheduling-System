# Berkeley 秋季班表中的教室和署名复用

2026 年秋季，2026-12-26 UTC 复核。仅限公开排课与教学说明中有时刻的班组，含本研和层次未确认者。分析单位为每条每周时刻记录，计数不等于课数、实际教室占用或同时在场人数。

## 连接方式

```python
from university.policies import berkeley_staff as b

rows = list(b.meetings())
lookup = {(row["key"], row["occurrence"]): row for row in rows}
for gap in b.turnovers(rows):
    if not gap["cross_pool"]:
        continue
    before = lookup[tuple(gap["before"])]
    after = lookup[tuple(gap["after"])]
    print(gap["room"], gap["days"], before["course"], after["course"])
```

- `meetings()` 依次接 [EECS 班组与场地](BERKELEY_SPACE.md)、[经济学](BERKELEY_ECON.md)、[数学](BERKELEY_MATH.md)、[统计学授课说明](BERKELEY_WINDOWS.md)。跳过 EECS 999 系列占位和所有空时段。数学主表只用院系列出的时刻，补充说明里的同课讲授与可选开放实验不重复计算。
- 1,046 个真实 CCN，另 6 项 STAT 只有课内标签，以 `syllabus/…` 放在独立命名空间。1,060 条记录分属 EECS 732、经济学 242、数学 76、统计学 10。EECS 同一班多场时段保留从 1 起的次序。例如 30272 的第 1 次无教室，第 2 次在 Physics Building 3。STAT 21139 的课程页结束 12:00 与初期检索页 11:59 分列，计算采用课程页。
- `physical_room` 对线上、地点未知者置空，`raw_room` 另列。`rooms()` 逐字匹配 188 个教室，160 个有空间上限，85 个在两组或以上出现。仅从已匹配的场地证据获得空间上限，未把拟用时段归作已授权。`historical_limit` 是旧登记限额，覆盖 409 个有时段班号，`historical_dates` 仅为对应登记日期范围。`units_display` 与 `units_source` 提供逐字面组件可核的学分，讲授和讨论不能相加。
- `overlaps()` 要求同一星期日型至少出现一天和正时长交集。记录 161 对，152 对同室，84 对同署名，75 对同时满足两项。9 对只见同署名，可能在不同地点或有一处地点缺失。37 对有 EECS 同列的班号证据，详见 [联列校对](BERKELEY_JOINT.md)。跨上列四组的同室重叠为 0，覆盖缺口不允许据此断定校园无冲突。不能自动把同列当作共同讲授或共享名额。
- `turnovers(rows, max_gap_minutes=1)` 筛选同教室或署名、至少一个共同星期、前课结束到后课开始在 0–1 分钟内的时段对，保留 `:59` 记录差异。397 对中有 59 对跨组、21 对同署名。例如 21966 到 21898 每周三换楼，表面差 1 分钟。[注册处的标准时段规定](https://registrar.berkeley.edu/faculty-staff-resources/aacademic-classroom-scheduling/academic-scheduling-policies/) 区分场地预约起点与常见教学起点。课初十分钟通常用于转场与准备，不能挪给上一堂拖堂。未移动任何排课起点，未把惯例加成可行通勤时间。
- 检查均按周，不验证单次日期、教学角色、是否必须全员到场或场地授权。不同快照的限额、名义空间上限和授课人员可行性各自独立。差异与冲突只作复核线索。

## 公开来源与匿名化

[计算机](https://www2.eecs.berkeley.edu/Scheduling/CS/schedule-f.html) 与 [电机](https://www2.eecs.berkeley.edu/Scheduling/EE/schedule-f.html) 采用公开页面完整文本表，各 523、252 条。逐行恢复 CCN、课号、班号、类型、各次周时段与地点，全部与冻结版本相同。30272 的空地点按原始空行校验。[数学](https://math.berkeley.edu/courses/course-offerings/fall-2026) 和 [经济学四页](https://econ.berkeley.edu/courses/courses?term_reference=29&page=0) 采用公开表格，复核全部 76 和 344 条投影。`berkeley-staff.json` 保存页面、核对日期和候选分组。整页摘要只记录在直接读取的公开院系表上。

`credits()` 输出 1,042 个有时刻的 EECS、数学和经济学班号，331 个有可比较署名，701 个为空，10 个复合字段未拆。统计学不比较。EECS 同一套两表按明确换行拆分多人署名。数学及经济学各自依完整单元格，不拆逗号、不以相似文本推断身份。过滤占位与异常内容后仅比较空白规整的完整字串，保留大小写和重音。不同来源组之间不做身份匹配。

`teams()` 按各组的班号集合排序编号，得到 265 个标签，其中 93 个在至少两班出现，涉及 217 个班号。相同班号集合的不同署名保留多个可互换标签，绝不合成人数。没有姓名、邮箱、个人链接、个人内容摘要或个人身份对照表。所有键只在该版本内有效，同名、别名、同课多人轮换与班级负责人挂名均可能影响复用判断。既不能推断个人实际出席，也不能将全组锁成必须同时授课的硬约束。

## 复核

```text
python -B -m university.policies.berkeley_staff
python -B -m pytest -q university/policies/test_berkeley_staff.py
```

离线检查使用既有投影和公开班号归组。若另有合法取得的相应学期本地原表，可用 `python -m university.policies.berkeley_staff_source CS.html EE.html math.html econ1.html econ2.html econ3.html econ4.html` 比较。经济学按 URL 的 page=0 至 3 顺序。此命令不访问网络，只输出匿名成员集合是否相同及标签数。原表、个人字段与私有文件不得随结果发布。
