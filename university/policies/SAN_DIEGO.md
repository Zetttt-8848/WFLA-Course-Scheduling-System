# UC San Diego 秋季三门计算机课的时刻与校历差异

2026-12-20 复核[本科课程主页目录](https://cse.ucsd.edu/undergraduate/undergraduate-course-home-pages-fall-2026)与[9 月 21 日更新的课程安排](https://cse.ucsd.edu/undergraduate/fall-2026-undergraduate-course-updates)。两张表恰好都是 46 行。按完整课号和三位班别前缀匹配，只有 43 个键一一对应。课程目录中的 88-002、90-001 和 191-002 未能匹配，更新页的 090 缺班号，158R 的 002 和 197 的 001 缺对应主页。不能按行号连接两个来源。

[本版数据](san-diego.json)只把主页明确列出 2026 秋季、讲课和讨论时间，并有独立逐次进度的三门课与院系表结合。班别匹配以院系主页路径为依据，未声称获得注册系统逐班授权。讨论时段没有独立班号，未复制讲课目标限额，也不作为可独立分配的组件。院系列的预计限额仍属计划，实际放位数未知。

| 秋季 001-000-LE | 讲课时段 | 讲课场地 | 目标限额 / 名义室容 | 另列讨论时段和场地 |
|---|---|---|---:|---|
| [CSE 120](https://cseweb.ucsd.edu/classes/fa26/cse120-001/) | 周二、四 08:00–09:20 | Warren Lecture Hall 2001 | 295 / 395 | 周三 16:00–16:50，同室 |
| [CSE 123](https://cseweb.ucsd.edu/classes/fa26/cse123-001/) | 周一、三、五 10:00–10:50 | 未核实 | 196 / 未核实 | 周一 16:00–16:50，Warren Lecture Hall 2005 |
| [CSE 152A](https://cseweb.ucsd.edu/classes/fa26/cse152A-001/) | 周一、三 17:00–18:20 | Pepper Canyon Hall 106 | 192 / 192 | 周四 18:00–18:50，Warren Lecture Hall 2005 |

[学校缩写表](https://blink.ucsd.edu/sponsor/blink/resources/aa.html)用于核对 WLH。[教室属性表](https://facilities.ucsd.edu/NA/ClassroomAttributes/Default.htm?view=ClassroomAttributes)提供名义室容，未标明适用学期。五个授课时段都有对应室容参考，但不能确认教室开放、实际人数或转场可行性。CSE 120 的合开标记未证明学生层次之间共享席位。三门课有专业限定，完整资格条件见[院系表解读](ENROLLMENT.md)。不据此认定任何学生能报名。

## 按日期核对

[秋季校历](https://blink.ucsd.edu/instructors/resources/academic/calendars/2026.html)先扣除退伍军人节和感恩节放假，再与各课程时间表核对。scheduled 只指进度表列出的讲课或复习，不证明实际授课。考试、取消、待定和假日单列，作业截止日期不作为讲课日期。

- CSE 120 有 20 个按周推演日，核实 18 个讲课计划。10 月 27 日为期中，12 月 1 日列待定。[开课介绍](https://cseweb.ucsd.edu/classes/fa26/cse120-001/lectures/intro.pdf)也标记了该期中日期。12 月 8 日 08:00–11:00 为期末。
- [CSE 123 进度表](https://cseweb.ucsd.edu/classes/fa26/cse123-001/syllabus.html)标记 12 月 4 日更新。29 个校历日中，26 个是讲课，10 月 28 日[课内期中](https://cseweb.ucsd.edu/classes/fa26/cse123-001/exams.html)，11 月 20 日和 25 日单独取消。12 月 11 日 08:00–11:00 为期末。
- CSE 152A 有 19 个校历日、18 个讲课日期和 11 月 9 日期中。其 11 月 25 日仍列讲课。不能把另一门课的取消当作全校假日。12 月 10 日期末未核清钟点。

其余来源保留审阅标签。首次访问只见跳转或目录时未继续登录，也未从录播时长推导钟点。CSE 30 路径虽属秋季，[同站大纲](https://cseweb.ucsd.edu/classes/fa26/cse30-001/syllabus.html)标题却为春季。CSE 127 的可见课程页时刻缺独立学期和上下半天标记。这两门的候选信息只放在 quarantine，均排除出本批时段。

```bash
python -m university.policies.san_diego
python -m unittest university.policies.test_san_diego
```

```python
from university.policies.san_diego import pages, sections, meetings, events, calendar_audit
print([r for r in pages() if not r["matching_prefix"]])
print(list(calendar_audit()))
print([r for r in events() if r["role"] == "canceled"])
print([r for r in meetings() if r["section_max"] is not None])
```

复核时从本科目录取原顺序和课程链接，保留课号字母与三位前缀，按课站核对时区、日期与内容类别。以 published 或 lecture_clock 区分明确考试钟点和常规讲课时刻的应用。校历用于差异检查，未给无逐次进度的讨论时段填入日期。
