# Penn Wharton 本科分班与时间核对

本批以 2026-12-20 各系公开 Undergraduate Course Schedule 表格为范围。[会计页](https://accounting.wharton.upenn.edu/programs/undergraduate/course-schedule/)和[运营与决策页](https://oid.wharton.upenn.edu/programs/undergraduate/undergraduate-course-schedule/)等页面提供三个学期和 All Courses 选项。[来源清单](data/sources.jsonl)逐一列出系所网页、公开表格查询地址、日期、字节摘要以及响应行数。本科证据来自页面标题和表格自身的 wu 本科筛选，未以数字课号判定。学生所属学院能否选入某班尚待核实。

| 来源与字段 | Fall 2026 | Spring 2027 | Summer 2027 |
|---|---:|---:|---:|
| 有响应的公开本科系表 | 9 | 9 | 9 |
| 行数与不同班号数 | 249 | 252 | 0 |
| 课程代码 | 109 | 126 | 0 |
| 有星期与原始 12 小时制时刻 | 249 | 251 | 0 |
| 独立表逐项吻合的 AM/PM | 49 | 0 | 0 |
| 仅一个政策候选 | 179 | 231 | 0 |
| 政策候选不唯一 | 15 | 20 | 0 |
| 与独立表存在冲突 | 6 | 0 | 0 |
| 未知时刻 | 0 | 1 | 0 |

9 个系为 ACCT、BEPP、FNCE、HCMG、MGMT、MKTG、OIDD、REAL、STAT。暑期 9 份响应均为零行，只能说明抓取当日该表未列记录。校级或学院全部班号数未知。LGST 等未在系表口径中。课程代码跨学期会重现。学期内暂未发现一班多行，不能据此认定实验或讨论班组合完整。

## 时间、地点与冲突

1. [各系表](data/sources.jsonl)提供起止日期、星期、未标上午下午的开始与结束时刻、楼、房和原列 CU。stop_time 保留校方发布分钟，不额外加一分钟。T 为周二，R 为周四。0.0 CU 按原值保留。所有位置标识保留为字符串。ONL/0、NRN/00、WHRT/RM 不分配实体房间键。
2. [本科生特别注册截止日表](https://undergrad-inside.wharton.upenn.edu/wharton-courses-with-nonstandard-deadlines/)另给出 59 条有 AM/PM 的记录，表 4 至 6 分别为按本科截止日的短期课、按 MBA 截止日的短期课和整学期课。时间表不包括 WIP、WIEP 和 GMC。按 section_id 有 55 条重合，49 条日期、星期、起止钟点均吻合，可据此采用 24 小时值。另 4 条 LGST 只保留在独立表中。表 1 至 3 的 5 行注册截止日期见 [deadlines.json](data/deadlines.json)。Q1/Q2 按两段不重叠日期先后配对，deadline_row_candidate 只是推导，不承诺注册资格。
3. 比对得到 5 个日期差异和 1 个时间差异。MGMT 2240-002 的表格为 3:30 至 4:59，独立表为 13:45 至 15:14。其余差异见 [coverage.json](data/coverage.json) 的 independent.disagreements。可能存在教学窗口与实际开班起止的口径差异，两者保留，均不自动排入。个别课期早于标准教学日，不要未经核对就裁掉。
4. [大学 Pennbook 课程时间政策第 1 页](https://catalog.upenn.edu/pennbook/policy-class-meeting-times/policy-class-meeting-times.pdf)列出 CU 课程通常使用的 8 个起点，允许例外。对无交叉证据的行仅推算候选。将起点对 12 小时取模匹配，终点取不跨午夜且差小于 12 小时的下一次原钟点。8:30 同时符合 08:30 和 20:30。即使只有一个政策候选，也不能证明该班一定遵循政策。
5. 发现秋季 20 组、春季 29 组不同班号有相同房间、星期、日期和原始时钟。该证据只能提示潜在合班或跨列。不得直接重复扣除容量或认定冲突。缺失可核实的班型关联、师资、学生、可用容量和实际人数。未尝试调课。

## 读取

~~~python
from university.catalogs.pathways.wharton_sections.records import sections, meetings, exception_rows

all_fall = sections("202630")
matched = meetings("202630")
possible = meetings("202630", allow_policy=True)
special = exception_rows()
~~~

sections 保留全部记录，source 指向院系表，source_row 是该学期公开响应从 1 开始的行序。first、last 是原日期转 ISO。start_raw、end_raw 为源时钟，start、end 仅在两表吻合时赋值。clock_candidates 独立存储推导结果。meetings 默认仅返回两表吻合行。显式传 allow_policy=True 后纳入唯一政策候选并标记 estimated。无论哪种模式都排除冲突、缺时刻和多个政策候选。exception_rows 保留带 AM/PM 的独立表，仅用于交叉审查。同一班号不应从两个来源分别计数。

## 复现

~~~console
python -B -m university.catalogs.pathways.wharton_sections.records
python -B -m unittest university.catalogs.pathways.wharton_sections.test_sections
python -B -m university.catalogs.pathways.wharton_sections.records --fetch --cache tmp/catalogs/public-wa --filtered tmp/catalogs/public-ws --out tmp/catalogs/wa-out
~~~

默认用标准库离线检查摘要、表格分母、行号定位、学期与班号键、时间判定和例外表匹配。在线读取需要 lxml，使用空输出目录。只使用公开表格页面展示的本科、学期、全课程选项。JSON 响应在内存中取 9 个字段后只缓存选定事实，不保存人员、课程描述、课堂材料链接或原始 JSON。已收集的本地缓存可省略 --fetch。原始字节有变化需重审，勿覆盖此版本。校方资料的权利保留，使用前以当期官方注册说明为准。
