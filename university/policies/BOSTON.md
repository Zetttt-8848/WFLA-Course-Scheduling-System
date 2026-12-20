# Boston University 计算机科学分班、实验课与考试

2026-12-20 查阅 BU Academics 的 CAS CS 课程官方公开索引。仅用页面明确标记为 FALL 2026 Schedule 的表，剔除同页春季。选取 111、112、131、132、210、237、320、330、350、365、460、506、542 共 13 门，未覆盖全系。按[逐门链接和检索时间标签](boston-fall.json)可检查原页。公开表会随时间变化，不能重建真实选课或开学前分轮名额。

89 条时间行中 3 条为明确的考试预留，余 86 条各对应一个课程内班别。10 门有同时选讲课与实验课或讨论课的明文要求，5 门另列考试预留时段。只有 3 门用课程网站独立核对了讲课班和钟点，其他班保留原编号。例如 [CS 210](https://www.bu.edu/academics/cas/courses/cas-cs-210/) 要求讲课和讨论班，但列出的代码都以 A 开头。不能按字母给整校分配组件。

## 日历复核

| 课程 | 公开课程计划 | 校历推演 | 与授课时间分开的事件 |
|---|---:|---:|---|
| [CS 111 大纲第 1、4–5 页](https://cs-web.bu.edu/courses/cs111/files/cs111_syllabus_26fall.pdf) | 40 个讲课日期 | 40 | 10/14 和 11/11 周三晚 18:30–19:45 期中考试 |
| [CS 112 大纲第 1、5–6 页](https://www.cs.bu.edu/courses/cs112/files/syllabus.fall26.pdf) | 27 个讲课日期，13 个实验日期 | 27 与 13 | 9/30、11/4 和 12/2 周三晚 18:30–20:00 测验或期中考试 |

10/13 是周二，按周一课表授课。CS 111 讲课计划包含这天，CS 112 讲课计划排除这天。[CS 111 时间表](https://www.bu.edu/academics/cas/courses/cas-cs-111/)中的三条周三晚 NO ROOM 对应 A1、A2、A4 的考试预留，只在显式请求时返回。三条代表同两场考试的分班记录。未核实教室。CS 112 的其他周三晚可能临时用于额外辅导。两份大纲均为计划，符合校历不能证明实际出席。

依照 [CS 111](https://cs-web.bu.edu/courses/cs111/)、[CS 112](https://www.cs.bu.edu/courses/cs112/index.html)及 [CS 460](https://cs-people.bu.edu/dgs/courses/cs460/)的讲课时刻，在各课的非考试行中保留其他组件为候选。共 55 个讲课与候选实验的组合，包含 CS 111 的 A4 与 B1 或 B2 两个明确的周时刻交叠。其余组合并未核实系统是否允许联选，也没有实时席位。CS 112 的实验日期按大纲实验列提供，具体班号与日期之间仍标为候选。

## 注册检查

- [CS 542](https://www.bu.edu/academics/cas/courses/cas-cs-542/)内页的本科先修栏仅列 CS 365，秋季班次备注却写 CS 365 或 MA 225。仅有 MA 225 时转人工核对。CAS、GRS 与 ENG 学生有开学前预留安排，未指定分配席数。
- [CS 506](https://www.bu.edu/academics/cas/courses/cas-cs-506/) 的 A9 教室栏与旧年度变更备注不一致。两个值均保留，未声称教室已核实。CS 210 的 CAS 426 可对照既有名义容量表，不能推导班额。
- [系内注册问答](https://www.bu.edu/cs/undergraduate/undergraduate-life/undergraduate-registration-faq/)说明先修课严格核验。规则检查只报告所提供的学历条件是否触及已录入的警示，结果不代表准入。

```bash
python -m university.policies.boston
python -m pytest university/policies/test_boston.py -q
```

```python
from university.policies.boston import meetings, calendar_check, candidates, review, progress_rows
print(list(calendar_check()))
print([x for x in candidates() if x["overlap_weekly"]])
print(review("CAS CS 542", completed=["CAS MA 225"], school="CAS", before_term=True))
print(list(progress_rows()))
```

数据来自公开检索页的班别、场地、钟点和注册说明以及对应大纲。复采时逐个核对 `courses.*.source` 的秋季标题、重复班别、日期与备注，保留新版本，不从春季表补缺。
