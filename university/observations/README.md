# 仅统计有本科依据的公开授课时段

~~~sh
python -m university.observations.mit
python -m university.observations.review
python -m pytest university/observations
~~~

第二条命令生成 output/research/meeting-patterns.xlsx，保留来源样本、科目、星期与钟点分布，以及 MIT 学时核对。各校发布范围不同。仅为数据完整性审计保留原始混合层次的分母，教学时段分表再按本科规则筛选。以时间行计数，多组件、跨列和每周多次教学可能涉及同一班。不能按学校间条数直接比较授课规模。没有统计真实学生或推断开放名额。

| 来源 | 本科过滤方式 | 有可解析时段的代码数 | 固定周内时段 | 同时有首末日期 |
|---|---|---:|---:|---:|
| MIT | 注册处秋季课表与目录中直接 U 证据匹配 | 701 | 1,659 | 0 |
| Cornell | MAIN、ITH、UG | 2,214 | 5,413 | 5,413 |
| Columbia College Bulletin | UN 和 GU，后者允许两种教学层次 | 788 | 1,364 | 0 |
| Illinois | 课程列明本科课时，未发现明确研究生专属班标识 | 912 | 1,673 | 1,672 |

Cornell 和 Columbia 的字段、资格边界见[原始开课快照](../policies/ROSTERS.md)。Illinois 的学时判断停留在课程层，未宣称全部班次有本科席位。[Caltech](../policies/PUBLIC.md) 尚无完整班次日期及可靠本科标志，保留缺口。所有每日时刻均取当地时间。

## MIT 的交叉核对

[9 月 29 日注册处 PDF](https://registrar.mit.edu/sites/default/files/2026-09/Fall2026ClassroomScheduleSeptember29.pdf) 共 73 页，2,342 个唯一科目标题。按精确标识对应[目录](https://catalog.mit.edu/subjects/)中显式 U 的单一课号。带特殊学年、范围、不可解析或冲突层次的条目不推定为本科。981 个代码符合，1,116 个仅为研究生，245 个尚未确定。47 个本科代码带取消信息，不用于时段。打印页只代表该日发布状态，不能保证此后未更改。单独的[学位与先共修规则](../catalogs/requirements/README.md)保留适用年份未知及人工审核条件。

- 分页标题拆开的 15 条按同一课号和原列位置重新拼接。解析出 1,632 条带时刻记录，拆分同一行不同日时段后为 1,659 个时段。每条时段可对应多个星期。录入的 850 条未明列长度的时间行使用一小时解释，并保留推断标记。可核对[选课系统帮助](https://student.mit.edu/catalog/help.html)及[数学系 2026 秋季课表](https://math.mit.edu/academics/classes.php)。五门数学课对照讲课星期、小时和教室一致。
- 按[上课时间规定](https://catalog.mit.edu/mit/procedures/term-regulations-exam-policies/)另列标称时刻和实际课堂前后各扣五分钟的时刻。例外包括 8.01 的 L07 周五换到 32-082，以及第 57 页 21M.460 的 L01 周二晚课依据同页注明的时刻补全。12.43 和 16.83 同一门实验的时间都以逗号截断，未推断完整安排。其他异常说明只留页码和行定位。
- 按[注册处学时规则](https://registrar.mit.edu/faculty-curriculum-support/curriculum-schedule-planning/proposing-subject/calculating-instructional)提取每周讲授／习题、实验／实地和课外准备量。791 个数值三元组与独立科目目录提取完全一致。它们是预计工时，无法证明专注难度、作业具体日期或教师备课时间。

公开数据只含必要事实、来源坐标和转换方法。原件不进仓库。已缓存原件可重放，动态网站变更时程序会拒绝将不同内容冒充原版。

~~~sh
python -m pip install -r requirements-research.txt
python -m university.observations.mit --cache tmp/mit --fetch --replay
python -m university.observations.mit --cache tmp/mit --output tmp/new-mit-version
~~~

数据原件 SHA-256、课程页位置与数组顺序见 [sources.json](mit-fall/sources.json)。钟点与房间须用 courses() 或 times() 读取，按具体课次处理例外。不能仅取汇总列并对所有日期重复使用。
