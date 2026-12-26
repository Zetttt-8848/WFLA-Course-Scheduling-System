# Berkeley 课程学分、考核与每周时长核对

2026-12-26 UTC。逐个课号查看 95 个含 2026 年秋季班表的 [EECS 院系课程页](https://www2.eecs.berkeley.edu/Courses/CS61A/) 和 88 个[校方目录课程页](https://undergraduate.catalog.berkeley.edu/courses/1144962)。每页只摘录数量、类别与出处。逐行 URL 在 `berkeley-catalog.json`。目录的学分和每周时数使用当日展示值，未把未标版本的目录当作 2026 年秋季登记最终记录。

```python
from university.policies import berkeley_catalog as c

by_course = {row["course"]: row for row in c.courses()}
timed = {(r["key"], r["occurrence"]): r for r in c.meetings()}
for row in c.lecture_spans():
    if not row["within_one_minute_per_slot"]:
        print(row["course"], row["key"], row["source"])
```

- `sources()` 提供 183 条独立引用，合计 138 个课号。`level` 仅取课程页明确的层次，例如 [EECS 244](https://undergraduate.catalog.berkeley.edu/courses/1064101) 的页面域名不能决定学生层次。目录标注的层次仍不等于某位本科生的修课权限。无明确标注时留空。
- `courses()` 以字面课号连接 [P62 周时段](BERKELEY_STAFF.md)。203 个有时刻的课号中 134 个连到本批证据。另有 4 个已采目录课号没有可用时段。合并后的 207 个课号中，128 个有固定学分证据，8 个有区间，40 个只有个别班次显示值，31 个仍缺。班次值、课程值各列独立，交叉列名和字母后缀不自动合并。
- `meetings()` 保留原 1,060 个时段键并加上学分与证据。1,046 个明示 CCN 中，889 个能连接课程固定学分，725 个有明确的目录课程层次。学分按整门课计算一次，同课讨论、实验、多次时段不可累加学分。不同课号的实验如 EECS 151LA 和 151LB 需分别核对是否可选、是否需并修。
- `department_final` 对应院系的期末考核字段，62 门有，27 门无，6 门标替代方式。`catalog_assessment` 对应目录的评估形式。不得由“笔试”推断指定期末场次，实际考试时间参见[独立核对](BERKELEY_WINDOWS.md)。`exam_slot` 默认空。
- `hours` 的上下限单位是每周小时，只保留标明秋季的区段。缺少下限时保留空，不补零。`formats` 与时数表各自保留。17 门有时段的课缺少至少一种相应的周时段组件标签，原因可能包括分开登记、课号命名差别、未采到全部班组或时间表未列出。该信号不能直接用于补排。[MATH 51](https://undergraduate.catalog.berkeley.edu/courses/1144962) 的时数表列实验，格式只列讲授与讨论。[EECS 151LB](https://undergraduate.catalog.berkeley.edu/courses/1245381) 的时数只列春季，没有据此补秋季小时数。
- `lecture_spans()` 逐班计算讲课明示周时长，并与每个独立来源的标称区间比较。按起止标签直接相减，09:00 到 09:59 计 59 分钟。另允许每次 1 分钟的端点差作敏感性筛查，输出不变更原钟表，不计算实际教学或个人专注时数。194 项班号与来源核对中，6 项超出容差，涉及 5 个不同的讲授班。例如 [ECON C110](https://undergraduate.catalog.berkeley.edu/courses/1238981) 的时数表写每周 20 小时，班号 24702 的公开周时段共 179 分钟。两个值都保留，不能直接按目录时数分配房间。COMPSCI 10 的两项差异来自同一班次的两个独立来源。

离线核查可运行 `python -B -m university.policies.berkeley_catalog` 与 `python -B -m pytest -q university/policies/test_berkeley_catalog.py`。网址对应的是更新中的官方页面，后续学期须重新确认。
